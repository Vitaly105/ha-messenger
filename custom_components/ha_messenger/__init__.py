"""Internal messenger for Home Assistant: direct chats, groups, live delivery, push."""
from __future__ import annotations

import asyncio
import base64
from collections import deque
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import re
import secrets
import shutil
import time
from typing import Any
from urllib.parse import quote
import uuid

import aiohttp
from aiohttp import web
import voluptuous as vol

from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.websocket_api import ActiveConnection
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.http import KEY_HASS, HomeAssistantView
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import slugify

DOMAIN = "ha_messenger"
VERSION = "1.3.1"
PANEL_URL_PATH = "ha-messenger"
PANEL_ELEMENT = "ha-messenger-panel"
STATIC_URL = "/ha_messenger_static/ha-messenger-panel.js"

_LOGGER = logging.getLogger(__name__)
_STORAGE_VERSION = 1
_MAX_MESSAGES_PER_CHAT = 1000
_MAX_TEXT_LENGTH = 4000
_MAX_GROUP_NAME = 60
_MAX_GROUP_MEMBERS = 100
_PAGE = 200
_PUSH_PREVIEW = 200

# --- обмен между серверами
PEER_PATH = "/api/ha_messenger/peer"
PEER_FILE_PATH = "/api/ha_messenger/peer_file"
_ONLINE_TTL = 150            # сек без сигнала «я здесь» — считаем оффлайн
_MAX_BODY = 64 * 1024
_SIG_WINDOW = 300            # допустимое расхождение часов, сек
_NONCE_TTL = 900
_RATE_LIMIT = 600            # запросов в минуту от одного соседа
_FAIL_LIMIT = 20             # неудачных подписей с одного IP за 10 минут
_FAIL_WINDOW = 600
_OUTBOX_TTL = 7 * 24 * 3600
_RECEIPT_TTL = 24 * 3600
_TYPING_MIN_INTERVAL = 1.5   # не чаще одного сигнала «печатает» на чат
_TYPING_POST_TIMEOUT = 5
_RANK = {"queued": 0, "sent": 1, "delivered": 2, "read": 3}
_BACKOFF = (30, 60, 300, 900, 3600)
_OUTBOX_TICK = 15
_HTTP_TIMEOUT = 15
_PEER_INFO_TIMEOUT = 8
_AUTO_CLEAN_EVERY = 3600        # автоочистка раз в час
_AUTO_CLEAN_FIRST = 90          # первый прогон через 90 с после запуска
_MAX_DAYS = 3650
_PAIR_TTL = 900                  # код сопряжения действует 15 минут
_ID_RE = re.compile(r"^[a-z0-9_]{1,40}$")
_URL_RE = re.compile(r"^https?://[A-Za-z0-9._\-\[\]:]+(/[^\s]*)?$")
_SERVICE_RE = re.compile(r"^notify\.[a-z0-9_]{1,100}$")
_CODE_PREFIX = "HAM1."
UPLOAD_PATH = "/api/ha_messenger/upload"
FILE_PATH = "/api/ha_messenger/file/{file_id}"
_MAX_IMAGE = 8 * 1024 * 1024
_MAX_VOICE = 10 * 1024 * 1024
_MAX_VOICE_SEC = 300
_MIN_FREE = 500 * 1024 * 1024    # не принимаем файлы, если на диске остаётся меньше
_UPLOAD_TTL = 3600
_UPLOAD_MAX_PENDING = 5
_CHUNK = 256 * 1024
_REACTIONS = ("👍", "❤️", "😂", "😮", "😢", "🙏")
_MIME_KIND = {
    "image/jpeg": "image", "image/png": "image", "image/webp": "image", "image/gif": "image",
    "video/mp4": "video", "video/webm": "video", "video/quicktime": "video",
    "audio/webm": "voice", "audio/ogg": "voice", "audio/mp4": "voice", "audio/mpeg": "voice",
    "audio/aac": "voice",
}
_ATT_LABEL = {"image": "📷 Фото", "video": "🎬 Видео", "voice": "🎤 Голосовое сообщение",
              "file": "📎 Файл"}


def _clean_name(name: str) -> str:
    """Имя файла для показа и скачивания: без путей и управляющих символов."""
    name = "".join(ch for ch in str(name) if ch.isprintable() and ch not in "/\\\"")
    return name.strip(" .")[:120]


_SIDE_TYPES = ("receipt", "reaction")   # служебные записи очереди (не сообщения)
_MAX_META = 6000                 # размер заголовка X-HAM-Meta
_MAX_CAPTION = 1000              # подпись к файлу между серверами
_FILE_TIMEOUT = 300
_MAX_REMOTE_FILE = 120 * 1024 * 1024
_MIN_KEEP = 20                  # меньше 20 сообщений на чат ограничивать нельзя
_MSG_ID_RE = re.compile(r"^[A-Za-z0-9-]{8,64}$")

CONF_NOTIFY = "notify"
CONF_NOTIFY_TEXT = "notify_include_text"
CONF_NOTIFY_TARGETS = "notify_targets"
CONF_SHARE_PRESENCE = "share_presence"
CONF_READ_RECEIPTS = "read_receipts"
CONF_SHARE_TYPING = "share_typing"
CONF_SERVER_ID = "server_id"
CONF_SERVER_NAME = "server_name"
CONF_PEERS = "peers"

PEER_SCHEMA = vol.Schema(
    {
        # id соседа = его server_id
        vol.Required("id"): cv.slug,
        vol.Required("name"): cv.string,
        vol.Required("url"): vol.All(cv.url, lambda u: u.rstrip("/")),
        vol.Required("secret"): vol.All(cv.string, vol.Length(min=16)),
        # Явный список имён пользователей или "all"
        vol.Required("users"): vol.Any("all", [cv.string]),
    }
)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Any(
            None,
            vol.Schema(
                {
                    vol.Optional(CONF_NOTIFY, default=True): cv.boolean,
                    vol.Optional(CONF_NOTIFY_TEXT, default=True): cv.boolean,
                    # {"имя или id пользователя": ["notify.xxx", ...]}
                    vol.Optional(CONF_NOTIFY_TARGETS, default={}): {
                        cv.string: vol.All(cv.ensure_list, [cv.string])
                    },
                    vol.Optional(CONF_SHARE_PRESENCE, default=True): cv.boolean,
                    vol.Optional(CONF_READ_RECEIPTS, default=True): cv.boolean,
                    vol.Optional(CONF_SHARE_TYPING, default=True): cv.boolean,
                    vol.Optional(CONF_SERVER_ID): cv.slug,
                    vol.Optional(CONF_SERVER_NAME): cv.string,
                    vol.Optional(CONF_PEERS, default=[]): [PEER_SCHEMA],
                }
            ),
        )
    },
    extra=vol.ALLOW_EXTRA,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


# ---------------------------------------------------------------- state ----

class _State:
    """Runtime state, stored in hass.data[DOMAIN]."""

    def __init__(self, store: Store, data: dict, conf: dict) -> None:
        self.store = store
        self.data = data
        self.conf = conf
        self.hass: HomeAssistant | None = None
        self._presence_saved = 0.0
        self.server_id: str = conf.get(CONF_SERVER_ID) or ""
        self.server_name: str = conf.get(CONF_SERVER_NAME) or self.server_id
        # id соседа -> {"id","name","url","secret","users": set[str]|None}
        self.peers: dict[str, dict[str, Any]] = {}
        self.peer_status: dict[str, dict[str, Any]] = {}
        self.nonces: dict[tuple[str, str], float] = {}
        self.fails: dict[str, list[float]] = {}
        self.rate: dict[str, deque] = {}
        self.outbox_lock = asyncio.Lock()
        self.typing_last: dict[tuple[str, str], float] = {}
        # key -> {"url","users","expires"}: ожидающие код сопряжения (только в памяти)
        self.pending_pairs: dict[str, dict[str, Any]] = {}
        # id загрузки -> {"user","path","mime","size","kind","duration","name","ts"} (загружено, не отправлено)
        self.uploads: dict[str, dict[str, Any]] = {}
        self.default_path: str = ""
        # id(connection) -> {"connection", "msg_id", "user_id", "visible", "chat_id"}
        self.subs: dict[int, dict[str, Any]] = {}
        # call_id -> активный/звонящий вызов (только в памяти)
        self.calls: dict[str, dict[str, Any]] = {}

    def save(self) -> None:
        self.store.async_delay_save(lambda: self.data, 1.0)


def _empty_data() -> dict:
    # chats: только группы; личные чаты вычисляются.
    return {"chats": {}, "messages": {}, "seq": {}, "reads": {},
            "remote_chats": {}, "outbox": [], "presence": {}, "delivered": {},
            "settings": {}, "user_prefs": {}, "files": {}}


def _migrate_v01(old: list) -> dict:
    """Перенос личных сообщений из версии 0.1.x."""
    data = _empty_data()
    for item in old:
        if not isinstance(item, dict):
            continue
        a, b = item.get("sender_id"), item.get("recipient_id")
        if not a or not b or a == b or not item.get("text"):
            continue
        chat_id = _direct_id(a, b)
        seq = data["seq"].get(chat_id, 0) + 1
        data["seq"][chat_id] = seq
        data["messages"].setdefault(chat_id, []).append(
            {
                "id": item.get("id") or uuid.uuid4().hex,
                "seq": seq,
                "sender_id": a,
                "sender_name": item.get("sender_name") or "Пользователь",
                "text": item["text"],
                "timestamp": item.get("timestamp") or _now(),
                "system": False,
            }
        )
    for chat_id, msgs in data["messages"].items():
        data["messages"][chat_id] = msgs[-_MAX_MESSAGES_PER_CHAT:]
    return data


def _direct_id(a: str, b: str) -> str:
    x, y = sorted((a, b))
    return f"d:{x}:{y}"


async def _active_users(hass: HomeAssistant) -> dict[str, Any]:
    """Активные, не служебные пользователи: id -> User."""
    users = await hass.auth.async_get_users()  # это корутина
    return {
        u.id: u for u in users if u.is_active and not u.system_generated
    }


def _uname(user: Any) -> str:
    return (user.name if user is not None else None) or "Пользователь"


def _resolve_chat(state: _State, chat_id: str, me: str, users: dict) -> dict | None:
    """Вернуть чат, если пользователь в нём участвует, иначе None."""
    if chat_id.startswith("d:"):
        parts = chat_id.split(":")
        if len(parts) != 3:
            return None
        a, b = parts[1], parts[2]
        if a >= b or me not in (a, b):
            return None
        other = b if a == me else a
        if other not in users:
            return None
        return {"id": chat_id, "type": "direct", "members": [a, b], "owner": None,
                "name": None, "other": other}
    if chat_id.startswith("r:"):
        parts = chat_id.split(":", 3)
        if len(parts) != 4:
            return None
        _, peer_id, uid, _tail = parts
        peer = state.peers.get(peer_id)
        rc = state.data["remote_chats"].get(chat_id)
        me_user = users.get(me)
        if uid != me or peer is None or rc is None or me_user is None:
            return None
        if not (_peer_allows(peer, _uname(me_user))
                and (rc.get("event") or _peer_allows(peer, rc["remote_name"]))):
            return None
        rc["local_name"] = _uname(me_user)
        return {"id": chat_id, "type": "remote", "members": [me], "owner": None,
                "name": rc["remote_name"], "peer": peer_id, "peer_name": peer["name"],
                "remote_name": rc["remote_name"]}
    chat = state.data["chats"].get(chat_id)
    if chat and me in chat["members"]:
        return chat
    return None


def _norm(name: str | None) -> str:
    return " ".join((name or "").split()).casefold()


def _peer_allows(peer: dict, name: str) -> bool:
    return peer["users"] is None or _norm(name) in peer["users"]


def _ensure_remote_chat(state: _State, peer_id: str, uid: str, remote_name: str,
                        local_name: str | None = None) -> str:
    remote_name = " ".join(remote_name.split())
    chat_id = f"r:{peer_id}:{uid}:{quote(_norm(remote_name), safe='')}"
    rc = state.data["remote_chats"].get(chat_id)
    if rc is None:
        rc = {"peer": peer_id, "remote_name": remote_name}
        state.data["remote_chats"][chat_id] = rc
        state.save()
    if local_name and rc.get("local_name") != local_name:
        rc["local_name"] = local_name
        state.save()
    return chat_id


def _can_manage(chat: dict, user: Any) -> bool:
    return chat["type"] == "group" and (chat["owner"] == user.id or user.is_admin)


def _add_message(state: _State, chat_id: str, sender_id: str | None,
                 sender_name: str, text: str, system: bool = False,
                 msg_id: str | None = None, timestamp: str | None = None,
                 attachment: dict | None = None) -> dict:
    d = state.data
    seq = d["seq"].get(chat_id, 0) + 1
    d["seq"][chat_id] = seq
    msg = {
        "id": msg_id or uuid.uuid4().hex,
        "seq": seq,
        "sender_id": sender_id,
        "sender_name": sender_name,
        "text": text,
        "timestamp": timestamp or _now(),
        "system": system,
        "kind": "text",
    }
    if attachment:
        msg["attachment"] = attachment
    lst = d["messages"].setdefault(chat_id, [])
    lst.append(msg)
    if len(lst) > _MAX_MESSAGES_PER_CHAT:
        removed = lst[: len(lst) - _MAX_MESSAGES_PER_CHAT]
        del lst[: len(lst) - _MAX_MESSAGES_PER_CHAT]
        _drop_files(state, removed)
    state.save()
    return msg


def _chat_members(state: _State, chat_id: str) -> list[str]:
    if chat_id.startswith("d:"):
        return chat_id.split(":")[1:3]
    chat = state.data["chats"].get(chat_id)
    if chat:
        return list(chat["members"])
    return []


def _ptr(state: _State, kind: str, uid: str, chat_id: str) -> int:
    return state.data.get(kind, {}).get(uid, {}).get(chat_id, 0)


def _set_read(state: _State, user_id: str, chat_id: str) -> None:
    """Пользователь прочитал чат до конца."""
    seq = state.data["seq"].get(chat_id, 0)
    reads = state.data["reads"].setdefault(user_id, {})
    old = reads.get(chat_id, 0)
    if old != seq:
        reads[chat_id] = seq
        state.save()
    if seq > old:
        # прочитано => и доставлено
        dl = state.data["delivered"].setdefault(user_id, {})
        if dl.get(chat_id, 0) < seq:
            dl[chat_id] = seq
        _after_pointer(state, user_id, chat_id, "read", old, seq)


def _advance_delivered(state: _State, uid: str, chat_id: str, seq: int) -> None:
    """Сообщения чата до seq дошли до клиента пользователя."""
    dl = state.data["delivered"].setdefault(uid, {})
    old = dl.get(chat_id, 0)
    if seq <= old:
        return
    dl[chat_id] = seq
    state.save()
    if _ptr(state, "reads", uid, chat_id) >= seq:
        return  # уже сообщено событием «прочитано»
    _after_pointer(state, uid, chat_id, "delivered", old, seq)


def _after_pointer(state: _State, uid: str, chat_id: str, kind: str, old: int, new: int) -> None:
    """Сообщить отправителям: «delivered»/«read» до seq=new."""
    if kind == "read" and not state.conf.get(CONF_READ_RECEIPTS, True):
        return
    if chat_id.startswith("r:"):
        _queue_receipt(state, uid, chat_id, kind, old, new)
        return
    _push_event(state, _chat_members(state, chat_id), {
        "event": "receipt", "chat_id": chat_id, "by": uid, "state": kind, "upto": new,
    })


def _queue_receipt(state: _State, uid: str, chat_id: str, kind: str, old: int, new: int) -> None:
    """Поставить в очередь квитанцию соседнему серверу о наших входящих сообщениях."""
    rc = state.data["remote_chats"].get(chat_id)
    if rc is None or rc["peer"] not in state.peers or not rc.get("local_name"):
        return
    ids = [
        m["id"] for m in state.data["messages"].get(chat_id, [])
        if old < m["seq"] <= new and str(m.get("sender_id") or "").startswith("r:")
    ][-200:]
    if not ids or state.hass is None:
        return
    state.data["outbox"].append({
        "type": "receipt", "chat_id": chat_id, "peer": rc["peer"], "state": kind,
        "msg_ids": ids, "from_user": rc["local_name"], "to_user": rc["remote_name"],
        "attempts": 0, "next_try": 0.0, "created": time.time(),
    })
    state.save()
    _kick(state.hass)


def _apply_receipt(state: _State, chat_id: str, uid: str, kind: str, ids: list[str]) -> int:
    """Квитанция от соседа: поднять статус наших исходящих сообщений."""
    n = 0
    for mid in ids:
        m = _find_msg(state, chat_id, mid)
        if m is None or m.get("sender_id") != uid:
            continue
        cur = _RANK.get(m.get("status", ""), -1)
        if cur < 0 or cur >= _RANK[kind]:
            continue  # failed/неизвестно или не повышение
        m["status"] = kind
        m["error"] = ""
        _push_event(state, [uid], {"event": "status", "chat_id": chat_id, "msg_id": m["id"],
                                   "status": kind, "error": ""})
        n += 1
    if n:
        state.save()
    return n


def _msg_view(state: _State, chat: dict, m: dict, me_id: str) -> dict:
    """Своё сообщение вместе с отметками доставки/прочтения получателями."""
    if m.get("system") or m.get("sender_id") != me_id or chat["type"] == "remote":
        return m
    others = [u for u in chat["members"] if u != me_id]
    seq = m["seq"]
    show_read = state.conf.get(CONF_READ_RECEIPTS, True)
    rd = [u for u in others if _ptr(state, "reads", u, chat["id"]) >= seq] if show_read else []
    dl = [u for u in others if u in rd
          or _ptr(state, "delivered", u, chat["id"]) >= seq
          or _ptr(state, "reads", u, chat["id"]) >= seq]
    v = dict(m)
    v["total"] = len(others)
    v["dlv"] = dl
    v["rd"] = rd
    return v


def _unread(state: _State, user_id: str, chat_id: str) -> int:
    last = state.data["reads"].get(user_id, {}).get(chat_id, 0)
    return sum(
        1
        for m in state.data["messages"].get(chat_id, [])
        if m["seq"] > last and not m.get("system") and m.get("sender_id") != user_id
    )


# ------------------------------------------------------------- presence ---

def _touch(state: _State, uid: str, now: float | None = None) -> None:
    """Запомнить время последней активности пользователя."""
    now = now or time.time()
    state.data["presence"][uid] = now
    if now - state._presence_saved > 60:
        state._presence_saved = now
        state.save()


def _is_online(state: _State, uid: str, now: float | None = None) -> bool:
    now = now or time.time()
    return any(
        s["user_id"] == uid and s["visible"] and now - s["seen"] <= _ONLINE_TTL
        for s in state.subs.values()
    )


def _has_app(state: _State, uid: str) -> bool:
    """У пользователя на этом сервере зарегистрировано приложение HA Companion."""
    if state.hass is None:
        return False
    return any(
        e.data.get("user_id") == uid
        for e in state.hass.config_entries.async_entries("mobile_app")
    )


def _presence_info(state: _State, uid: str) -> dict | None:
    """Присутствие пользователя на ЭТОМ сервере (None, если показ отключён)."""
    if not state.conf.get(CONF_SHARE_PRESENCE, True) or _pref(state, uid, "hide_presence"):
        return None
    now = time.time()
    online = _is_online(state, uid, now)
    seen = now if online else state.data["presence"].get(uid)
    return {
        "online": online,
        "last_seen": (
            datetime.fromtimestamp(seen, timezone.utc).isoformat(timespec="seconds")
            if seen else None
        ),
        "app": _has_app(state, uid),
    }


# --------------------------------------------------------- live delivery ---

def _push_event(state: _State, user_ids: list[str], payload: dict) -> None:
    reached: set[str] = set()
    for sub in list(state.subs.values()):
        if sub["user_id"] in user_ids:
            try:
                sub["connection"].send_event(sub["msg_id"], payload)
                reached.add(sub["user_id"])
            except Exception:  # noqa: BLE001
                _LOGGER.debug("Не удалось отправить событие подписчику", exc_info=True)
    if payload.get("event") == "message":
        m = payload.get("message") or {}
        if not m.get("system") and m.get("sender_id"):
            for uid in reached:
                if uid != m["sender_id"]:
                    _advance_delivered(state, uid, payload["chat_id"], m["seq"])


def _notify_services(hass: HomeAssistant, state: _State, user: Any) -> list[tuple[str, bool]]:
    """Сервисы notify для пользователя: [(service, is_mobile_app)]."""
    found: list[tuple[str, bool]] = []
    # 1) автоопределение приложений HA Companion этого пользователя
    for entry in hass.config_entries.async_entries("mobile_app"):
        if entry.data.get("user_id") != user.id:
            continue
        name = entry.data.get("device_name")
        if not name:
            continue
        service = slugify(f"mobile_app_{name}")
        if hass.services.has_service("notify", service):
            found.append((service, True))
    # 2) явные цели из configuration.yaml
    targets = state.conf.get(CONF_NOTIFY_TARGETS) or {}
    for key in (user.id, user.name):
        for target in targets.get(key, []) if key else []:
            domain, _, service = target.partition(".")
            if domain != "notify" or not service:
                _LOGGER.warning("notify_targets: ожидалось notify.<сервис>, получено %s", target)
                continue
            if hass.services.has_service("notify", service):
                found.append((service, False))
            else:
                _LOGGER.warning("Сервис %s не найден", target)
    return found


async def _call_notify(hass: HomeAssistant, service: str, payload: dict) -> None:
    try:
        await hass.services.async_call("notify", service, payload, blocking=True)
    except Exception:  # noqa: BLE001
        _LOGGER.warning("Не удалось отправить уведомление через notify.%s", service, exc_info=True)


def _send_push(hass: HomeAssistant, state: _State, chat: dict, msg: dict,
               sender: Any, recipients: list[Any]) -> None:
    # sender: объект User или строка с именем
    if not state.conf.get(CONF_NOTIFY, True):
        return
    include_text = state.conf.get(CONF_NOTIFY_TEXT, True)
    sender_name = sender if isinstance(sender, str) else _uname(sender)
    if chat["type"] == "direct":
        title = sender_name
    elif chat["type"] == "remote":
        title = f"{sender_name} ({chat['peer_name']})"
    else:
        title = f"{chat['name']}: {sender_name}"
    body = _preview_text(msg)[:_PUSH_PREVIEW] if include_text else "Новое сообщение"
    for user in recipients:
        if _pref(state, user.id, "mute_push"):
            continue
        # Если у человека открыта и видима панель — пуш не нужен.
        if any(s["user_id"] == user.id and s["visible"] for s in state.subs.values()):
            continue
        for service, mobile in _notify_services(hass, state, user):
            payload: dict[str, Any] = {"title": title, "message": body}
            if mobile:
                payload["data"] = {
                    "tag": chat["id"],
                    "group": "ha_messenger",
                    "channel": "Мессенджер",
                    "ttl": 0,
                    "priority": "high",
                    "url": f"/{PANEL_URL_PATH}",
                    "clickAction": f"/{PANEL_URL_PATH}",
                }
            hass.async_create_task(_call_notify(hass, service, payload))


# --------------------------------------------------------------- helpers ---

def _ctx(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> _State | None:
    if connection.user is None:
        connection.send_error(msg["id"], "unauthorized", "Требуется авторизация")
        return None
    return hass.data[DOMAIN]


def _chat_view(state: _State, chat: dict, me: Any, users: dict) -> dict:
    msgs = state.data["messages"].get(chat["id"], [])
    last = msgs[-1] if msgs else None
    if chat["type"] == "direct":
        name = _uname(users.get(chat["other"]))
    else:
        name = chat["name"]
    return {
        "id": chat["id"],
        "type": chat["type"],
        "peer": chat.get("peer"),
        "peer_name": chat.get("peer_name"),
        "presence": _presence_info(state, chat["other"]) if chat["type"] == "direct" else None,
        "name": name,
        "members": chat["members"],
        "owner": chat.get("owner"),
        "can_manage": _can_manage(chat, me),
        "unread": _unread(state, me.id, chat["id"]),
        "last_message": (
            {"text": _preview_text(last), "sender_name": last["sender_name"],
             "timestamp": last["timestamp"], "system": last.get("system", False)}
            if last else None
        ),
    }


def _validate_members(ids: list[str], users: dict) -> list[str] | None:
    clean: list[str] = []
    for i in ids:
        if i not in users:
            return None
        if i not in clean:
            clean.append(i)
    return clean


# ------------------------------------------------- обмен между серверами ---

_ERRORS = {
    "user_not_found": "Пользователь не найден на другом сервере",
    "forbidden": "Переписка с этим пользователем не разрешена на другом сервере",
    "invalid": "Сообщение отклонено другим сервером",
    "unsupported": "Другой сервер не поддерживает этот тип сообщений",
    "disabled": "На другом сервере вложения отключены",
    "too_large": "Другой сервер не принял файл: он слишком большой",
    "no_space": "На другом сервере нет места для файла",
    "storage": "На другом сервере недоступна папка для файлов",
    "checksum": "Файл повреждён при передаче, повторите отправку",
}


def _outbox_entry(msg_id: str, chat_id: str, peer_id: str) -> dict:
    return {"msg_id": msg_id, "chat_id": chat_id, "peer": peer_id,
            "attempts": 0, "next_try": 0.0, "created": time.time()}


def _kick(hass: HomeAssistant) -> None:
    """Попробовать доставить очередь немедленно."""
    hass.async_create_task(_process_outbox(hass))


def _sign(secret: str, frm: str, to: str, ts: str, nonce: str, body: bytes) -> str:
    mac = hmac.new(secret.encode(), digestmod=hashlib.sha256)
    mac.update(f"{frm}\n{to}\n{ts}\n{nonce}\n".encode())
    mac.update(body)
    return mac.hexdigest()


async def _post_peer(hass: HomeAssistant, state: _State, peer: dict, payload: dict,
                     timeout: int = _HTTP_TIMEOUT) -> tuple[int | None, dict | None, str]:
    """Подписанный POST соседу. Возвращает (http_status|None, json|None, ошибка)."""
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    ts = str(int(time.time()))
    nonce = secrets.token_hex(16)
    headers = {
        "Content-Type": "application/json",
        "X-HAM-From": state.server_id,
        "X-HAM-Timestamp": ts,
        "X-HAM-Nonce": nonce,
        "X-HAM-Signature": _sign(peer["secret"], state.server_id, peer["id"], ts, nonce, body),
    }
    try:
        session = async_get_clientsession(hass)
        async with session.post(
            peer["url"] + PEER_PATH, data=body, headers=headers,
            timeout=aiohttp.ClientTimeout(total=timeout),
        ) as resp:
            try:
                data = await resp.json(content_type=None)
            except Exception:  # noqa: BLE001
                data = None
            return resp.status, data if isinstance(data, dict) else None, ""
    except (aiohttp.ClientError, asyncio.TimeoutError) as err:
        return None, None, (str(err) or type(err).__name__)[:200]


def _file_digest(path: str) -> tuple[int, str]:
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            n += len(chunk)
            h.update(chunk)
    return n, h.hexdigest()


async def _post_peer_file(hass: HomeAssistant, state: _State, peer: dict, meta: dict,
                          path: str, timeout: int = _FILE_TIMEOUT
                          ) -> tuple[int | None, dict | None, str]:
    """Сообщение с файлом одним запросом: метаданные в заголовке, файл в теле."""
    meta_b64 = base64.urlsafe_b64encode(
        json.dumps(meta, ensure_ascii=False, separators=(",", ":")).encode()).decode().rstrip("=")
    ts = str(int(time.time()))
    nonce = secrets.token_hex(16)
    headers = {
        "Content-Type": "application/octet-stream",
        "X-HAM-Meta": meta_b64,
        "X-HAM-From": state.server_id,
        "X-HAM-Timestamp": ts,
        "X-HAM-Nonce": nonce,
        "X-HAM-Signature": _sign(peer["secret"], state.server_id, peer["id"], ts, nonce,
                                 meta_b64.encode()),
    }
    f = None
    try:
        f = await hass.async_add_executor_job(open, path, "rb")
        session = async_get_clientsession(hass)
        async with session.post(
            peer["url"] + PEER_FILE_PATH, data=f, headers=headers,
            timeout=aiohttp.ClientTimeout(total=timeout),
        ) as resp:
            try:
                data = await resp.json(content_type=None)
            except Exception:  # noqa: BLE001
                data = None
            return resp.status, data if isinstance(data, dict) else None, ""
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError) as err:
        return None, None, (str(err) or type(err).__name__)[:200]
    finally:
        if f is not None:
            await hass.async_add_executor_job(f.close)


def _set_reaction(item: dict, emoji: str, who: str, on: bool) -> bool:
    r = item.setdefault("reactions", {})
    lst = r.setdefault(emoji, [])
    changed = False
    if on and who not in lst:
        lst.append(who)
        changed = True
    elif not on and who in lst:
        lst.remove(who)
        changed = True
    if not lst:
        r.pop(emoji, None)
    if not r:
        item.pop("reactions", None)
    return changed


def _find_msg(state: _State, chat_id: str, msg_id: str) -> dict | None:
    for m in reversed(state.data["messages"].get(chat_id, [])):
        if m["id"] == msg_id:
            return m
    return None


def _status_event(state: _State, entry: dict, msg: dict) -> None:
    _push_event(state, [msg["sender_id"]], {
        "event": "status", "chat_id": entry["chat_id"], "msg_id": msg["id"],
        "status": msg.get("status"), "error": msg.get("error", ""),
    })


def _finish(state: _State, entry: dict, status: str, error: str = "") -> None:
    if entry in state.data["outbox"]:
        state.data["outbox"].remove(entry)
    msg = _find_msg(state, entry["chat_id"], entry["msg_id"])
    if msg is not None:
        if not (status == "sent" and msg.get("status") in ("delivered", "read")):
            msg["status"] = status
        msg["error"] = error
        _status_event(state, entry, msg)
    state.save()


async def _process_outbox(hass: HomeAssistant) -> None:
    state: _State | None = hass.data.get(DOMAIN)
    if state is None or state.outbox_lock.locked():
        return
    async with state.outbox_lock:
        blocked: set[str] = set()
        for entry in list(state.data["outbox"]):
            now = time.time()
            peer = state.peers.get(entry["peer"])
            if entry.get("type") in _SIDE_TYPES:
                if peer is None or now - entry["created"] > _RECEIPT_TTL:
                    state.data["outbox"].remove(entry)
                    state.save()
                    continue
                if entry["peer"] in blocked or entry["next_try"] > now:
                    continue
                if entry["type"] == "reaction":
                    side = {"action": "reaction", "msg_id": entry["msg_id"],
                            "emoji": entry["emoji"], "on": entry["on"],
                            "from_user": entry["from_user"], "to_user": entry["to_user"]}
                else:
                    side = {"action": "receipt", "state": entry["state"],
                            "msg_ids": entry["msg_ids"],
                            "from_user": entry["from_user"], "to_user": entry["to_user"]}
                status, _data, err = await _post_peer(hass, state, peer, side)
                if status is None or status == 429 or status >= 500:
                    entry["attempts"] += 1
                    entry["next_try"] = now + _BACKOFF[min(entry["attempts"] - 1, len(_BACKOFF) - 1)]
                    blocked.add(peer["id"])
                else:
                    state.data["outbox"].remove(entry)
                state.save()
                continue
            msg = _find_msg(state, entry["chat_id"], entry["msg_id"])
            rc = state.data["remote_chats"].get(entry["chat_id"])
            if msg is None or rc is None:
                state.data["outbox"].remove(entry)
                state.save()
                continue
            if peer is None:
                _finish(state, entry, "failed", "Сервер удалён из настроек")
                continue
            if now - entry["created"] > _OUTBOX_TTL:
                _finish(state, entry, "failed", "Не доставлено за 7 дней")
                continue
            if entry["peer"] in blocked or entry["next_try"] > now:
                continue

            att = msg.get("attachment")
            if att and att.get("deleted"):
                att = None
                if not msg["text"]:
                    _finish(state, entry, "failed", "Вложение удалено до отправки")
                    continue
            if att:
                info = state.data["files"].get(att.get("id"))
                fpath = str(_files_base(state) / info["path"]) if info else ""
                digest = None
                if info and os.path.isfile(fpath):
                    digest = info.get("sha256")
                    if not digest:
                        _n, digest = await hass.async_add_executor_job(_file_digest, fpath)
                        info["sha256"] = digest
                if not digest:
                    _finish(state, entry, "failed", "Файл вложения не найден")
                    continue
                meta = {"msg_id": msg["id"], "kind": att["kind"], "mime": att["mime"],
                        "size": int(att["size"]), "sha256": digest,
                        "from_user": msg["sender_name"], "to_user": rc["remote_name"],
                        "text": msg["text"], "timestamp": msg["timestamp"]}
                if att.get("duration") is not None:
                    meta["duration"] = att["duration"]
                if att.get("name"):
                    meta["name"] = att["name"]
                if msg.get("event"):
                    meta["event"] = True
                status, data, err = await _post_peer_file(hass, state, peer, meta, fpath)
                if status == 404:
                    _finish(state, entry, "failed",
                            "Другой сервер не поддерживает вложения: обновите его до версии 0.9")
                    continue
                if status == 413:
                    _finish(state, entry, "failed", _ERRORS["too_large"])
                    continue
            else:
                payload = {
                    "action": "message", "kind": "text", "msg_id": msg["id"],
                    "from_user": msg["sender_name"], "to_user": rc["remote_name"],
                    "text": msg["text"], "timestamp": msg["timestamp"],
                }
                if msg.get("event"):
                    payload["event"] = True
                status, data, err = await _post_peer(hass, state, peer, payload)
            if status == 200 and data is not None and data.get("ok"):
                state.peer_status[peer["id"]] = {"online": True, "ts": now, "error": ""}
                _finish(state, entry, "sent")
            elif status == 200 and data is not None:
                code = str(data.get("error", "invalid"))
                _finish(state, entry, "failed", _ERRORS.get(code, f"Отклонено: {code}"))
            elif status in (401, 403):
                _finish(state, entry, "failed",
                        "Ошибка авторизации: проверьте ключ, server_id и время на обоих серверах")
            elif status is not None and status < 500 and status != 429:
                _finish(state, entry, "failed", f"Другой сервер ответил кодом {status}")
            else:
                reason = err or f"HTTP {status}"
                entry["attempts"] += 1
                entry["next_try"] = now + _BACKOFF[min(entry["attempts"] - 1, len(_BACKOFF) - 1)]
                blocked.add(peer["id"])
                state.peer_status[peer["id"]] = {"online": False, "ts": now, "error": reason}
                new_err = f"Нет связи с сервером ({reason}), повтор позже"
                if msg.get("error") != new_err:
                    msg["error"] = new_err
                    _status_event(state, entry, msg)
                state.save()


def _fail(state: _State, ip: str, now: float) -> None:
    if len(state.fails) > 1000:
        state.fails.clear()
    state.fails[ip] = [t for t in state.fails.get(ip, []) if now - t < _FAIL_WINDOW] + [now]


def _banned(state: _State, ip: str, now: float) -> bool:
    lst = [t for t in state.fails.get(ip, []) if now - t < _FAIL_WINDOW]
    if lst:
        state.fails[ip] = lst
    else:
        state.fails.pop(ip, None)
    return len(lst) >= _FAIL_LIMIT


def _parse_ts(value: Any, now: float) -> str | None:
    try:
        dt = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    t = dt.timestamp()
    if t < now - _OUTBOX_TTL or t > now + 300:
        return None
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds")


_UNAUTH = ({"ok": False, "error": "unauthorized"}, 401)


async def _handle_peer(hass: HomeAssistant, state: _State | None, request: Any) -> tuple[dict, int]:
    now = time.time()
    ip = request.remote or ""
    if state is not None:
        _expire_pairs(state, now)
    if state is None or not (state.peers or state.pending_pairs):
        return _UNAUTH
    length = request.content_length
    if length is None or length > _MAX_BODY:
        return {"ok": False, "error": "invalid"}, 413
    body = await request.read()

    h = request.headers
    frm = h.get("X-HAM-From", "")
    ts = h.get("X-HAM-Timestamp", "")
    nonce = h.get("X-HAM-Nonce", "")
    sig = h.get("X-HAM-Signature", "")
    peer = state.peers.get(frm)
    fields_ok = (
        ts.isdigit() and len(ts) <= 12 and abs(now - int(ts)) <= _SIG_WINDOW
        and 8 <= len(nonce) <= 64 and bool(sig)
    )
    ok = peer is not None and fields_ok
    if ok:
        expected = _sign(peer["secret"], frm, state.server_id, ts, nonce, body)
        ok = hmac.compare_digest(expected, sig)
    pairing: str | None = None
    if not ok and fields_ok and state.server_id:
        # подпись ключом из ожидающего кода сопряжения (разрешает только действие pair)
        for pkey in list(state.pending_pairs):
            if hmac.compare_digest(_sign(pkey, frm, state.server_id, ts, nonce, body), sig):
                pairing, ok = pkey, True
                break
    if ok and (frm, nonce) in state.nonces:
        ok = False  # повтор перехваченного запроса
    if not ok:
        # Блокировка касается только запросов с неверной подписью: настоящий
        # сосед (даже с общего IP или прокси) не может быть отрезан посторонними.
        _fail(state, ip, now)
        if _banned(state, ip, now):
            if len(state.fails.get(ip, [])) == _FAIL_LIMIT:
                _LOGGER.warning("Много запросов с неверной подписью с адреса %s", ip)
            return {"ok": False, "error": "too_many_requests"}, 429
        return _UNAUTH

    state.nonces[(frm, nonce)] = now + _NONCE_TTL
    if len(state.nonces) > 2000:
        state.nonces = {k: v for k, v in state.nonces.items() if v > now}

    dq = state.rate.setdefault(frm, deque())
    while dq and now - dq[0] > 60:
        dq.popleft()
    if len(dq) >= _RATE_LIMIT:
        return {"ok": False, "error": "too_many_requests"}, 429
    dq.append(now)

    try:
        data = json.loads(body)
    except ValueError:
        return {"ok": False, "error": "invalid"}, 400
    if not isinstance(data, dict):
        return {"ok": False, "error": "invalid"}, 400

    action = data.get("action")
    if pairing is not None:
        if action != "pair":
            return {"ok": False, "error": "invalid"}, 400
        return _complete_pair(state, pairing, frm, data), 200
    if action == "hello":
        return {"ok": True, "server_id": state.server_id,
                "server_name": state.server_name, "version": VERSION,
                "time": int(now)}, 200

    users = await _active_users(hass)
    if action == "users":
        out = []
        for u in users.values():
            if not _peer_allows(peer, _uname(u)):
                continue
            entry: dict[str, Any] = {"name": _uname(u)}
            info = _presence_info(state, u.id)
            if info is not None:
                entry.update(info)
            out.append(entry)
        return {"ok": True, "users": out}, 200

    if action == "message":
        if data.get("kind", "text") != "text":
            return {"ok": False, "error": "unsupported"}, 200
        from_user = " ".join(str(data.get("from_user", "")).split())
        to_user = " ".join(str(data.get("to_user", "")).split())
        text = str(data.get("text", "")).strip()
        msg_id = str(data.get("msg_id", ""))
        if not (from_user and to_user and len(from_user) <= 100 and len(to_user) <= 100
                and 0 < len(text) <= _MAX_TEXT_LENGTH and _MSG_ID_RE.match(msg_id)):
            return {"ok": False, "error": "invalid"}, 200
        event = data.get("event") is True
        if not (_peer_allows(peer, to_user) and (event or _peer_allows(peer, from_user))):
            return {"ok": False, "error": "forbidden"}, 200
        target = next((u for u in users.values() if _norm(_uname(u)) == _norm(to_user)), None)
        if target is None:
            return {"ok": False, "error": "user_not_found"}, 200

        chat_id = _ensure_remote_chat(state, frm, target.id, from_user, _uname(target))
        if event:
            state.data["remote_chats"][chat_id]["event"] = True
        if _find_msg(state, chat_id, msg_id) is not None:
            return {"ok": True, "duplicate": True}, 200  # повторная отправка
        item = _add_message(
            state, chat_id, f"r:{frm}:{_norm(from_user)}", from_user, text,
            msg_id=msg_id, timestamp=_parse_ts(data.get("timestamp"), now),
        )
        chat = _resolve_chat(state, chat_id, target.id, users)
        _push_event(state, [target.id], {"event": "message", "chat_id": chat_id, "message": item})
        if chat is not None:
            _send_push(hass, state, chat, item, from_user, [target])
        return {"ok": True}, 200

    if action == "receipt":
        kind = data.get("state")
        ids = data.get("msg_ids")
        from_user = " ".join(str(data.get("from_user", "")).split())
        to_user = " ".join(str(data.get("to_user", "")).split())
        if (kind not in ("delivered", "read") or not isinstance(ids, list) or len(ids) > 200
                or not from_user or not to_user or len(from_user) > 100 or len(to_user) > 100):
            return {"ok": False, "error": "invalid"}, 200
        if not (_peer_allows(peer, to_user) and _peer_allows(peer, from_user)):
            return {"ok": False, "error": "forbidden"}, 200
        target = next((u for u in users.values() if _norm(_uname(u)) == _norm(to_user)), None)
        if target is None:
            return {"ok": False, "error": "user_not_found"}, 200
        chat_id = f"r:{frm}:{target.id}:{quote(_norm(from_user), safe='')}"
        if chat_id not in state.data["remote_chats"]:
            return {"ok": True, "updated": 0}, 200
        n = _apply_receipt(state, chat_id, target.id, kind, [str(i) for i in ids])
        return {"ok": True, "updated": n}, 200

    if action == "reaction":
        emoji = data.get("emoji")
        on = data.get("on")
        msg_id = str(data.get("msg_id", ""))
        from_user = " ".join(str(data.get("from_user", "")).split())
        to_user = " ".join(str(data.get("to_user", "")).split())
        if (emoji not in _REACTIONS or not isinstance(on, bool) or not _MSG_ID_RE.match(msg_id)
                or not from_user or not to_user or len(from_user) > 100 or len(to_user) > 100):
            return {"ok": False, "error": "invalid"}, 200
        if not (_peer_allows(peer, to_user) and _peer_allows(peer, from_user)):
            return {"ok": False, "error": "forbidden"}, 200
        target = next((u for u in users.values() if _norm(_uname(u)) == _norm(to_user)), None)
        if target is None:
            return {"ok": False, "error": "user_not_found"}, 200
        chat_id = f"r:{frm}:{target.id}:{quote(_norm(from_user), safe='')}"
        item = _find_msg(state, chat_id, msg_id) if chat_id in state.data["remote_chats"] else None
        if item is None or item.get("system"):
            return {"ok": True, "updated": 0}, 200
        if _set_reaction(item, emoji, f"r:{frm}:{_norm(from_user)}", on):
            state.save()
            _push_event(state, [target.id], {
                "event": "reaction", "chat_id": chat_id, "msg_id": item["id"],
                "reactions": item.get("reactions", {})})
        return {"ok": True, "updated": 1}, 200

    if action == "typing":
        from_user = " ".join(str(data.get("from_user", "")).split())
        to_user = " ".join(str(data.get("to_user", "")).split())
        if not from_user or not to_user or len(from_user) > 100 or len(to_user) > 100:
            return {"ok": False, "error": "invalid"}, 200
        if not (_peer_allows(peer, to_user) and _peer_allows(peer, from_user)):
            return {"ok": False, "error": "forbidden"}, 200
        target = next((u for u in users.values() if _norm(_uname(u)) == _norm(to_user)), None)
        if target is None:
            return {"ok": False, "error": "user_not_found"}, 200
        chat_id = f"r:{frm}:{target.id}:{quote(_norm(from_user), safe='')}"
        if chat_id in state.data["remote_chats"]:
            _push_event(state, [target.id], {
                "event": "typing", "chat_id": chat_id,
                "user_id": f"r:{frm}:{_norm(from_user)}", "name": from_user})
        return {"ok": True}, 200

    return {"ok": False, "error": "invalid"}, 400


def _auth_peer(state: _State, request: Any, signed: bytes, now: float
               ) -> tuple[dict | None, tuple[dict, int] | None]:
    """Проверка подписи известного соседа (без режима сопряжения)."""
    ip = request.remote or ""
    h = request.headers
    frm = h.get("X-HAM-From", "")
    ts = h.get("X-HAM-Timestamp", "")
    nonce = h.get("X-HAM-Nonce", "")
    sig = h.get("X-HAM-Signature", "")
    peer = state.peers.get(frm)
    ok = (peer is not None and ts.isdigit() and len(ts) <= 12
          and abs(now - int(ts)) <= _SIG_WINDOW and 8 <= len(nonce) <= 64 and bool(sig))
    if ok:
        ok = hmac.compare_digest(
            _sign(peer["secret"], frm, state.server_id, ts, nonce, signed), sig)
    if ok and (frm, nonce) in state.nonces:
        ok = False
    if not ok:
        _fail(state, ip, now)
        if _banned(state, ip, now):
            return None, ({"ok": False, "error": "too_many_requests"}, 429)
        return None, _UNAUTH
    state.nonces[(frm, nonce)] = now + _NONCE_TTL
    if len(state.nonces) > 2000:
        state.nonces = {k: v for k, v in state.nonces.items() if v > now}
    dq = state.rate.setdefault(frm, deque())
    while dq and now - dq[0] > 60:
        dq.popleft()
    if len(dq) >= _RATE_LIMIT:
        return None, ({"ok": False, "error": "too_many_requests"}, 429)
    dq.append(now)
    return peer, None


async def _drain(request: Any) -> None:
    try:
        async for _chunk in request.content.iter_chunked(_CHUNK):
            pass
    except Exception:  # noqa: BLE001
        pass


async def _handle_peer_file(hass: HomeAssistant, state: _State | None,
                            request: Any) -> tuple[dict, int]:
    now = time.time()
    if state is None or not state.peers:
        return _UNAUTH
    meta_b64 = request.headers.get("X-HAM-Meta", "")
    if not meta_b64 or len(meta_b64) > _MAX_META:
        return {"ok": False, "error": "invalid"}, 400
    peer, err = _auth_peer(state, request, meta_b64.encode(), now)
    if err is not None or peer is None:
        return err or _UNAUTH
    frm = peer["id"]
    try:
        meta = json.loads(base64.urlsafe_b64decode(meta_b64 + "=" * (-len(meta_b64) % 4)))
    except ValueError:
        return {"ok": False, "error": "invalid"}, 400
    if not isinstance(meta, dict):
        return {"ok": False, "error": "invalid"}, 400
    length = request.content_length
    if not length or length <= 0:
        return {"ok": False, "error": "invalid"}, 400
    if length > _MAX_REMOTE_FILE:
        return {"ok": False, "error": "too_large"}, 413

    async def reject(code: str) -> tuple[dict, int]:
        await _drain(request)
        return {"ok": False, "error": code}, 200

    kind = meta.get("kind")
    mime = str(meta.get("mime", "")).lower()
    from_user = " ".join(str(meta.get("from_user", "")).split())
    to_user = " ".join(str(meta.get("to_user", "")).split())
    text = str(meta.get("text", "")).strip()
    msg_id = str(meta.get("msg_id", ""))
    sha = str(meta.get("sha256", "")).lower()
    try:
        size = int(meta.get("size", -1))
    except (TypeError, ValueError):
        size = -1
    if not (from_user and to_user and len(from_user) <= 100 and len(to_user) <= 100
            and len(text) <= _MAX_CAPTION and _MSG_ID_RE.match(msg_id)
            and (_MIME_KIND.get(mime) == kind
                 or (kind == "file" and mime == "application/octet-stream")) and size == length
            and re.fullmatch(r"[0-9a-f]{64}", sha)):
        return await reject("invalid")
    event = meta.get("event") is True
    if not (_peer_allows(peer, to_user) and (event or _peer_allows(peer, from_user))):
        return await reject("forbidden")
    users = await _active_users(hass)
    target = next((u for u in users.values() if _norm(_uname(u)) == _norm(to_user)), None)
    if target is None:
        return await reject("user_not_found")
    chat_id = f"r:{frm}:{target.id}:{quote(_norm(from_user), safe='')}"
    if _find_msg(state, chat_id, msg_id) is not None:
        await _drain(request)
        return {"ok": True, "duplicate": True}, 200
    cfg = _attach_cfg(state)
    if not cfg["enabled"]:
        return await reject("disabled")
    limit = {"image": _MAX_IMAGE, "video": cfg["max_video_remote_mb"] * 1024 * 1024,
             "voice": _MAX_VOICE, "file": cfg["max_video_remote_mb"] * 1024 * 1024}[kind]
    if length > limit:
        return await reject("too_large")
    base = _files_base(state)
    pend = str(base / "pending")
    try:
        free = await hass.async_add_executor_job(_prepare_dir, pend)
    except OSError as e:
        _LOGGER.warning("Папка для файлов недоступна (%s): %s", base, e)
        return await reject("storage")
    if free - length < _MIN_FREE:
        return await reject("no_space")

    tmp = os.path.join(pend, uuid.uuid4().hex)
    digest = hashlib.sha256()
    total = 0
    head = b""
    f = None
    try:
        f = await hass.async_add_executor_job(open, tmp, "wb")
        async for chunk in request.content.iter_chunked(_CHUNK):
            total += len(chunk)
            if total > length:
                raise OverflowError
            if not head:
                head = chunk[:16]
            digest.update(chunk)
            await hass.async_add_executor_job(_write_chunk, f, chunk)
    except Exception:  # noqa: BLE001
        _LOGGER.warning("Приём файла от соседа прерван", exc_info=True)
        if f is not None:
            await hass.async_add_executor_job(f.close)
        _unlink_paths([tmp])
        return {"ok": False, "error": "invalid"}, 400
    await hass.async_add_executor_job(f.close)
    if total != length or digest.hexdigest() != sha:
        _unlink_paths([tmp])
        return {"ok": False, "error": "checksum"}, 200
    if kind != "file" and not _sniff(head, mime):
        _unlink_paths([tmp])
        return {"ok": False, "error": "unsupported"}, 200

    fid = uuid.uuid4().hex
    rel = f"files/{fid[:2]}/{fid}"
    try:
        await hass.async_add_executor_job(_move_file, tmp, str(base / rel))
    except OSError:
        _LOGGER.warning("Не удалось сохранить файл от соседа", exc_info=True)
        _unlink_paths([tmp])
        return {"ok": False, "error": "storage"}, 200
    chat_id = _ensure_remote_chat(state, frm, target.id, from_user, _uname(target))
    if event:
        state.data["remote_chats"][chat_id]["event"] = True
    if _find_msg(state, chat_id, msg_id) is not None:   # параллельный повтор
        _unlink_paths([str(base / rel)])
        return {"ok": True, "duplicate": True}, 200
    state.data["files"][fid] = {"chat_id": chat_id, "path": rel, "mime": mime,
                                "size": total, "kind": kind, "ts": time.time(), "sha256": sha,
                                "name": _clean_name(str(meta.get("name", "")))}
    att: dict[str, Any] = {"id": fid, "kind": kind, "mime": mime, "size": total}
    try:
        dur = float(meta.get("duration"))
        att["duration"] = round(max(0.0, min(dur, float(_MAX_VOICE_SEC) if kind == "voice"
                                              else 86400.0)), 1)
    except (TypeError, ValueError):
        pass
    name = _clean_name(str(meta.get("name", "")))
    if name:
        att["name"] = name
    item = _add_message(
        state, chat_id, f"r:{frm}:{_norm(from_user)}", from_user, text,
        msg_id=msg_id, timestamp=_parse_ts(meta.get("timestamp"), now), attachment=att)
    chat = _resolve_chat(state, chat_id, target.id, users)
    _push_event(state, [target.id], {"event": "message", "chat_id": chat_id, "message": item})
    if chat is not None:
        _send_push(hass, state, chat, item, from_user, [target])
    return {"ok": True}, 200


class PeerFileView(HomeAssistantView):
    """Приём сообщения с файлом от соседнего сервера (подпись HMAC над метаданными)."""

    url = PEER_FILE_PATH
    name = "api:ha_messenger:peer_file"
    requires_auth = False

    async def post(self, request: Any):
        hass = request.app[KEY_HASS]
        payload, status = await _handle_peer_file(hass, hass.data.get(DOMAIN), request)
        return self.json(payload, status)


class PeerView(HomeAssistantView):
    """Приём запросов от соседних серверов (аутентификация — по подписи HMAC)."""

    url = PEER_PATH
    name = "api:ha_messenger:peer"
    requires_auth = False

    async def post(self, request: Any):
        hass = request.app[KEY_HASS]
        payload, status = await _handle_peer(hass, hass.data.get(DOMAIN), request)
        return self.json(payload, status)


# ------------------------------------------------------------ ws commands ---

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/users"})
@websocket_api.async_response
async def ws_users(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    if _ctx(hass, connection, msg) is None:
        return
    users = await _active_users(hass)
    connection.send_result(
        msg["id"],
        {"users": [{"id": u.id, "name": _uname(u)} for u in users.values()]},
    )


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/chats"})
@websocket_api.async_response
async def ws_chats(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    chats = []
    for uid in users:
        if uid == me.id:
            continue
        chats.append(_chat_view(state, _resolve_chat(state, _direct_id(me.id, uid), me.id, users), me, users))
    for chat in state.data["chats"].values():
        if me.id in chat["members"]:
            chats.append(_chat_view(state, chat, me, users))

    for cid in list(state.data["remote_chats"]):
        chat = _resolve_chat(state, cid, me.id, users)
        if chat is not None:
            chats.append(_chat_view(state, chat, me, users))

    chats.sort(key=lambda c: c["name"].lower())
    chats.sort(key=lambda c: c["last_message"]["timestamp"] if c["last_message"] else "", reverse=True)
    connection.send_result(msg["id"], {"chats": chats, "remote_enabled": bool(state.peers),
                                       "server_name": state.server_name})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/messages",
        vol.Required("chat_id"): str,
    }
)
@websocket_api.async_response
async def ws_messages(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    users = await _active_users(hass)
    chat = _resolve_chat(state, msg["chat_id"], connection.user.id, users)
    if chat is None:
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return
    me_id = connection.user.id
    # клиент пользователя получил всю историю чата => «доставлено»
    _advance_delivered(state, me_id, chat["id"], state.data["seq"].get(chat["id"], 0))
    msgs = state.data["messages"].get(chat["id"], [])[-_PAGE:]
    connection.send_result(msg["id"], {
        "messages": [_msg_view(state, chat, m, me_id) for m in msgs]})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/send",
        vol.Required("chat_id"): str,
        vol.Optional("text", default=""): str,
        vol.Optional("attachment_id"): str,
    }
)
@websocket_api.async_response
async def ws_send(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    chat = _resolve_chat(state, msg["chat_id"], me.id, users)
    if chat is None:
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return
    text = msg["text"].strip()
    att_id = msg.get("attachment_id")
    if not text and not att_id:
        connection.send_error(msg["id"], "empty_message", "Сообщение пустое")
        return
    if att_id and chat["type"] == "remote":
        if len(text) > _MAX_CAPTION:
            connection.send_error(msg["id"], "message_too_long",
                                  f"Подпись к файлу для другого сервера — до {_MAX_CAPTION} символов")
            return
        up = state.uploads.get(att_id)
        lim = _attach_cfg(state)["max_video_remote_mb"]
        if up is not None and up["kind"] in ("video", "file") and up["size"] > lim * 1024 * 1024:
            what = "Видео" if up["kind"] == "video" else "Файл"
            connection.send_error(msg["id"], "attachment_too_large",
                                  f"{what} слишком большой для отправки на другой сервер (лимит {lim} МБ)"
                                  .replace("Видео слишком большой", "Видео слишком большое"))
            return
    if len(text) > _MAX_TEXT_LENGTH:
        connection.send_error(
            msg["id"], "message_too_long",
            f"Сообщение не должно превышать {_MAX_TEXT_LENGTH} символов",
        )
        return

    attachment = None
    if att_id:
        attachment = await _commit_upload(hass, state, me.id, att_id, chat["id"])
        if attachment is None:
            connection.send_error(msg["id"], "invalid_attachment",
                                  "Файл не найден или устарел. Прикрепите его заново.")
            return
    item = _add_message(state, chat["id"], me.id, _uname(me), text, attachment=attachment)
    _set_read(state, me.id, chat["id"])
    _touch(state, me.id)
    if chat["type"] == "remote":
        item["status"] = "queued"
        item["error"] = ""
        state.data["outbox"].append(_outbox_entry(item["id"], chat["id"], chat["peer"]))
        state.save()
        _push_event(state, [me.id], {"event": "message", "chat_id": chat["id"], "message": item})
        _kick(hass)
        connection.send_result(msg["id"], {"message": item})
        return
    _push_event(state, chat["members"], {"event": "message", "chat_id": chat["id"], "message": item})
    recipients = [users[i] for i in chat["members"] if i != me.id and i in users]
    _send_push(hass, state, chat, item, me, recipients)
    connection.send_result(msg["id"], {"message": item})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/read", vol.Required("chat_id"): str}
)
@websocket_api.async_response
async def ws_read(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    users = await _active_users(hass)
    chat = _resolve_chat(state, msg["chat_id"], connection.user.id, users)
    if chat is None:
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return
    _set_read(state, connection.user.id, chat["id"])
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/create_group",
        vol.Required("name"): str,
        vol.Required("members"): [str],
    }
)
@websocket_api.async_response
async def ws_create_group(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    name = msg["name"].strip()
    if not name or len(name) > _MAX_GROUP_NAME:
        connection.send_error(msg["id"], "invalid_name",
                              f"Название: от 1 до {_MAX_GROUP_NAME} символов")
        return
    members = _validate_members(msg["members"], users)
    if members is None:
        connection.send_error(msg["id"], "invalid_user", "Недопустимый участник")
        return
    if me.id not in members:
        members.insert(0, me.id)
    if len(members) < 2:
        connection.send_error(msg["id"], "too_few", "В группе должно быть минимум 2 участника")
        return
    if len(members) > _MAX_GROUP_MEMBERS:
        connection.send_error(msg["id"], "too_many", "Слишком много участников")
        return

    chat_id = f"g:{uuid.uuid4().hex}"
    chat = {"id": chat_id, "type": "group", "name": name, "members": members,
            "owner": me.id, "created": _now()}
    state.data["chats"][chat_id] = chat
    _add_message(state, chat_id, None, "", f"{_uname(me)} создал(а) группу «{name}»", system=True)
    _set_read(state, me.id, chat_id)
    _push_event(state, members, {"event": "chat", "chat_id": chat_id})
    connection.send_result(msg["id"], {"chat_id": chat_id})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/update_group",
        vol.Required("chat_id"): str,
        vol.Optional("name"): str,
        vol.Optional("add", default=[]): [str],
        vol.Optional("remove", default=[]): [str],
    }
)
@websocket_api.async_response
async def ws_update_group(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    chat = state.data["chats"].get(msg["chat_id"])
    if chat is None or not (me.id in chat["members"] or me.is_admin):
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return
    if not _can_manage(chat, me):
        connection.send_error(msg["id"], "forbidden", "Только владелец группы или администратор")
        return

    before = list(chat["members"])
    notes: list[str] = []
    if "name" in msg:
        name = msg["name"].strip()
        if not name or len(name) > _MAX_GROUP_NAME:
            connection.send_error(msg["id"], "invalid_name",
                                  f"Название: от 1 до {_MAX_GROUP_NAME} символов")
            return
        if name != chat["name"]:
            notes.append(f"{_uname(me)} переименовал(а) группу в «{name}»")
            chat["name"] = name

    add = _validate_members(msg["add"], users)
    if add is None:
        connection.send_error(msg["id"], "invalid_user", "Недопустимый участник")
        return
    for uid in add:
        if uid not in chat["members"]:
            chat["members"].append(uid)
            notes.append(f"{_uname(me)} добавил(а) {_uname(users[uid])}")
    for uid in msg["remove"]:
        if uid in chat["members"] and uid != chat["owner"]:
            chat["members"].remove(uid)
            state.data["reads"].get(uid, {}).pop(chat["id"], None)
            notes.append(f"{_uname(me)} удалил(а) {_uname(users.get(uid))}")

    if len(chat["members"]) < 2:
        connection.send_error(msg["id"], "too_few", "В группе должно быть минимум 2 участника")
        # откат
        chat["members"] = before
        return
    if len(chat["members"]) > _MAX_GROUP_MEMBERS:
        chat["members"] = before
        connection.send_error(msg["id"], "too_many", "Слишком много участников")
        return

    for note in notes:
        item = _add_message(state, chat["id"], None, "", note, system=True)
        _push_event(state, chat["members"], {"event": "message", "chat_id": chat["id"], "message": item})
    state.save()
    _push_event(state, list(set(before) | set(chat["members"])),
                {"event": "chat", "chat_id": chat["id"]})
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/leave_group", vol.Required("chat_id"): str}
)
@websocket_api.async_response
async def ws_leave_group(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    chat = state.data["chats"].get(msg["chat_id"])
    if chat is None or me.id not in chat["members"]:
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return

    before = list(chat["members"])
    chat["members"].remove(me.id)
    state.data["reads"].get(me.id, {}).pop(chat["id"], None)
    remaining_active = [i for i in chat["members"] if i in users]
    if len(remaining_active) < 1:
        # Никого не осталось — удаляем группу целиком.
        state.data["chats"].pop(chat["id"], None)
        _drop_files(state, state.data["messages"].pop(chat["id"], []))
        state.data["seq"].pop(chat["id"], None)
        for reads in state.data["reads"].values():
            reads.pop(chat["id"], None)
    else:
        if chat["owner"] == me.id:
            chat["owner"] = remaining_active[0]
        item = _add_message(state, chat["id"], None, "", f"{_uname(me)} покинул(а) группу", system=True)
        _push_event(state, chat["members"], {"event": "message", "chat_id": chat["id"], "message": item})
    state.save()
    _push_event(state, before, {"event": "chat", "chat_id": chat["id"]})
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@websocket_api.async_response
async def ws_subscribe(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    key = id(connection)
    state.subs[key] = {
        "connection": connection,
        "msg_id": msg["id"],
        "user_id": connection.user.id,
        "visible": True,
        "chat_id": None,
        "seen": time.time(),
    }
    _touch(state, connection.user.id)
    uid = connection.user.id

    @callback
    def unsub() -> None:
        state.subs.pop(key, None)
        _touch(state, uid)

    connection.subscriptions[msg["id"]] = unsub
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/presence",
        vol.Required("visible"): bool,
        vol.Optional("chat_id"): vol.Any(None, str),
    }
)
@websocket_api.async_response
async def ws_presence(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    sub = state.subs.get(id(connection))
    if sub is not None:
        sub["visible"] = msg["visible"]
        sub["chat_id"] = msg.get("chat_id")
        sub["seen"] = time.time()
        _touch(state, connection.user.id)
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/peers"})
@websocket_api.async_response
async def ws_peers(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    mine = [p for p in state.peers.values() if _peer_allows(p, _uname(me))]

    async def one(peer: dict) -> dict:
        status, data, err = await _post_peer(hass, state, peer, {"action": "users"}, _PEER_INFO_TIMEOUT)
        now = time.time()
        if status == 200 and data is not None and data.get("ok"):
            state.peer_status[peer["id"]] = {"online": True, "ts": now, "error": ""}
            found: dict[str, dict] = {}
            for u in data.get("users", []):
                n = " ".join(str(u.get("name", "")).split()) if isinstance(u, dict) else ""
                if not n or not _peer_allows(peer, n) or _norm(n) in found:
                    continue
                there = None
                if "online" in u:
                    there = {"online": bool(u.get("online")),
                             "last_seen": u.get("last_seen") if isinstance(u.get("last_seen"), str) else None,
                             "app": bool(u.get("app"))}
                # тот же человек на ЭТОМ сервере (по имени)
                twin = next((x for x in users.values() if _norm(_uname(x)) == _norm(n)), None)
                here = _presence_info(state, twin.id) if twin is not None else None
                found[_norm(n)] = {"name": n, "there": there, "here": here}
            pending = [e for e in state.data["outbox"] if e["peer"] == peer["id"]]
            if pending:  # сервер снова доступен — не ждём таймера
                for e in pending:
                    e["next_try"] = 0.0
                _kick(hass)
            return {"id": peer["id"], "name": peer["name"], "online": True, "error": "",
                    "users": sorted(found.values(), key=lambda x: x["name"].casefold())}
        if status in (401, 403):
            reason = "Ошибка авторизации: проверьте ключ, server_id и время на обоих серверах"
        else:
            reason = err or f"HTTP {status}"
        state.peer_status[peer["id"]] = {"online": False, "ts": now, "error": reason}
        return {"id": peer["id"], "name": peer["name"], "online": False,
                "error": reason, "users": []}

    results = await asyncio.gather(*(one(p) for p in mine))
    connection.send_result(msg["id"], {"peers": list(results), "server_name": state.server_name})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/remote_chat",
        vol.Required("peer"): str,
        vol.Required("name"): str,
    }
)
@websocket_api.async_response
async def ws_remote_chat(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    peer = state.peers.get(msg["peer"])
    name = " ".join(msg["name"].split())
    if (peer is None or not name or len(name) > 100
            or not _peer_allows(peer, _uname(me)) or not _peer_allows(peer, name)):
        connection.send_error(msg["id"], "forbidden", "Переписка с этим пользователем не разрешена")
        return
    connection.send_result(msg["id"], {"chat_id": _ensure_remote_chat(
        state, peer["id"], me.id, name, _uname(me))})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/retry",
        vol.Required("chat_id"): str,
        vol.Required("msg_id"): str,
    }
)
@websocket_api.async_response
async def ws_retry(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    users = await _active_users(hass)
    chat = _resolve_chat(state, msg["chat_id"], me.id, users)
    item = _find_msg(state, msg["chat_id"], msg["msg_id"]) if chat else None
    if chat is None or chat["type"] != "remote" or item is None \
            or item.get("sender_id") != me.id or item.get("status") != "failed":
        connection.send_error(msg["id"], "invalid_message", "Сообщение нельзя отправить повторно")
        return
    item["status"] = "queued"
    item["error"] = ""
    entry = _outbox_entry(item["id"], chat["id"], chat["peer"])
    state.data["outbox"].append(entry)
    state.save()
    _status_event(state, entry, item)
    _kick(hass)
    connection.send_result(msg["id"], {})


async def _send_typing_remote(hass: HomeAssistant, state: _State, chat: dict, me: Any) -> None:
    """Сообщить соседу «печатает» (без очереди: сигнал быстро устаревает)."""
    peer = state.peers.get(chat["peer"])
    if peer is None:
        return
    st = state.peer_status.get(peer["id"])
    if st and not st["online"] and time.time() - st["ts"] < 30:
        return  # сосед только что не отвечал — не ждём таймаутов ради сигнала
    await _post_peer(hass, state, peer, {
        "action": "typing", "from_user": _uname(me), "to_user": chat["remote_name"],
    }, _TYPING_POST_TIMEOUT)


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/typing", vol.Required("chat_id"): str}
)
@websocket_api.async_response
async def ws_typing(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    if not state.conf.get(CONF_SHARE_TYPING, True) or _pref(state, me.id, "hide_typing"):
        connection.send_result(msg["id"], {})
        return
    users = await _active_users(hass)
    chat = _resolve_chat(state, msg["chat_id"], me.id, users)
    if chat is None:
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return
    now = time.time()
    key = (me.id, chat["id"])
    if now - state.typing_last.get(key, 0) >= _TYPING_MIN_INTERVAL:
        if len(state.typing_last) > 2000:
            state.typing_last = {k: v for k, v in state.typing_last.items() if now - v < 60}
        state.typing_last[key] = now
        if chat["type"] == "remote":
            hass.async_create_task(_send_typing_remote(hass, state, chat, me))
        else:
            _push_event(state, [u for u in chat["members"] if u != me.id], {
                "event": "typing", "chat_id": chat["id"], "user_id": me.id, "name": _uname(me)})
    connection.send_result(msg["id"], {})


# --------------------------------------------------------------- очистка ----

_SETTINGS_DEFAULTS: dict[str, Any] = {
    "auto_days": 0,            # 0 — не удалять по возрасту
    "auto_max_per_chat": 0,    # 0 — не ограничивать (кроме общего лимита 1000)
    "auto_keep_unread": True,  # автоочистка не трогает непрочитанные сообщения
}


def _settings(state: _State) -> dict[str, Any]:
    cur = state.data.get("settings") or {}
    return {k: cur.get(k, v) for k, v in _SETTINGS_DEFAULTS.items()}


def _ts_epoch(value: Any) -> float | None:
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except (ValueError, TypeError):
        return None


def _chat_audience(chat_id: str, state: _State) -> list[str]:
    """Кому слать события об этом чате (для межсерверного — локальному владельцу)."""
    if chat_id.startswith("r:"):
        parts = chat_id.split(":")
        return [parts[2]] if len(parts) >= 3 else []
    return _chat_members(state, chat_id)


def _in_scope(chat_id: str, scope: str, only: str | None) -> bool:
    if scope == "chat":
        return chat_id == only
    if scope == "local":
        return not chat_id.startswith("r:")
    if scope == "remote":
        return chat_id.startswith("r:")
    return True


def _unread_by_someone(state: _State, chat_id: str, m: dict) -> bool:
    """Сообщение ещё не прочитано кем-то из получателей (по локальным данным)."""
    if m.get("system"):
        return False
    seq = m["seq"]
    sender = m.get("sender_id")
    for uid in _chat_audience(chat_id, state):
        if uid != sender and _ptr(state, "reads", uid, chat_id) < seq:
            return True
    return False


def _cleanup(state: _State, scope: str = "all", chat_id: str | None = None,
             older_days: int | None = None, max_per_chat: int | None = None,
             keep_unread: bool = False, clear_outbox: bool = False) -> dict[str, Any]:
    """Удалить сообщения. older_days=0 — все; None — без критерия по возрасту.

    Непереданные межсерверные сообщения (ещё в очереди) не удаляются, пока
    очередь не очищена явно (clear_outbox).
    """
    d = state.data
    now = time.time()
    dropped_queue = 0
    if clear_outbox:
        for entry in list(d["outbox"]):
            if not _in_scope(entry.get("chat_id", ""), scope, chat_id):
                continue
            d["outbox"].remove(entry)
            dropped_queue += 1
            if entry.get("type") not in _SIDE_TYPES:
                msg = _find_msg(state, entry["chat_id"], entry.get("msg_id", ""))
                if msg is not None:
                    msg["status"] = "failed"
                    msg["error"] = "Очередь очищена администратором"
                    _status_event(state, entry, msg)
    pending = {e.get("msg_id") for e in d["outbox"] if e.get("type") not in _SIDE_TYPES}

    removed = 0
    touched: list[str] = []
    for cid in list(d["messages"]):
        if not _in_scope(cid, scope, chat_id):
            continue
        lst = d["messages"][cid]

        def protected(m: dict, cid: str = cid) -> bool:
            if m["id"] in pending:
                return True
            return keep_unread and _unread_by_someone(state, cid, m)

        keep: list[dict] = []
        for m in lst:
            kill = False
            if older_days is not None and not protected(m):
                t = _ts_epoch(m.get("timestamp"))
                kill = older_days == 0 or t is None or now - t >= older_days * 86400
            if not kill:
                keep.append(m)
        if max_per_chat and len(keep) > max_per_chat:
            excess = len(keep) - max_per_chat
            out: list[dict] = []
            for m in keep:           # от старых к новым
                if excess > 0 and not protected(m):
                    excess -= 1
                    continue
                out.append(m)
            keep = out
        n = len(lst) - len(keep)
        if n:
            keep_ids = {m["id"] for m in keep}
            _drop_files(state, [m for m in lst if m["id"] not in keep_ids])
            removed += n
            touched.append(cid)
            if keep:
                d["messages"][cid] = keep
            else:
                d["messages"].pop(cid, None)
    if removed or dropped_queue:
        state.save()
    for cid in touched:
        _push_event(state, _chat_audience(cid, state), {"event": "cleared", "chat_id": cid})
    return {"removed": removed, "chats": len(touched), "queue": dropped_queue}


def _run_auto_cleanup(state: _State) -> dict[str, Any]:
    st = _settings(state)
    days = int(st["auto_days"]) or None
    cap = int(st["auto_max_per_chat"]) or None
    att_days = int(_cfg(state).get("attach_days", 0) or 0) or None
    res: dict[str, Any] = {"removed": 0, "chats": 0, "queue": 0, "files": 0}
    keep = bool(st["auto_keep_unread"])
    if days is not None or cap is not None:
        res.update(_cleanup(state, "all", None, older_days=days, max_per_chat=cap, keep_unread=keep))
        if res["removed"]:
            _LOGGER.info("Автоочистка: удалено сообщений %s в %s чатах", res["removed"], res["chats"])
    if att_days is not None:
        pr = _purge_attachments(state, "all", None, att_days, keep)
        res["files"] = pr["files"]
        if pr["files"]:
            _LOGGER.info("Автоочистка: удалено вложений %s (%s байт)", pr["files"], pr["bytes"])
    return res


def _chat_title(state: _State, cid: str, users: dict) -> str:
    def nm(uid: str) -> str:
        return _uname(users.get(uid)) if uid in users else "Удалённый пользователь"
    if cid.startswith("d:"):
        parts = cid.split(":")
        return f"{nm(parts[1])} ↔ {nm(parts[2])}" if len(parts) == 3 else cid
    if cid.startswith("g:"):
        c = state.data["chats"].get(cid)
        return f"Группа «{c['name']}»" if c else cid
    rc = state.data["remote_chats"].get(cid)
    if rc:
        peer = state.peers.get(rc["peer"])
        parts = cid.split(":")
        local = nm(parts[2]) if len(parts) >= 3 else "?"
        return f"{local} ↔ {rc['remote_name']} ({peer['name'] if peer else rc['peer']})"
    return cid


def _admin_only(connection: ActiveConnection, msg: dict) -> bool:
    if connection.user is None or not connection.user.is_admin:
        connection.send_error(msg["id"], "forbidden", "Только для администратора")
        return False
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/cleanup_info"})
@websocket_api.async_response
async def ws_cleanup_info(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    users = await _active_users(hass)
    d = state.data
    total = local = remote = 0
    oldest: float | None = None
    chats = []
    for cid, lst in d["messages"].items():
        n = len(lst)
        if not n:
            continue
        total += n
        if cid.startswith("r:"):
            remote += n
        else:
            local += n
        t = _ts_epoch(lst[0].get("timestamp"))
        if t is not None and (oldest is None or t < oldest):
            oldest = t
        chats.append({"id": cid, "title": _chat_title(state, cid, users), "count": n,
                      "remote": cid.startswith("r:")})
    chats.sort(key=lambda c: c["count"], reverse=True)
    outbox = d["outbox"]
    connection.send_result(msg["id"], {
        "total": total, "local": local, "remote": remote,
        "oldest": datetime.fromtimestamp(oldest, timezone.utc).isoformat() if oldest else None,
        "bytes": len(json.dumps(d, ensure_ascii=False).encode("utf-8")),
        "queue_messages": sum(1 for e in outbox if e.get("type") not in _SIDE_TYPES),
        "queue_receipts": sum(1 for e in outbox if e.get("type") in _SIDE_TYPES),
        "attach_files": len(d["files"]),
        "attach_bytes": sum(int(f.get("size", 0)) for f in d["files"].values()),
        "chats": chats[:200],
        "settings": _settings(state),
    })


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/cleanup",
        vol.Required("scope"): vol.In(["all", "local", "remote", "chat"]),
        vol.Optional("chat_id"): str,
        vol.Optional("older_days"): vol.All(int, vol.Range(min=0, max=_MAX_DAYS)),
        vol.Optional("keep_unread", default=False): bool,
        vol.Optional("clear_outbox", default=False): bool,
        vol.Optional("attachments_only", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_cleanup(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    if msg["scope"] == "chat" and not msg.get("chat_id"):
        connection.send_error(msg["id"], "invalid_chat", "Не выбран чат")
        return
    # older_days не задан => удалить всё
    older = msg.get("older_days", 0)
    if msg["attachments_only"]:
        res = _purge_attachments(state, msg["scope"], msg.get("chat_id"), older, msg["keep_unread"])
        res = {"removed": 0, "chats": res["chats"], "queue": 0, "files": res["files"], "bytes": res["bytes"]}
        _LOGGER.info("Очистка вложений (%s): %s файлов", connection.user.name, res["files"])
        connection.send_result(msg["id"], res)
        return
    res = _cleanup(state, msg["scope"], msg.get("chat_id"), older_days=older,
                   keep_unread=msg["keep_unread"], clear_outbox=msg["clear_outbox"])
    _LOGGER.info("Ручная очистка (%s, %s): удалено %s, очередь %s",
                 connection.user.name, msg["scope"], res["removed"], res["queue"])
    connection.send_result(msg["id"], res)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/cleanup_settings",
        vol.Required("auto_days"): vol.All(int, vol.Range(min=0, max=_MAX_DAYS)),
        vol.Required("auto_max_per_chat"): vol.All(
            int, vol.Range(min=0, max=_MAX_MESSAGES_PER_CHAT)),
        vol.Required("auto_keep_unread"): bool,
    }
)
@websocket_api.async_response
async def ws_cleanup_settings(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    cap = msg["auto_max_per_chat"]
    if 0 < cap < _MIN_KEEP:
        connection.send_error(msg["id"], "invalid_format",
                              f"Лимит на чат: 0 (выкл.) или не меньше {_MIN_KEEP}")
        return
    state.data["settings"].update({
        "auto_days": msg["auto_days"],
        "auto_max_per_chat": cap,
        "auto_keep_unread": msg["auto_keep_unread"],
    })
    state.save()
    res = _run_auto_cleanup(state)
    connection.send_result(msg["id"], {"settings": _settings(state), "cleaned": res})


# ------------------------------------------------------------ настройки ----

_GENERAL_KEYS = {
    "notify": CONF_NOTIFY, "notify_include_text": CONF_NOTIFY_TEXT,
    "share_typing": CONF_SHARE_TYPING, "share_presence": CONF_SHARE_PRESENCE,
    "read_receipts": CONF_READ_RECEIPTS,
}
_PREF_KEYS = ("mute_push", "hide_typing", "hide_presence")


def _cfg(state: _State) -> dict[str, Any]:
    return state.data["settings"]


def _pref(state: _State, uid: str, key: str) -> bool:
    """Личная настройка пользователя (действует, только если админ её разрешил)."""
    if not _cfg(state).get("personal_visible", True):
        return False
    return bool(state.data.get("user_prefs", {}).get(uid, {}).get(key, False))


def _clean_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    v = value.strip().rstrip("/")
    return v if _URL_RE.match(v) and len(v) <= 300 else None


def _apply_settings(state: _State) -> None:
    """Применить сохранённые настройки к работающему серверу (без перезапуска)."""
    c = _cfg(state)
    state.conf = {
        CONF_NOTIFY: c.get("notify", True),
        CONF_NOTIFY_TEXT: c.get("notify_include_text", True),
        CONF_SHARE_PRESENCE: c.get("share_presence", True),
        CONF_READ_RECEIPTS: c.get("read_receipts", True),
        CONF_SHARE_TYPING: c.get("share_typing", True),
        CONF_NOTIFY_TARGETS: c.get("notify_targets") or {},
    }
    state.server_id = c.get("server_id") or ""
    state.server_name = c.get("server_name") or state.server_id
    peers: dict[str, dict[str, Any]] = {}
    if state.server_id:
        for p in c.get("peers", []):
            if p["id"] == state.server_id:
                continue
            peers[p["id"]] = {
                "id": p["id"], "name": p["name"], "url": p["url"], "secret": p["secret"],
                "users": None if p["users"] == "all" else {_norm(n) for n in p["users"]},
            }
    state.peers = peers
    for pid in list(state.peer_status):
        if pid not in peers:
            state.peer_status.pop(pid, None)


def _import_yaml(state: _State, yaml_conf: dict, raw_peers: list) -> None:
    """Однократный перенос настроек из configuration.yaml в интерфейс."""
    c = _cfg(state)
    c.update({
        "notify": yaml_conf.get(CONF_NOTIFY, True),
        "notify_include_text": yaml_conf.get(CONF_NOTIFY_TEXT, True),
        "share_presence": yaml_conf.get(CONF_SHARE_PRESENCE, True),
        "read_receipts": yaml_conf.get(CONF_READ_RECEIPTS, True),
        "share_typing": yaml_conf.get(CONF_SHARE_TYPING, True),
        "notify_targets": {k: list(v) for k, v in (yaml_conf.get(CONF_NOTIFY_TARGETS) or {}).items()},
        "server_id": yaml_conf.get(CONF_SERVER_ID) or "",
        "server_name": yaml_conf.get(CONF_SERVER_NAME) or "",
        "peers": [],
        "personal_visible": True,
        "yaml_imported": True,
    })
    if raw_peers and not c["server_id"]:
        _LOGGER.error("Заданы peers, но не указан server_id — обмен между серверами отключён")
        raw_peers = []
    for p in raw_peers:
        if p["id"] == c["server_id"]:
            _LOGGER.error("Сосед %s совпадает с server_id этого сервера, пропущен", p["id"])
            continue
        if p["url"].startswith("http://"):
            _LOGGER.warning("Сосед %s: адрес без HTTPS. Подпись защищает от подделки, "
                            "но не от прослушивания; используйте https://", p["id"])
        c["peers"].append({
            "id": p["id"], "name": p["name"], "url": p["url"].rstrip("/"), "secret": p["secret"],
            "users": "all" if p["users"] == "all" else list(p["users"]),
        })
    if c["server_id"] or c["peers"]:
        _LOGGER.info("Настройки перенесены из configuration.yaml в интерфейс мессенджера. "
                     "Дальше они меняются в интерфейсе, блок YAML можно упростить до «ha_messenger:».")


def _expire_pairs(state: _State, now: float | None = None) -> None:
    now = now or time.time()
    for k in [k for k, v in state.pending_pairs.items() if v["expires"] <= now]:
        state.pending_pairs.pop(k, None)


def _complete_pair(state: _State, key: str, frm: str, data: dict) -> dict:
    """Второй сервер ввёл наш код сопряжения: добавить его как соседа."""
    name = " ".join(str(data.get("name", "")).split())[:60] or frm
    url = _clean_url(data.get("url"))
    if (data.get("id") != frm or not _ID_RE.match(frm) or frm == state.server_id or url is None):
        return {"ok": False, "error": "invalid"}
    info = state.pending_pairs.pop(key, None)
    if info is None:
        return {"ok": False, "error": "invalid"}
    c = _cfg(state)
    c["peers"] = [p for p in c.get("peers", []) if p["id"] != frm] + [{
        "id": frm, "name": name, "url": url, "secret": key, "users": info.get("users", "all")}]
    _apply_settings(state)
    state.save()
    _LOGGER.info("Сопряжение: добавлен сосед %s (%s)", frm, url)
    return {"ok": True, "server_id": state.server_id, "server_name": state.server_name}


def _peer_public(state: _State, p: dict) -> dict:
    st = state.peer_status.get(p["id"])
    return {
        "id": p["id"], "name": p["name"], "url": p["url"], "users": p["users"],
        "key_tail": p["secret"][-4:],
        "status": ({"online": st["online"], "error": st.get("error", ""),
                    "ts": datetime.fromtimestamp(st["ts"], timezone.utc).isoformat(timespec="seconds")}
                   if st else None),
    }


def _admin_view(state: _State, users: dict) -> dict:
    c = _cfg(state)
    d = state.data
    outbox = d["outbox"]
    return {
        "general": {k: bool(c.get(k, True)) for k in _GENERAL_KEYS},
        "personal_visible": bool(c.get("personal_visible", True)),
        "attach": _attach_cfg(state),
        "calls": _calls_cfg(state, secret=False),
        "server": {"id": state.server_id, "name": c.get("server_name") or ""},
        "peers": [_peer_public(state, p) for p in c.get("peers", [])],
        "notify_targets": c.get("notify_targets") or {},
        "users": [{"id": u.id, "name": _uname(u)} for u in users.values()],
        "diag": {
            "version": VERSION,
            "bytes": len(json.dumps(d, ensure_ascii=False).encode("utf-8")),
            "messages": sum(len(v) for v in d["messages"].values()),
            "queue_messages": sum(1 for e in outbox if e.get("type") not in _SIDE_TYPES),
            "queue_receipts": sum(1 for e in outbox if e.get("type") in _SIDE_TYPES),
            "online_clients": len({s["user_id"] for s in state.subs.values()}),
            "pending_pairs": len(state.pending_pairs),
        },
    }


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/settings"})
@websocket_api.async_response
async def ws_settings(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    out: dict[str, Any] = {
        "is_admin": bool(me.is_admin),
        "personal_visible": bool(_cfg(state).get("personal_visible", True)),
        "prefs": {k: bool(state.data["user_prefs"].get(me.id, {}).get(k, False)) for k in _PREF_KEYS},
    }
    out["attach"] = _attach_cfg(state)
    out["calls"] = {"enabled": _calls_cfg(state, secret=False)["enabled"]}
    if me.is_admin:
        out["admin"] = _admin_view(state, await _active_users(hass))
        out["admin"]["attachments"] = await _attach_info(hass, state)
    connection.send_result(msg["id"], out)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/prefs_set",
        **{vol.Optional(k): bool for k in _PREF_KEYS},
    }
)
@websocket_api.async_response
async def ws_prefs_set(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    if not _cfg(state).get("personal_visible", True):
        connection.send_error(msg["id"], "forbidden", "Личные настройки отключены администратором")
        return
    prefs = state.data["user_prefs"].setdefault(connection.user.id, {})
    for k in _PREF_KEYS:
        if k in msg:
            prefs[k] = msg[k]
    state.save()
    connection.send_result(msg["id"], {"prefs": {k: bool(prefs.get(k, False)) for k in _PREF_KEYS}})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/settings_save",
        **{vol.Optional(k): bool for k in _GENERAL_KEYS},
        vol.Optional("personal_visible"): bool,
        vol.Optional("attach_enabled"): bool,
        vol.Optional("max_video_mb"): vol.All(int, vol.Range(min=1, max=500)),
        vol.Optional("max_video_remote_mb"): vol.All(int, vol.Range(min=1, max=100)),
        vol.Optional("max_file_mb"): vol.All(int, vol.Range(min=1, max=500)),
        vol.Optional("attach_days"): vol.All(int, vol.Range(min=0, max=_MAX_DAYS)),
        vol.Optional("calls_enabled"): bool,
        vol.Optional("stun_url"): vol.All(str, vol.Length(max=300)),
        vol.Optional("turn_url"): vol.All(str, vol.Length(max=300)),
        vol.Optional("turn_secret"): vol.All(str, vol.Length(max=200)),
        vol.Optional("server_id"): str,
        vol.Optional("server_name"): vol.All(str, vol.Length(max=60)),
        vol.Optional("notify_targets"): {str: [str]},
    }
)
@websocket_api.async_response
async def ws_settings_save(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    c = _cfg(state)
    new = dict(c)
    for k in (*_GENERAL_KEYS, "personal_visible", "attach_enabled", "max_video_mb",
              "max_video_remote_mb", "max_file_mb", "attach_days"):
        if k in msg:
            new[k] = msg[k]
    for key in ("stun_url", "turn_url"):
        if key in msg:
            val = " ".join(msg[key].replace(",", " ").split())
            if val and not all(_ICE_URL_RE.match(u) for u in val.split()):
                connection.send_error(msg["id"], "invalid_format",
                                      "Адрес: stun:хост:порт или turn:хост:порт (несколько — через пробел)")
                return
            new[key] = val
    if "turn_secret" in msg:
        new["turn_secret"] = msg["turn_secret"].strip()
    if "calls_enabled" in msg:
        new["calls_enabled"] = msg["calls_enabled"]
    if "server_name" in msg:
        new["server_name"] = " ".join(msg["server_name"].split())
    if "server_id" in msg:
        sid = msg["server_id"].strip()
        if sid and not _ID_RE.match(sid):
            connection.send_error(msg["id"], "invalid_format",
                                  "Идентификатор: латинские строчные буквы, цифры и _ (до 40 символов)")
            return
        if not sid and c.get("peers"):
            connection.send_error(msg["id"], "invalid_format",
                                  "Нельзя убрать идентификатор, пока есть соседние серверы")
            return
        if any(p["id"] == sid for p in c.get("peers", [])):
            connection.send_error(msg["id"], "invalid_format",
                                  "Идентификатор совпадает с одним из соседних серверов")
            return
        new["server_id"] = sid
    if "notify_targets" in msg:
        clean: dict[str, list[str]] = {}
        for key, services in msg["notify_targets"].items():
            lst = []
            for sv in services:
                sv = sv.strip()
                if not sv:
                    continue
                if not _SERVICE_RE.match(sv):
                    connection.send_error(msg["id"], "invalid_format",
                                          f"Ожидалось notify.<сервис>, получено «{sv}»")
                    return
                if sv not in lst:
                    lst.append(sv)
            if lst:
                clean[key] = lst
        new["notify_targets"] = clean
    c.update(new)
    _apply_settings(state)
    state.save()
    connection.send_result(msg["id"], {"admin": _admin_view(state, await _active_users(hass))})


def _valid_peer_fields(msg: dict) -> str | None:
    if _clean_url(msg.get("url")) is None:
        return "Адрес должен начинаться с https:// (или http://) и не содержать пробелов"
    if not " ".join(str(msg.get("name", "")).split()):
        return "Укажите название сервера"
    users = msg.get("users", "all")
    if users != "all" and not (isinstance(users, list) and users and all(isinstance(x, str) for x in users)):
        return "Выберите пользователей или «все»"
    return None


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/peer_save",
        vol.Required("peer_id"): str,
        vol.Required("name"): vol.All(str, vol.Length(max=60)),
        vol.Required("url"): str,
        vol.Optional("secret"): vol.All(str, vol.Length(max=200)),
        vol.Optional("users", default="all"): vol.Any("all", [vol.All(str, vol.Length(max=100))]),
        vol.Optional("create", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_peer_save(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    c = _cfg(state)

    def fail(text: str, code: str = "invalid_format") -> None:
        connection.send_error(msg["id"], code, text)

    if not state.server_id:
        fail("Сначала задайте идентификатор этого сервера (раздел «Общие»)")
        return
    pid = msg["peer_id"].strip()
    if not _ID_RE.match(pid):
        fail("Идентификатор соседа: латинские строчные буквы, цифры и _ (до 40 символов)")
        return
    if pid == state.server_id:
        fail("Идентификатор соседа совпадает с идентификатором этого сервера")
        return
    err = _valid_peer_fields(msg)
    if err:
        fail(err)
        return
    existing = next((p for p in c.get("peers", []) if p["id"] == pid), None)
    if msg["create"] and existing is not None:
        fail("Сервер с таким идентификатором уже есть", "exists")
        return
    if existing is None and not msg["create"]:
        fail("Сервер не найден", "not_found")
        return
    secret = msg.get("secret")
    if existing is None and not secret:
        fail("Укажите ключ")
        return
    if secret is not None and secret != "" and len(secret) < 16:
        fail("Ключ должен быть не короче 16 символов")
        return
    entry = {
        "id": pid, "name": " ".join(msg["name"].split()), "url": _clean_url(msg["url"]),
        "secret": secret or existing["secret"],
        "users": "all" if msg["users"] == "all" else list(dict.fromkeys(msg["users"])),
    }
    if entry["url"].startswith("http://"):
        _LOGGER.warning("Сосед %s: адрес без HTTPS — защиты от прослушивания нет", pid)
    c["peers"] = [p for p in c.get("peers", []) if p["id"] != pid] + [entry]
    _apply_settings(state)
    state.save()
    _kick(hass)
    connection.send_result(msg["id"], {"admin": _admin_view(state, await _active_users(hass))})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/peer_delete", vol.Required("peer_id"): str}
)
@websocket_api.async_response
async def ws_peer_delete(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    c = _cfg(state)
    if not any(p["id"] == msg["peer_id"] for p in c.get("peers", [])):
        connection.send_error(msg["id"], "not_found", "Сервер не найден")
        return
    c["peers"] = [p for p in c["peers"] if p["id"] != msg["peer_id"]]
    _apply_settings(state)
    state.save()
    connection.send_result(msg["id"], {"admin": _admin_view(state, await _active_users(hass))})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/peer_key", vol.Required("peer_id"): str}
)
@websocket_api.async_response
async def ws_peer_key(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    p = next((p for p in _cfg(state).get("peers", []) if p["id"] == msg["peer_id"]), None)
    if p is None:
        connection.send_error(msg["id"], "not_found", "Сервер не найден")
        return
    connection.send_result(msg["id"], {"secret": p["secret"]})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/gen_key"})
@websocket_api.async_response
async def ws_gen_key(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    connection.send_result(msg["id"], {"secret": secrets.token_hex(32)})


def _diagnose(state: _State, peer: dict, status: int | None, data: dict | None, err: str) -> dict:
    now = time.time()
    out: dict[str, Any] = {"ok": False, "code": "", "message": "", "remote_id": None,
                           "remote_name": None, "version": None}
    if status is None:
        out.update(code="unreachable", message=f"Адрес недоступен: {err}")
    elif status in (401, 403):
        out.update(code="auth", message=(
            "Сосед не принял подпись. Проверьте: ключ одинаковый на обоих серверах; "
            f"у соседа этот сервер записан как «{state.server_id}»; время на серверах совпадает."))
    elif status == 404:
        out.update(code="not_found", message=(
            "Адрес отвечает, но интеграция мессенджера не найдена: она не установлена "
            "на том сервере, не перезапущена или прокси не пропускает путь /api/ha_messenger/peer."))
    elif status == 429:
        out.update(code="rate", message="Сосед временно ограничил запросы (429). Повторите позже.")
    elif status == 200 and data is not None and data.get("ok"):
        out.update(ok=True, code="ok", remote_id=data.get("server_id"),
                   remote_name=data.get("server_name"), version=data.get("version"))
        msg = f"На связи: {data.get('server_name') or data.get('server_id')}"
        if data.get("server_id") != peer["id"]:
            out.update(ok=False, code="id_mismatch")
            msg = (f"На той стороне идентификатор сервера «{data.get('server_id')}», а у вас он записан "
                   f"как «{peer['id']}». Они должны совпадать.")
        t = data.get("time")
        if isinstance(t, int) and abs(t - now) > 120:
            out.update(ok=False, code="clock")
            msg = f"Часы серверов расходятся на {int(abs(t - now))} с (допустимо до 300). Включите синхронизацию времени."
        out["message"] = msg
    else:
        out.update(code="error", message=f"Неожиданный ответ соседа (HTTP {status})")
    return out


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/peer_test", vol.Required("peer_id"): str}
)
@websocket_api.async_response
async def ws_peer_test(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    peer = state.peers.get(msg["peer_id"])
    if peer is None:
        connection.send_error(msg["id"], "not_found", "Сервер не найден или не задан идентификатор этого сервера")
        return
    status, data, err = await _post_peer(hass, state, peer, {"action": "hello"}, _PEER_INFO_TIMEOUT)
    res = _diagnose(state, peer, status, data, err)
    state.peer_status[peer["id"]] = {"online": res["ok"], "ts": time.time(),
                                     "error": "" if res["ok"] else res["message"]}
    connection.send_result(msg["id"], res)


def _encode_pair(sid: str, name: str, url: str, key: str) -> str:
    raw = json.dumps({"i": sid, "n": name, "u": url, "k": key}, ensure_ascii=False,
                     separators=(",", ":")).encode()
    return _CODE_PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _decode_pair(code: str) -> dict | None:
    code = "".join(str(code).split())
    if not code.startswith(_CODE_PREFIX):
        return None
    b = code[len(_CODE_PREFIX):]
    try:
        d = json.loads(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)))
    except (ValueError, TypeError):
        return None
    if not isinstance(d, dict) or not all(isinstance(d.get(k), str) for k in ("i", "n", "u", "k")):
        return None
    if not _ID_RE.match(d["i"]) or _clean_url(d["u"]) is None or len(d["k"]) < 16:
        return None
    return {"id": d["i"], "name": d["n"][:60] or d["i"], "url": _clean_url(d["u"]), "key": d["k"]}


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/pair_create", vol.Required("url"): str}
)
@websocket_api.async_response
async def ws_pair_create(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    url = _clean_url(msg["url"])
    if not state.server_id:
        connection.send_error(msg["id"], "invalid_format",
                              "Сначала задайте идентификатор этого сервера (раздел «Общие»)")
        return
    if url is None:
        connection.send_error(msg["id"], "invalid_format", "Некорректный адрес этого сервера")
        return
    _expire_pairs(state)
    if len(state.pending_pairs) >= 5:
        connection.send_error(msg["id"], "invalid_format", "Слишком много активных кодов; отмените лишние")
        return
    key = secrets.token_hex(32)
    state.pending_pairs[key] = {"url": url, "users": "all", "expires": time.time() + _PAIR_TTL}
    connection.send_result(msg["id"], {
        "code": _encode_pair(state.server_id, _cfg(state).get("server_name") or state.server_id, url, key),
        "ttl": _PAIR_TTL})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/pair_cancel"})
@websocket_api.async_response
async def ws_pair_cancel(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return
    state.pending_pairs.clear()
    connection.send_result(msg["id"], {})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/pair_accept",
        vol.Required("code"): vol.All(str, vol.Length(max=2000)),
        vol.Required("url"): str,
        vol.Optional("replace", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_pair_accept(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return

    def fail(text: str, code: str = "invalid_format") -> None:
        connection.send_error(msg["id"], code, text)

    if not state.server_id:
        fail("Сначала задайте идентификатор этого сервера (раздел «Общие»)")
        return
    own_url = _clean_url(msg["url"])
    if own_url is None:
        fail("Некорректный адрес этого сервера")
        return
    info = _decode_pair(msg["code"])
    if info is None:
        fail("Код сопряжения не распознан. Скопируйте его целиком.")
        return
    if info["id"] == state.server_id:
        fail("Идентификатор сервера в коде совпадает с идентификатором этого сервера. "
             "У двух серверов должны быть разные идентификаторы.")
        return
    c = _cfg(state)
    if any(p["id"] == info["id"] for p in c.get("peers", [])) and not msg["replace"]:
        fail(f"Сервер «{info['id']}» уже подключён. Подтвердите замену ключа.", "exists")
        return
    peer = {"id": info["id"], "name": info["name"], "url": info["url"], "secret": info["key"]}
    own_name = c.get("server_name") or state.server_id
    status, data, err = await _post_peer(hass, state, peer, {
        "action": "pair", "id": state.server_id, "name": own_name, "url": own_url}, 10)
    if status == 200 and data is not None and data.get("ok"):
        c["peers"] = [p for p in c.get("peers", []) if p["id"] != info["id"]] + [{
            "id": info["id"], "name": info["name"], "url": info["url"], "secret": info["key"],
            "users": "all"}]
        _apply_settings(state)
        state.save()
        _kick(hass)
        _LOGGER.info("Сопряжение: подключён сервер %s", info["id"])
        connection.send_result(msg["id"], {"admin": _admin_view(state, await _active_users(hass)),
                                           "peer_id": info["id"]})
        return
    if status is None:
        fail(f"Не удалось связаться с {info['url']}: {err}", "unreachable")
    elif status in (401, 403):
        fail("Тот сервер не принял код: он устарел (действует 15 минут), уже использован "
             "или отменён. Создайте новый код.", "rejected")
    elif status == 200 and data is not None:
        fail("Тот сервер отклонил сопряжение. Проверьте идентификаторы серверов.", "rejected")
    else:
        fail(f"Неожиданный ответ другого сервера (HTTP {status})", "rejected")


# ------------------------------------------------------------ вложения -----

def _preview_text(m: dict) -> str:
    a = m.get("attachment")
    t = m.get("text") or ""
    if not a:
        return t
    label = _ATT_LABEL.get(a.get("kind"), "Вложение")
    if a.get("kind") == "file" and a.get("name") and not a.get("deleted"):
        label = f"📎 {a['name']}"
    if a.get("deleted"):
        label += " (удалено)"
    return f"{label}: {t}" if t else label


def _attach_cfg(state: _State) -> dict[str, Any]:
    c = _cfg(state)
    return {
        "enabled": bool(c.get("attach_enabled", True)),
        "max_video_mb": int(c.get("max_video_mb", 25) or 25),
        "max_file_mb": int(c.get("max_file_mb", 25) or 25),
        "max_video_remote_mb": int(c.get("max_video_remote_mb", 15) or 15),
        "days": int(c.get("attach_days", 0) or 0),
    }


def _default_files_path(hass: HomeAssistant) -> str:
    """Папка по умолчанию: /media/ha_messenger (её можно исключить из резервных копий)."""
    if os.path.isdir("/media"):
        return "/media/ha_messenger"
    return hass.config.path("ha_messenger_files")


def _files_base(state: _State) -> Path:
    return Path(_cfg(state).get("attach_path") or state.default_path)


def _unlink_paths(paths: list[str]) -> None:
    for p in paths:
        try:
            os.unlink(p)
        except OSError:
            pass


def _drop_files(state: _State, msgs: list[dict]) -> None:
    """Удалить с диска файлы вложений удаляемых сообщений."""
    paths: list[str] = []
    base = _files_base(state)
    for m in msgs:
        a = m.get("attachment")
        if not a or not a.get("id"):
            continue
        info = state.data["files"].pop(a["id"], None)
        if info:
            paths.append(str(base / info["path"]))
    if paths and state.hass is not None:
        state.hass.async_add_executor_job(_unlink_paths, paths)


def _purge_attachments(state: _State, scope: str, chat_id: str | None,
                       older_days: int, keep_unread: bool) -> dict[str, int]:
    """Удалить файлы вложений (сообщения остаются с пометкой «удалено»)."""
    now = time.time()
    files = nbytes = 0
    touched: list[str] = []
    dead: list[dict] = []
    queued = {e.get("msg_id") for e in state.data["outbox"] if e.get("type") not in _SIDE_TYPES}
    for cid, lst in state.data["messages"].items():
        if not _in_scope(cid, scope, chat_id):
            continue
        hit = False
        for m in lst:
            a = m.get("attachment")
            if not a or a.get("deleted") or m.get("id") in queued:
                continue
            t = _ts_epoch(m.get("timestamp"))
            if older_days and t is not None and now - t < older_days * 86400:
                continue
            if keep_unread and _unread_by_someone(state, cid, m):
                continue
            nbytes += int(a.get("size", 0))
            dead.append({"attachment": dict(a)})
            m["attachment"] = {"kind": a.get("kind"), "deleted": True}
            files += 1
            hit = True
        if hit:
            touched.append(cid)
    _drop_files(state, dead)
    if files:
        state.save()
    for cid in touched:
        _push_event(state, _chat_audience(cid, state), {"event": "cleared", "chat_id": cid})
    return {"files": files, "bytes": nbytes, "chats": len(touched)}


def _sniff(head: bytes, mime: str) -> bool:
    if mime == "image/jpeg":
        return head[:3] == b"\xff\xd8\xff"
    if mime == "image/png":
        return head[:4] == b"\x89PNG"
    if mime == "image/webp":
        return head[:4] == b"RIFF" and head[8:12] == b"WEBP"
    if mime == "image/gif":
        return head[:4] == b"GIF8"
    if mime in ("video/mp4", "video/quicktime", "audio/mp4", "audio/aac"):
        return head[4:8] == b"ftyp" or head[:2] == b"\xff\xf1" or head[:2] == b"\xff\xf9"
    if mime in ("video/webm", "audio/webm"):
        return head[:4] == b"\x1a\x45\xdf\xa3"
    if mime == "audio/ogg":
        return head[:4] == b"OggS"
    if mime == "audio/mpeg":
        return head[:3] == b"ID3" or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
    return False


def _prepare_dir(path: str) -> int:
    """Создать папку, проверить запись; вернуть свободное место (байт)."""
    os.makedirs(path, exist_ok=True)
    probe = os.path.join(path, f".w{uuid.uuid4().hex[:8]}")
    with open(probe, "wb") as f:
        f.write(b"x")
    os.unlink(probe)
    return shutil.disk_usage(path).free


def _disk_info(path: str) -> dict[str, Any]:
    p = path
    while p and not os.path.exists(p):
        parent = os.path.dirname(p)
        if parent == p:
            break
        p = parent
    try:
        u = shutil.disk_usage(p or "/")
        return {"free": u.free, "total": u.total, "exists": os.path.isdir(path)}
    except OSError:
        return {"free": None, "total": None, "exists": False}


async def _attach_info(hass: HomeAssistant, state: _State) -> dict[str, Any]:
    base = str(_files_base(state))
    disk = await hass.async_add_executor_job(_disk_info, base)
    files = state.data["files"]
    return {
        "enabled": _attach_cfg(state)["enabled"],
        "path": base, "default_path": state.default_path,
        "custom_path": bool(_cfg(state).get("attach_path")),
        "files": len(files), "bytes": sum(int(f.get("size", 0)) for f in files.values()),
        "free": disk["free"], "total": disk["total"], "exists": disk["exists"],
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "max_video_mb": _attach_cfg(state)["max_video_mb"],
        "max_video_remote_mb": _attach_cfg(state)["max_video_remote_mb"],
        "max_file_mb": _attach_cfg(state)["max_file_mb"],
        "days": _attach_cfg(state)["days"],
    }


async def _transcode_voice(src: str, dst: str) -> bool:
    """Привести голосовое к AAC/M4A (играет на всех телефонах). Нужен ffmpeg."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return False
    try:
        proc = await asyncio.create_subprocess_exec(
            ff, "-y", "-v", "error", "-i", src, "-vn", "-c:a", "aac", "-b:a", "48k",
            "-movflags", "+faststart", "-f", "mp4", dst,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        try:
            await asyncio.wait_for(proc.wait(), 60)
        except asyncio.TimeoutError:
            proc.kill()
            return False
        return proc.returncode == 0 and os.path.getsize(dst) > 0
    except (OSError, ValueError):
        return False


def _write_chunk(f: Any, chunk: bytes) -> None:
    f.write(chunk)


async def _handle_upload(hass: HomeAssistant, state: _State | None, user: Any,
                         request: Any) -> tuple[dict, int]:
    if state is None or user is None:
        return {"ok": False, "error": "unauthorized"}, 401
    cfg = _attach_cfg(state)
    if not cfg["enabled"]:
        return {"ok": False, "error": "disabled"}, 403
    h = request.headers
    mime = h.get("Content-Type", "").split(";")[0].strip().lower()
    kind = _MIME_KIND.get(mime)
    if kind is None and h.get("X-HAM-Kind", "") == "file":
        kind, mime = "file", "application/octet-stream"
    if kind is None:
        return {"ok": False, "error": "unsupported"}, 415
    length = request.content_length
    if not length or length <= 0:
        return {"ok": False, "error": "invalid"}, 400
    limit = {"image": _MAX_IMAGE, "video": cfg["max_video_mb"] * 1024 * 1024,
             "voice": _MAX_VOICE, "file": cfg["max_file_mb"] * 1024 * 1024}[kind]
    if length > limit:
        return {"ok": False, "error": "too_large", "limit": limit}, 413
    _expire_uploads(state)
    if sum(1 for u in state.uploads.values() if u["user"] == user.id) >= _UPLOAD_MAX_PENDING:
        return {"ok": False, "error": "too_many"}, 429
    base = _files_base(state)
    pend = str(base / "pending")
    try:
        free = await hass.async_add_executor_job(_prepare_dir, pend)
    except OSError as err:
        _LOGGER.warning("Папка для файлов недоступна (%s): %s", base, err)
        return {"ok": False, "error": "storage", "detail": str(err)[:200]}, 507
    if free - length < _MIN_FREE:
        return {"ok": False, "error": "no_space"}, 507

    uid = uuid.uuid4().hex
    path = os.path.join(pend, uid)
    total = 0
    head = b""
    f = None
    try:
        f = await hass.async_add_executor_job(open, path, "wb")
        async for chunk in request.content.iter_chunked(_CHUNK):
            total += len(chunk)
            if total > limit:
                raise OverflowError
            if not head:
                head = chunk[:16]
            await hass.async_add_executor_job(_write_chunk, f, chunk)
    except OverflowError:
        await hass.async_add_executor_job(f.close)
        _unlink_paths([path])
        return {"ok": False, "error": "too_large", "limit": limit}, 413
    except Exception:  # noqa: BLE001
        _LOGGER.warning("Загрузка файла прервана", exc_info=True)
        if f is not None:
            await hass.async_add_executor_job(f.close)
        _unlink_paths([path])
        return {"ok": False, "error": "invalid"}, 400
    await hass.async_add_executor_job(f.close)
    if total == 0 or (kind != "file" and not _sniff(head, mime)):
        _unlink_paths([path])
        return {"ok": False, "error": "unsupported"}, 415

    duration: float | None = None
    try:
        duration = max(0.0, min(float(h.get("X-HAM-Duration", "")), float(_MAX_VOICE_SEC) if kind == "voice" else 86400.0))
    except ValueError:
        pass
    if kind == "voice" and duration is not None and duration > _MAX_VOICE_SEC:
        duration = float(_MAX_VOICE_SEC)
    name = ""
    try:
        from urllib.parse import unquote
        name = _clean_name(unquote(h.get("X-HAM-Name", "")))
    except Exception:  # noqa: BLE001
        pass
    if kind == "voice" and mime not in ("audio/mp4", "audio/mpeg", "audio/aac"):
        out = path + ".m4a"
        if await _transcode_voice(path, out):
            _unlink_paths([path])
            path, mime = out, "audio/mp4"
            total = os.path.getsize(out)
    state.uploads[uid] = {"user": user.id, "path": path, "mime": mime, "size": total,
                          "kind": kind, "duration": duration, "name": name, "ts": time.time()}
    return {"ok": True, "upload_id": uid, "kind": kind, "mime": mime, "size": total,
            "duration": duration}, 200


def _expire_uploads(state: _State) -> None:
    now = time.time()
    dead = [k for k, v in state.uploads.items() if now - v["ts"] > _UPLOAD_TTL]
    paths = [state.uploads.pop(k)["path"] for k in dead]
    if paths:
        _unlink_paths(paths)


def _move_file(src: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src, dst)


async def _commit_upload(hass: HomeAssistant, state: _State, user_id: str, upload_id: str,
                         chat_id: str) -> dict | None:
    """Прикрепить загруженный файл к сообщению: перенести на постоянное место."""
    up = state.uploads.get(upload_id)
    if up is None or up["user"] != user_id or time.time() - up["ts"] > _UPLOAD_TTL:
        return None
    rel = f"files/{upload_id[:2]}/{upload_id}"
    try:
        await hass.async_add_executor_job(_move_file, up["path"], str(_files_base(state) / rel))
    except OSError:
        _LOGGER.warning("Не удалось сохранить вложение", exc_info=True)
        return None
    state.uploads.pop(upload_id, None)
    state.data["files"][upload_id] = {
        "chat_id": chat_id, "path": rel, "mime": up["mime"], "size": up["size"],
        "kind": up["kind"], "ts": time.time(), "name": up.get("name", "")}
    att = {"id": upload_id, "kind": up["kind"], "mime": up["mime"], "size": up["size"]}
    if up["duration"] is not None:
        att["duration"] = round(up["duration"], 1)
    if up["name"]:
        att["name"] = up["name"]
    state.save()
    return att


def _can_access_chat(state: _State, user_id: str, chat_id: str) -> bool:
    return user_id in _chat_audience(chat_id, state)


async def _handle_file(hass: HomeAssistant, state: _State | None, user: Any,
                       file_id: str) -> web.StreamResponse:
    if state is None or user is None:
        return web.Response(status=401)
    info = state.data["files"].get(file_id)
    if info is None or not _can_access_chat(state, user.id, info["chat_id"]):
        return web.Response(status=404)   # чужие файлы не выдаём и не подтверждаем
    path = str(_files_base(state) / info["path"])
    if not await hass.async_add_executor_job(os.path.isfile, path):
        return web.Response(status=404)
    headers = {
        "Content-Type": info["mime"],
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox",
        "Cache-Control": "private, max-age=86400",
    }
    if info.get("kind") == "file":   # произвольные файлы только скачиваются, не открываются в браузере
        headers["Content-Type"] = "application/octet-stream"
        headers["Content-Disposition"] = (
            "attachment; filename=\"file\"; filename*=UTF-8''" + quote(info.get("name") or "file", safe=""))
    return web.FileResponse(path, headers=headers)


class UploadView(HomeAssistantView):
    """Загрузка вложения (тело запроса — сам файл; авторизация HA)."""

    url = UPLOAD_PATH
    name = "api:ha_messenger:upload"
    requires_auth = True

    async def post(self, request: Any):
        hass = request.app[KEY_HASS]
        payload, status = await _handle_upload(
            hass, hass.data.get(DOMAIN), request.get("hass_user"), request)
        return self.json(payload, status)


class FileView(HomeAssistantView):
    """Выдача вложения участнику чата (в том числе по подписанной ссылке)."""

    url = FILE_PATH
    name = "api:ha_messenger:file"
    requires_auth = True

    async def get(self, request: Any, file_id: str):
        hass = request.app[KEY_HASS]
        return await _handle_file(hass, hass.data.get(DOMAIN), request.get("hass_user"), file_id)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/react",
        vol.Required("chat_id"): str,
        vol.Required("msg_id"): str,
        vol.Required("emoji"): str,
    }
)
@websocket_api.async_response
async def ws_react(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    if msg["emoji"] not in _REACTIONS:
        connection.send_error(msg["id"], "invalid_format", "Недопустимая реакция")
        return
    me = connection.user
    users = await _active_users(hass)
    chat = _resolve_chat(state, msg["chat_id"], me.id, users)
    if chat is None:
        connection.send_error(msg["id"], "invalid_chat", "Чат недоступен")
        return
    item = _find_msg(state, chat["id"], msg["msg_id"])
    if item is None or item.get("system"):
        connection.send_error(msg["id"], "invalid_message", "Сообщение не найдено")
        return
    on = me.id not in item.get("reactions", {}).get(msg["emoji"], [])
    _set_reaction(item, msg["emoji"], me.id, on)
    if chat["type"] == "remote":
        ob = state.data["outbox"]
        ob[:] = [e for e in ob if not (e.get("type") == "reaction"
                                       and e.get("chat_id") == chat["id"]
                                       and e.get("msg_id") == item["id"]
                                       and e.get("emoji") == msg["emoji"])]
        entry = _outbox_entry(item["id"], chat["id"], chat["peer"])
        entry.update({"type": "reaction", "emoji": msg["emoji"], "on": on,
                      "from_user": _uname(me), "to_user": chat["remote_name"]})
        ob.append(entry)
        _kick(hass)
    state.save()
    _push_event(state, chat["members"], {
        "event": "reaction", "chat_id": chat["id"], "msg_id": item["id"],
        "reactions": item.get("reactions", {})})
    connection.send_result(msg["id"], {"reactions": item.get("reactions", {})})


def _copy_files(pairs: list[tuple[str, str]]) -> None:
    done: list[str] = []
    try:
        for src, dst in pairs:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.isfile(src):
                shutil.copy2(src, dst)
                done.append(dst)
    except OSError:
        _unlink_paths(done)
        raise


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/attach_path",
        vol.Required("path"): vol.All(str, vol.Length(max=300)),
        vol.Optional("move", default=True): bool,
    }
)
@websocket_api.async_response
async def ws_attach_path(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None or not _admin_only(connection, msg):
        return

    def fail(text: str) -> None:
        connection.send_error(msg["id"], "invalid_format", text)

    raw = msg["path"].strip()
    c = _cfg(state)
    new_path = raw or state.default_path          # пусто = папка по умолчанию
    if not os.path.isabs(new_path) or ".." in Path(new_path).parts:
        fail("Укажите полный путь, например /media/ha_messenger")
        return
    new_path = os.path.normpath(new_path)
    old_base = _files_base(state)
    if Path(new_path) == old_base:
        connection.send_result(msg["id"], {"attachments": await _attach_info(hass, state)})
        return
    try:
        free = await hass.async_add_executor_job(_prepare_dir, new_path)
    except OSError as err:
        fail(f"Не удалось создать папку или записать в неё: {err}")
        return
    files = state.data["files"]
    need = sum(int(f.get("size", 0)) for f in files.values())
    if msg["move"] and files:
        if free - need < _MIN_FREE:
            fail("В новой папке не хватает свободного места для переноса файлов")
            return
        pairs = [(str(old_base / f["path"]), str(Path(new_path) / f["path"])) for f in files.values()]
        try:
            await hass.async_add_executor_job(_copy_files, pairs)
        except OSError as err:
            fail(f"Перенос не удался, настройки не изменены: {err}")
            return
        c["attach_path"] = "" if new_path == state.default_path else new_path
        state.save()
        await hass.async_add_executor_job(_unlink_paths, [a for a, _ in pairs])
    else:
        c["attach_path"] = "" if new_path == state.default_path else new_path
        state.save()
    _LOGGER.info("Папка для вложений: %s", new_path)
    connection.send_result(msg["id"], {"attachments": await _attach_info(hass, state)})


# ------------------------------------------------------------- звонки ---

_CALL_RING = 45                  # сколько секунд звонок ждёт ответа
_CALL_LOST = 30                  # сколько секунд участник может быть «не на связи»
_CALL_DATA_MAX = 20000
_DEFAULT_STUN = "stun:stun.l.google.com:19302"
_ICE_URL_RE = re.compile(r"^(stun|stuns|turn|turns):[A-Za-z0-9._\-\[\]:]+(\?transport=(udp|tcp))?$")
_CALL_TAG = "ha_messenger_call"


def _calls_cfg(state: _State, secret: bool = True) -> dict[str, Any]:
    c = _cfg(state)
    out = {
        "enabled": bool(c.get("calls_enabled", True)),
        "stun_url": c.get("stun_url", _DEFAULT_STUN) if "stun_url" in c else _DEFAULT_STUN,
        "turn_url": c.get("turn_url", ""),
        "turn_secret_set": bool(c.get("turn_secret")),
    }
    if secret:
        out["turn_secret"] = c.get("turn_secret", "")
    return out


def _ice_servers(state: _State, uid: str) -> list[dict[str, Any]]:
    c = _calls_cfg(state)
    servers: list[dict[str, Any]] = []
    stun = [u for u in c["stun_url"].split() if u]
    if stun:
        servers.append({"urls": stun})
    turn = [u for u in c["turn_url"].split() if u]
    if turn and c["turn_secret"]:
        username = f"{int(time.time()) + 6 * 3600}:{uid[:8]}"
        cred = base64.b64encode(
            hmac.new(c["turn_secret"].encode(), username.encode(), hashlib.sha1).digest()).decode()
        servers.append({"urls": turn, "username": username, "credential": cred})
    return servers


def _call_of(state: _State, uid: str) -> dict | None:
    for call in state.calls.values():
        if uid in (call["caller"], call["callee"]):
            return call
    return None


def _call_push(hass: HomeAssistant, state: _State, user: Any, caller_name: str) -> None:
    if not state.conf.get(CONF_NOTIFY, True) or _pref(state, user.id, "mute_push"):
        return
    if any(s["user_id"] == user.id and s["visible"] for s in state.subs.values()):
        return
    for service, mobile in _notify_services(hass, state, user):
        payload: dict[str, Any] = {"title": "📞 Входящий звонок", "message": f"{caller_name} звонит"}
        if mobile:
            payload["data"] = {"tag": _CALL_TAG, "group": "ha_messenger", "channel": "Звонки",
                               "importance": "high", "priority": "high", "ttl": 0,
                               "url": f"/{PANEL_URL_PATH}", "clickAction": f"/{PANEL_URL_PATH}"}
        hass.async_create_task(_call_notify(hass, service, payload))


def _call_push_clear(hass: HomeAssistant, state: _State, user: Any) -> None:
    for service, mobile in _notify_services(hass, state, user):
        if mobile:
            hass.async_create_task(_call_notify(hass, service, {
                "message": "clear_notification", "data": {"tag": _CALL_TAG}}))


def _fmt_duration(sec: float) -> str:
    sec = int(max(0, sec))
    return f"{sec // 60}:{sec % 60:02d}"


def _end_call(hass: HomeAssistant, state: _State, call: dict, outcome: str,
              users: dict | None = None, by: str | None = None) -> None:
    """Завершить звонок: события обеим сторонам, запись в чат, снять уведомление."""
    if state.calls.pop(call["id"], None) is None:
        return
    a, b = call["caller"], call["callee"]
    duration = time.time() - call["started"] if call.get("started") else 0
    for uid in (a, b):
        _push_event(state, [uid], {"event": "call", "type": "ended", "call_id": call["id"],
                                   "outcome": outcome, "by": by, "duration": round(duration)})
    text = {"ended": f"📞 Звонок завершён, {_fmt_duration(duration)}",
            "declined": "📞 Звонок отклонён",
            "missed": "📞 Пропущенный звонок",
            "failed": "📞 Звонок не состоялся"}.get(outcome, "📞 Звонок завершён")
    chat_id = _direct_id(a, b)
    item = _add_message(state, chat_id, None, "", text, system=True)
    _push_event(state, [a, b], {"event": "message", "chat_id": chat_id, "message": item})
    if users is not None and b in users:
        _call_push_clear(hass, state, users[b])


async def _calls_tick(hass: HomeAssistant) -> None:
    state: _State | None = hass.data.get(DOMAIN)
    if state is None or not state.calls:
        return
    now = time.time()
    users = await _active_users(hass)
    online = {s["user_id"] for s in state.subs.values()}
    for call in list(state.calls.values()):
        if call["state"] == "ringing" and now - call["created"] > _CALL_RING:
            _end_call(hass, state, call, "missed", users)
            continue
        for uid in (call["caller"], call["callee"]):
            if uid in online or (call["state"] == "ringing" and uid == call["callee"]):
                call["lost"].pop(uid, None)
            else:
                t0 = call["lost"].setdefault(uid, now)
                if now - t0 > _CALL_LOST:
                    _end_call(hass, state, call, "missed" if call["state"] == "ringing" else "ended", users, by=uid)
                    break


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/call_config"})
@websocket_api.async_response
async def ws_call_config(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    mine = _call_of(state, me.id)
    pending = [{"call_id": c["id"], "from": c["caller"]} for c in state.calls.values()
               if c["callee"] == me.id and c["state"] == "ringing"]
    connection.send_result(msg["id"], {
        "enabled": _calls_cfg(state, secret=False)["enabled"],
        "ice": _ice_servers(state, me.id),
        "turn": bool(_calls_cfg(state)["turn_url"] and _calls_cfg(state)["turn_secret"]),
        "pending": pending,
        "active": mine["id"] if mine and mine["state"] == "active" else None,
    })


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/call_start", vol.Required("callee_id"): str})
@websocket_api.async_response
async def ws_call_start(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    if not _calls_cfg(state, secret=False)["enabled"]:
        connection.send_error(msg["id"], "disabled", "Звонки отключены администратором")
        return
    users = await _active_users(hass)
    callee = users.get(msg["callee_id"])
    if callee is None or callee.id == me.id:
        connection.send_error(msg["id"], "invalid_user", "Пользователь недоступен")
        return
    if _call_of(state, me.id) is not None:
        connection.send_error(msg["id"], "busy_self", "У вас уже идёт звонок")
        return
    if _call_of(state, callee.id) is not None:
        connection.send_error(msg["id"], "busy", f"{_uname(callee)} сейчас разговаривает")
        return
    call = {"id": uuid.uuid4().hex, "caller": me.id, "callee": callee.id, "state": "ringing",
            "created": time.time(), "started": None, "lost": {}}
    state.calls[call["id"]] = call
    _touch(state, me.id)
    _push_event(state, [callee.id], {"event": "call", "type": "incoming", "call_id": call["id"],
                                     "from": me.id, "from_name": _uname(me)})
    _call_push(hass, state, callee, _uname(me))
    connection.send_result(msg["id"], {"call_id": call["id"], "ice": _ice_servers(state, me.id)})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/call_signal",
        vol.Required("call_id"): str,
        vol.Required("kind"): vol.In(["accept", "decline", "hangup", "offer", "answer", "ice"]),
        vol.Optional("data"): vol.Any(dict, str, None),
    }
)
@websocket_api.async_response
async def ws_call_signal(hass: HomeAssistant, connection: ActiveConnection, msg: dict) -> None:
    state = _ctx(hass, connection, msg)
    if state is None:
        return
    me = connection.user
    call = state.calls.get(msg["call_id"])
    if call is None or me.id not in (call["caller"], call["callee"]):
        connection.send_error(msg["id"], "no_call", "Звонок уже завершён")
        return
    kind = msg["kind"]
    other = call["callee"] if me.id == call["caller"] else call["caller"]
    users = await _active_users(hass)
    if kind in ("accept", "decline") and me.id != call["callee"]:
        connection.send_error(msg["id"], "forbidden", "Недопустимое действие")
        return
    if kind in ("offer", "answer", "ice", "accept") and (
            kind != "accept" and call["state"] != "active"
            or kind == "accept" and call["state"] != "ringing"):
        connection.send_error(msg["id"], "bad_state", "Звонок в другом состоянии")
        return
    if kind in ("offer", "answer", "ice") and len(json.dumps(msg.get("data"))) > _CALL_DATA_MAX:
        connection.send_error(msg["id"], "too_large", "Слишком большие данные")
        return
    if kind == "decline":
        _end_call(hass, state, call, "declined", users, by=me.id)
    elif kind == "hangup":
        outcome = "missed" if call["state"] == "ringing" else "ended"
        _end_call(hass, state, call, outcome, users, by=me.id)
    else:
        if kind == "accept":
            call["state"] = "active"
            call["started"] = time.time()
            _call_push_clear(hass, state, me)
        _push_event(state, [other], {"event": "call", "type": kind, "call_id": call["id"],
                                     "data": msg.get("data")})
    _touch(state, me.id)
    connection.send_result(msg["id"], {})


# ----------------------------------------------- события с камер (сервис) ---

SERVICE_SEND = "send"
_SEND_SCHEMA = vol.Schema({
    vol.Optional("message", default=""): vol.All(str, vol.Length(max=_MAX_TEXT_LENGTH)),
    vol.Optional("camera"): str,
    vol.Optional("sender"): vol.All(str, vol.Length(max=80)),
    vol.Optional("to", default="all"): vol.Any(str, [str]),
    vol.Optional("server"): str,
})


async def _snapshot(hass: HomeAssistant, entity_id: str) -> tuple[bytes, str] | None:
    try:
        from homeassistant.components.camera import async_get_image
        img = await async_get_image(hass, entity_id, timeout=10)
    except Exception as err:  # noqa: BLE001
        _LOGGER.warning("Не удалось получить снимок с камеры %s: %s", entity_id, err)
        return None
    mime = str(getattr(img, "content_type", "") or "").split(";")[0].strip().lower()
    data = bytes(getattr(img, "content", b"") or b"")
    if _MIME_KIND.get(mime) != "image" or not data or len(data) > _MAX_IMAGE \
            or not _sniff(data[:16], mime):
        _LOGGER.warning("Снимок с камеры %s в неподдерживаемом формате или слишком большой",
                        entity_id)
        return None
    return data, mime


def _write_bytes(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


async def _store_bytes(hass: HomeAssistant, state: _State, data: bytes, mime: str,
                       chat_id: str) -> dict | None:
    base = _files_base(state)
    try:
        free = await hass.async_add_executor_job(_prepare_dir, str(base / "pending"))
        if free - len(data) < _MIN_FREE:
            return None
        fid = uuid.uuid4().hex
        rel = f"files/{fid[:2]}/{fid}"
        await hass.async_add_executor_job(_write_bytes, str(base / rel), data)
    except OSError:
        _LOGGER.warning("Не удалось сохранить снимок", exc_info=True)
        return None
    state.data["files"][fid] = {"chat_id": chat_id, "path": rel, "mime": mime,
                                "size": len(data), "kind": "image", "ts": time.time()}
    return {"id": fid, "kind": "image", "mime": mime, "size": len(data)}


def _event_chat(state: _State, uid: str) -> dict:
    """Личный чат «Камеры и события» (группа из одного участника)."""
    for c in state.data["chats"].values():
        if c.get("events") and c["members"] == [uid]:
            return c
    chat_id = f"g:{uuid.uuid4().hex}"
    chat = {"id": chat_id, "type": "group", "name": "Камеры и события", "members": [uid],
            "owner": None, "created": _now(), "events": True}
    state.data["chats"][chat_id] = chat
    state.save()
    _push_event(state, [uid], {"event": "chat", "chat_id": chat_id})
    return chat


async def _svc_send(hass: HomeAssistant, call: Any) -> None:
    """Сервис ha_messenger.send: сообщение/снимок с камеры пользователю или на соседний сервер."""
    state: _State | None = hass.data.get(DOMAIN)
    if state is None:
        return
    d = call.data
    text = d.get("message", "").strip()
    cam = d.get("camera")
    sender = " ".join(str(d.get("sender", "")).split())
    if not sender:
        if cam:
            st = hass.states.get(cam)
            sender = f"Камера: {st.name if st is not None else cam}"
        else:
            sender = "Событие"
    to = d.get("to", "all")
    names = [to] if isinstance(to, str) else list(to)
    img = await _snapshot(hass, cam) if cam else None
    if img is not None and not _attach_cfg(state)["enabled"]:
        img = None
    if not text and img is None:
        _LOGGER.warning("ha_messenger.send: нечего отправлять (нет текста и снимка)")
        return
    server = d.get("server")

    if server:
        peer = state.peers.get(server)
        if peer is None:
            _LOGGER.warning("ha_messenger.send: неизвестный сервер «%s»", server)
            return
        if img is not None and len(text) > _MAX_CAPTION:
            text = text[:_MAX_CAPTION]
        sent = False
        for name in names:
            name = " ".join(name.split())
            if not name or _norm(name) == "all":
                _LOGGER.warning("ha_messenger.send: для другого сервера укажите имена пользователей в to")
                continue
            if not _peer_allows(peer, name):
                _LOGGER.warning("ha_messenger.send: пользователь «%s» не разрешён для сервера «%s»",
                                name, server)
                continue
            cid = _ensure_remote_chat(state, server, "sys", name, sender)
            att = await _store_bytes(hass, state, img[0], img[1], cid) if img else None
            item = _add_message(state, cid, None, sender, text, attachment=att)
            item["status"] = "queued"
            item["error"] = ""
            item["event"] = True
            state.data["outbox"].append(_outbox_entry(item["id"], cid, server))
            sent = True
        if sent:
            state.save()
            _kick(hass)
        return

    users = await _active_users(hass)
    if any(_norm(n) == "all" for n in names):
        targets = list(users.values())
    else:
        targets = []
        for n in names:
            u = users.get(n) or next((x for x in users.values() if _norm(_uname(x)) == _norm(n)), None)
            if u is None:
                _LOGGER.warning("ha_messenger.send: пользователь «%s» не найден", n)
            elif u not in targets:
                targets.append(u)
    for u in targets:
        chat = _event_chat(state, u.id)
        att = await _store_bytes(hass, state, img[0], img[1], chat["id"]) if img else None
        item = _add_message(state, chat["id"], None, sender, text, attachment=att)
        _push_event(state, [u.id], {"event": "message", "chat_id": chat["id"], "message": item})
        _send_push(hass, state, chat, item, sender, [u])


_COMMANDS = (
    ws_call_config, ws_call_start, ws_call_signal,
    ws_users, ws_chats, ws_messages, ws_send, ws_read,
    ws_create_group, ws_update_group, ws_leave_group, ws_subscribe, ws_presence,
    ws_peers, ws_remote_chat, ws_retry, ws_typing,
    ws_cleanup_info, ws_cleanup, ws_cleanup_settings,
    ws_settings, ws_prefs_set, ws_settings_save, ws_peer_save, ws_peer_delete,
    ws_peer_key, ws_gen_key, ws_peer_test, ws_pair_create, ws_pair_cancel, ws_pair_accept,
    ws_react, ws_attach_path,
)


# ---------------------------------------------------------------- setup ----

async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the messenger from configuration.yaml."""
    yaml_conf = config.get(DOMAIN) or {}
    raw_peers = yaml_conf.get(CONF_PEERS, [])

    store = Store(hass, _STORAGE_VERSION, f"{DOMAIN}_data")
    data = await store.async_load()
    if not isinstance(data, dict):
        # Первый запуск версии 0.2: подтянуть историю из 0.1.x, если она есть.
        old = await Store(hass, 1, f"{DOMAIN}_messages").async_load()
        data = _migrate_v01(old) if isinstance(old, list) else _empty_data()
        await store.async_save(data)
    for key, default in _empty_data().items():
        data.setdefault(key, default)

    state = _State(store, data, {})
    state.hass = hass
    hass.data[DOMAIN] = state

    # Настройки хранятся в интерфейсе (.storage); YAML читается один раз при
    # первом запуске версии 0.7 и дальше не используется.
    if not isinstance(data.get("settings"), dict):
        data["settings"] = {}
    if not data["settings"].get("yaml_imported"):
        _import_yaml(state, yaml_conf, raw_peers)
        await store.async_save(data)
    elif raw_peers or yaml_conf.get(CONF_SERVER_ID):
        _LOGGER.info("Настройки мессенджера берутся из интерфейса; параметры в "
                     "configuration.yaml игнорируются.")
    _apply_settings(state)
    state.default_path = await hass.async_add_executor_job(_default_files_path, hass)

    for command in _COMMANDS:
        websocket_api.async_register_command(hass, command)

    # Панель регистрируется самой интеграцией: ни panel_custom в YAML,
    # ни копирование файла в /config/www больше не нужны.
    js_path = Path(__file__).parent / "frontend" / "ha-messenger-panel.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(js_path), cache_headers=False)]
    )
    try:
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_ELEMENT,
            sidebar_title="Мессенджер",
            sidebar_icon="mdi:message-text",
            module_url=f"{STATIC_URL}?v={VERSION}",
            require_admin=False,
        )
    except ValueError:
        _LOGGER.error(
            "Панель «%s» уже зарегистрирована (вероятно, старый блок panel_custom "
            "в configuration.yaml). Удалите его и перезапустите Home Assistant.",
            PANEL_URL_PATH,
        )

    async def _auto_tick(_now: datetime | None = None) -> None:
        _expire_uploads(state)
        _run_auto_cleanup(state)

    async_track_time_interval(hass, _auto_tick, timedelta(seconds=_AUTO_CLEAN_EVERY))
    async_call_later(hass, _AUTO_CLEAN_FIRST, _auto_tick)

    # Приём запросов от соседей включён всегда: соседей можно добавить в
    # интерфейсе без перезапуска (без подписи отвечает 401).
    hass.http.register_view(PeerView())
    hass.http.register_view(PeerFileView())

    async def _service_send(call: Any) -> None:
        await _svc_send(hass, call)

    hass.services.async_register(DOMAIN, SERVICE_SEND, _service_send, schema=_SEND_SCHEMA)
    hass.http.register_view(UploadView())
    hass.http.register_view(FileView())

    async def _tick(_now: datetime) -> None:
        await _process_outbox(hass)

    async def _calls_cb(_now: datetime) -> None:
        await _calls_tick(hass)

    async_track_time_interval(hass, _calls_cb, timedelta(seconds=5))

    async_track_time_interval(hass, _tick, timedelta(seconds=_OUTBOX_TICK))
    if state.peers:
        _LOGGER.info("Обмен между серверами включён: %s → %s", state.server_id,
                     ", ".join(state.peers))

    _LOGGER.info("HA Messenger %s загружен", VERSION)
    return True
