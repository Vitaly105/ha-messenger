const FALLBACK_POLL_MS = 30000;
const HEARTBEAT_MS = 60000;
const TYPING_TTL_MS = 5000;      // сколько показывать «печатает» после последнего сигнала
const TYPING_SEND_MS = 3000;     // как часто сообщать серверу, что мы печатаем
const MAX_IMAGE_SIDE = 1600;     // фото сжимается до этого размера перед отправкой
const MAX_VOICE_SEC = 300;
const MAX_VIDEO_SEC = 90;
const REACTIONS = ["👍", "❤️", "😂", "😮", "😢", "🙏"];
const EMOJI_CATS = [
  ["😀", "Смайлы", ["😀 улыбка","😃 радость","😄 смех","😁 ухмылка","😆 хохот","😅 неловко пот","😂 слёзы смех ржу","🤣 катаюсь","🙂 улыбается","🙃 перевёрнутый","😉 подмигивает","😊 румянец довольный","😇 ангел","🥰 влюблён","😍 обожаю сердечки","🤩 восторг звёзды","😘 поцелуй","😋 вкусно","😛 язык","😜 подмигивает язык","🤪 безумный","🤑 деньги","🤗 обнимашки","🤭 ой","🤫 тихо","🤔 думаю","🤐 молчу","😐 равнодушно","😶 без слов","😏 ухмылка","😒 недоволен","🙄 закатил глаза","😬 гримаса","😌 облегчение","😔 грустно","😴 сон спать","😷 маска болен","🤒 температура","🤢 тошнит","🥵 жарко","🥶 холодно","😵 кружится","🤯 взрыв мозга","🤠 ковбой","😎 круто очки","🤓 ботан","😕 растерян","😟 тревога","😮 удивлён","🥺 пожалуйста умоляю","😳 смущён","😨 страх","😱 ужас крик","😢 плачет","😭 рыдает","😤 злится","😠 злой","😡 ярость","🥳 праздник","😈 чертёнок","💀 череп","💩 какашка","🤡 клоун","👻 призрак","🤖 робот","😺 кот"]],
  ["👍", "Жесты", ["👍 класс лайк хорошо","👎 дизлайк плохо","👌 окей","✌️ мир победа","🤞 удача","🤟 рок","🤘 рога","👈 влево","👉 вправо","👆 вверх","👇 вниз","✋ стоп рука","🖐 ладонь","👋 привет пока","🤝 рукопожатие договорились","🙏 спасибо пожалуйста молитва","💪 сила бицепс","👏 аплодисменты","🙌 ура","🤲 ладони","🙋 вопрос рука","🤷 не знаю","🤦 фейспалм","👀 глаза смотрю","🧠 мозг","💋 поцелуй губы"]],
  ["❤️", "Сердца и знаки", ["❤️ сердце любовь","🧡 оранжевое сердце","💛 жёлтое сердце","💚 зелёное сердце","💙 синее сердце","💜 фиолетовое сердце","🖤 чёрное сердце","🤍 белое сердце","💔 разбитое сердце","💕 два сердца","💞 сердца","💓 сердцебиение","💗 растущее сердце","💖 блестящее сердце","💘 стрела амур","💝 подарок сердце","✨ блеск искры","⭐ звезда","🌟 сияющая звезда","💫 головокружение","🔥 огонь","💯 сто","✅ галочка готово","❌ крестик нет","❓ вопрос","❗ восклицание","⚠️ внимание","🎉 праздник ура","🎊 конфетти","🎁 подарок","🏆 кубок победа","🎂 торт день рождения","💤 сон","💬 сообщение","🔔 колокольчик","🔒 замок","💡 идея лампочка"]],
  ["🌞", "Природа и еда", ["🌞 солнце","🌙 луна","☁️ облако","🌧 дождь","⛈ гроза","❄️ снег","🌈 радуга","🌹 роза","🌻 подсолнух","🌷 тюльпан","🍀 клевер удача","🌳 дерево","🐶 собака","🐱 кошка","🐭 мышь","🐻 медведь","🐼 панда","🦊 лиса","🐵 обезьяна","🐔 курица","🐧 пингвин","🐦 птица","🐟 рыба","🐢 черепаха","🍎 яблоко","🍌 банан","🍉 арбуз","🍓 клубника","🍕 пицца","🍔 бургер","🍟 картошка фри","🌭 хот-дог","🍺 пиво","☕ кофе","🍷 вино","🍰 торт","🍪 печенье","🍫 шоколад","🍦 мороженое"]],
  ["🏠", "Предметы", ["⚽ футбол мяч","🏀 баскетбол","🎮 игра","🎵 музыка","🎧 наушники","🎬 кино","📷 фото камера","💻 ноутбук","📱 телефон","☎️ телефон звонок","📞 звонок","🔑 ключ","🚗 машина","✈️ самолёт","🚀 ракета","🏠 дом","🏢 офис","🛒 покупки","💰 деньги","💳 карта","📦 посылка","📌 кнопка","📎 скрепка","✏️ карандаш","📚 книги","⏰ будильник","🕒 время","🧳 чемодан","🚿 душ","🛏 кровать","🔧 ключ гаечный","🔌 вилка электричество","🔋 батарея","🌡 температура термометр","💊 таблетки","🧹 метла уборка"]],
];

class HaMessengerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._narrow = false;
    this._users = new Map();
    this._chats = [];
    this._peers = [];          // [{id,name,online,error,users:[{name,there,here}]}]
    this._serverName = "";
    this._typing = new Map();   // chat_id -> Map(user_id -> {name, exp})
    this._typingTimer = null;
    this._typingSentAt = 0;
    this._typingSentChat = "";
    this._attach = { enabled: true, max_video_mb: 25, max_video_remote_mb: 15, max_file_mb: 25 };
    this._stickUntil = 0;       // пока идёт загрузка медиа, держим прокрутку внизу
    this._pendingAtt = null;     // {file, kind, url}
    this._rec = null;            // идёт запись голоса
    this._attUrls = new Map();   // id -> {url, exp}
    this._remoteEnabled = false;
    this._tab = "local";       // local | remote
    this._selectedId = "";
    this._messages = [];
    this._initState = "idle"; // idle | loading | done
    this._unsub = null;
    this._timer = null;
    this._chatsTimer = null;
    this._error = "";
    this._built = false;
    this._onVis = () => this._visibilityChanged();
  }

  // ------------------------------------------------------------ lifecycle
  connectedCallback() {
    if (!this._built) this._build();
    document.addEventListener("visibilitychange", this._onVis);
    this._timer = window.setInterval(() => {
      if (!document.hidden && this._initState === "done") {
        this._loadChats();
        this._loadMessages(true);
        this._loadPeers();
      }
    }, FALLBACK_POLL_MS);
    this._beat = window.setInterval(() => {
      if (!document.hidden && this._initState === "done") this._sendPresence();
    }, HEARTBEAT_MS);
    this._maybeInit();
  }

  disconnectedCallback() {
    this._recStop(false);
    if (this._call) this._callEnd(this._call.state === "incoming" ? "decline" : "hangup", "");
    if (this._typingTimer) { window.clearInterval(this._typingTimer); this._typingTimer = null; }
    if (this._beat) { window.clearInterval(this._beat); this._beat = null; }
    document.removeEventListener("visibilitychange", this._onVis);
    if (this._timer !== null) { window.clearInterval(this._timer); this._timer = null; }
    if (this._chatsTimer !== null) { window.clearTimeout(this._chatsTimer); this._chatsTimer = null; }
    if (this._unsub) { try { this._unsub(); } catch (_) {} this._unsub = null; }
    this._initState = "idle";
  }

  set hass(hass) {
    this._hass = hass;
    // hass обновляется при любом изменении состояний в HA — не перерисовываем.
    this._maybeInit();
  }

  set narrow(value) {
    this._narrow = !!value;
    if (this._built) this._updateMenuButton();
  }

  set route(_) {}
  set panel(_) {}

  get _me() { return this._hass && this._hass.user ? this._hass.user.id : ""; }
  get _chat() { return this._chats.find(c => c.id === this._selectedId) || null; }
  $(sel) { return this.shadowRoot.querySelector(sel); }

  // ------------------------------------------------------------------ api
  async _api(payload) {
    if (!this._hass || !this._hass.connection) throw new Error("Нет подключения к Home Assistant");
    return this._hass.connection.sendMessagePromise(payload);
  }

  _errText(e) { return (e && (e.message || e.code)) ? String(e.message || e.code) : String(e); }

  _maybeInit() {
    if (this._initState === "idle" && this._built && this._hass && this._hass.connection && this.isConnected) {
      this._init();
    }
  }

  async _init() {
    this._initState = "loading";
    try {
      const res = await this._api({ type: "ha_messenger/users" });
      this._users = new Map((res.users || []).map(u => [u.id, u.name]));
      await this._loadChats();
      if (!this._unsub) {
        this._unsub = await this._hass.connection.subscribeMessage(
          ev => this._onEvent(ev), { type: "ha_messenger/subscribe" });
      }
      this._initState = "done";
      this._error = "";
      this._showMain();
      this.$("#cleanup").hidden = !this._isAdmin();
      this._loadSettingsMeta();
      this._loadCalls();
      this._sendPresence();
      this._loadPeers();
    } catch (e) {
      this._error = this._errText(e);
      this._initState = "loading"; // пауза перед повтором
      this._updateError();
      window.setTimeout(() => { if (this._initState === "loading") { this._initState = "idle"; this._maybeInit(); } }, 5000);
    }
  }

  async _loadChats() {
    try {
      const res = await this._api({ type: "ha_messenger/chats" });
      this._chats = res.chats || [];
      this._remoteEnabled = !!res.remote_enabled;
      if (res.server_name) this._serverName = res.server_name;
      this._updateTabs();
      if (this._selectedId && !this._chat) {
        this._selectedId = "";
        this._messages = [];
        this._renderChatHeader();
        this._renderMessages(true);
      }
      this._renderChatList();
      this._renderChatHeader();
    } catch (e) {
      if (this._initState !== "done") throw e;
      this._error = this._errText(e);
      this._updateError();
    }
  }

  async _loadPeers() {
    if (!this._remoteEnabled || this._peersLoading) return;
    this._peersLoading = true;
    try {
      const res = await this._api({ type: "ha_messenger/peers" });
      this._peers = res.peers || [];
      this._serverName = res.server_name || "";
      this._renderChatHeader();
    } catch (e) {
      this._error = this._errText(e);
      this._updateError();
    } finally {
      this._peersLoading = false;
      this._renderChatList();
    }
  }

  async _openRemote(peerId, name) {
    try {
      const res = await this._api({ type: "ha_messenger/remote_chat", peer: peerId, name });
      await this._loadChats();
      this._selectChat(res.chat_id);
    } catch (e) {
      this._error = this._errText(e);
      this._updateError();
    }
  }

  async _retry(msgId) {
    try {
      await this._api({ type: "ha_messenger/retry", chat_id: this._selectedId, msg_id: msgId });
    } catch (e) {
      this._error = this._errText(e);
      this._updateError();
    }
  }

  _setTab(tab) {
    this._tab = tab;
    this._updateTabs();
    this._renderChatList();
    if (tab === "remote") this._loadPeers();
  }

  _loadChatsSoon() {
    if (this._chatsTimer !== null) return;
    this._chatsTimer = window.setTimeout(() => { this._chatsTimer = null; this._loadChats(); }, 200);
  }

  async _loadMessages(keepScroll = false) {
    const id = this._selectedId;
    if (!id) return;
    try {
      const res = await this._api({ type: "ha_messenger/messages", chat_id: id });
      if (id !== this._selectedId) return;
      const ids = (res.messages || []).map(m => m.id).join(",");
      const cur = this._messages.map(m => m.id).join(",");
      this._messages = res.messages || [];
      if (ids !== cur) this._renderMessages(!keepScroll);
      this._error = "";
      this._updateError();
      this._markRead();
    } catch (e) {
      this._error = this._errText(e);
      this._updateError();
    }
  }

  async _markRead() {
    const chat = this._chat;
    if (!chat || document.hidden) return;
    if (chat.unread) { chat.unread = 0; this._renderChatList(); }
    try { await this._api({ type: "ha_messenger/read", chat_id: chat.id }); } catch (_) {}
  }

  _sendPresence() {
    if (this._initState !== "done") return;
    this._api({ type: "ha_messenger/presence", visible: !document.hidden, chat_id: this._selectedId || null })
      .catch(() => {});
  }

  _visibilityChanged() {
    this._sendPresence();
    if (!document.hidden && this._initState === "done") {
      this._loadChats();
      this._loadMessages(true);
      this._loadPeers();
      this._loadCalls();
    }
  }

  // --------------------------------------------------------------- events
  _onEvent(ev) {
    if (!ev) return;
    if (ev.event === "message") {
      const m = ev.message;
      const mine = m.sender_id === this._me;
      this._typingClear(ev.chat_id, m.sender_id);
      if (ev.chat_id === this._selectedId) {
        if (!this._messages.some(x => x.id === m.id)) {
          this._messages.push(m);
          this._appendMessage(m);
        }
        if (!mine) this._markRead();
      }
      if (!mine && !m.system && (document.hidden || ev.chat_id !== this._selectedId)) {
        this._browserNotify(ev.chat_id, m);
      }
      this._loadChatsSoon();
    } else if (ev.event === "call") {
      this._onCallEvent(ev);
    } else if (ev.event === "typing") {
      if (ev.user_id !== this._me) this._typingSet(ev.chat_id, ev.user_id, ev.name);
    } else if (ev.event === "status") {
      const m = this._messages.find(x => x.id === ev.msg_id);
      if (m && ev.chat_id === this._selectedId) {
        m.status = ev.status;
        m.error = ev.error || "";
        this._refreshMsgEl(m);
      }
    } else if (ev.event === "receipt") {
      if (ev.chat_id === this._selectedId && ev.by !== this._me) {
        for (const m of this._messages) {
          if (m.sender_id !== this._me || m.system || m.status || m.seq > ev.upto) continue;
          m.dlv = m.dlv || [];
          m.rd = m.rd || [];
          let changed = false;
          if (!m.dlv.includes(ev.by)) { m.dlv.push(ev.by); changed = true; }
          if (ev.state === "read" && !m.rd.includes(ev.by)) { m.rd.push(ev.by); changed = true; }
          if (changed) this._refreshMsgEl(m);
        }
      }
    } else if (ev.event === "chat") {
      this._loadChatsSoon();
    } else if (ev.event === "reaction") {
      const m = this._messages.find(x => x.id === ev.msg_id);
      if (m && ev.chat_id === this._selectedId) {
        if (ev.reactions && Object.keys(ev.reactions).length) m.reactions = ev.reactions; else delete m.reactions;
        this._refreshMsgEl(m);
      }
    } else if (ev.event === "cleared") {
      this._typing.delete(ev.chat_id);
      this._loadChatsSoon();
      if (ev.chat_id === this._selectedId) this._loadMessages(true);
    }
  }

  _browserNotify(chatId, m) {
    if (!document.hidden || !("Notification" in window) || Notification.permission !== "granted") return;
    try {
      const chat = this._chats.find(c => c.id === chatId);
      const title = chat && chat.type === "group" ? `${chat.name}: ${m.sender_name}` : m.sender_name;
      new Notification(title, { body: m.text.slice(0, 200), tag: chatId });
    } catch (_) {}
  }

  async _askNotificationPermission() {
    if (!("Notification" in window)) return;
    try { await Notification.requestPermission(); } catch (_) {}
    this._updateNotifButton();
  }

  // -------------------------------------------------------------- actions
  _selectChat(id) {
    if (id === this._selectedId) { this.$(".layout").classList.add("chat-open"); return; }
    this._pendClear();
    this._recStop(false);
    this._selectedId = id;
    this._messages = [];
    this.$(".layout").classList.add("chat-open");
    this._renderChatList();
    this._renderChatHeader();
    this._renderMessages(true);
    this._sendPresence();
    this._typingRender();
    this._loadMessages();
    const input = this.$("#message");
    if (input && !this._narrow) input.focus();
  }

  _back() {
    this.$(".layout").classList.remove("chat-open");
    this._selectedId = "";
    this._messages = [];
    this._renderChatList();
    this._renderChatHeader();
    this._renderMessages(true);
    this._sendPresence();
    this._typingRender();
  }

  async _sendMessage() {
    const input = this.$("#message");
    const button = this.$("#send");
    if (!input || !this._selectedId || button.disabled) return;
    const text = input.value.trim();
    const att = this._pendingAtt;
    if (!text && !att) return;
    const chatId = this._selectedId;
    button.disabled = true;
    try {
      let res;
      if (att) {
        if (this._chat && this._chat.type === "remote" && text.length > 1000) throw new Error("Подпись к файлу для другого сервера — не длиннее 1000 символов");
        const prepared = await this._prepareFile(att.file);
        res = await this._uploadAndSend(chatId, prepared, text);
        this._pendClear();
      } else {
        res = await this._api({ type: "ha_messenger/send", chat_id: chatId, text });
      }
      input.value = "";
      this._typingSentAt = 0;
      this._error = "";
      this._updateError();
      this._addSent(chatId, res.message);
    } catch (e) {
      this._error = this._errText(e);
      this._updateError();
    } finally {
      button.disabled = false;
      input.focus();
    }
  }

  _addSent(chatId, message) {
    if (chatId === this._selectedId && !this._messages.some(x => x.id === message.id)) {
      this._messages.push(message);
      this._appendMessage(message, true);
    }
    this._loadChatsSoon();
  }

  // ------------------------------------------------------- вложения и голос
  async _fetchAuth(path, init) {
    const h = this._hass;
    if (h && typeof h.fetchWithAuth === "function") return h.fetchWithAuth(path, init);
    const token = h && h.auth && (h.auth.accessToken || (h.auth.data && h.auth.data.access_token));
    return fetch(path, { ...init, headers: { ...(init.headers || {}), Authorization: `Bearer ${token}` } });
  }

  _uploadError(data, status) {
    const code = data && data.error;
    if (code === "too_large") return `Файл слишком большой (лимит ${this._fmtBytes(data.limit || 0)})`;
    if (code === "unsupported") return "Этот тип файла не поддерживается";
    if (code === "disabled") return "Вложения отключены администратором";
    if (code === "no_space") return "На сервере не хватает места для файла";
    if (code === "storage") return "Папка для файлов на сервере недоступна. Сообщите администратору.";
    if (code === "too_many") return "Слишком много неотправленных файлов, подождите";
    if (status === 413) return "Сервер или прокси не принял файл такого размера";
    return `Не удалось загрузить файл (${status || "нет связи"})`;
  }

  async _uploadAndSend(chatId, prepared, text) {
    const headers = { "Content-Type": prepared.mime };
    if (prepared.kind === "file") headers["X-HAM-Kind"] = "file";
    if (prepared.duration != null) headers["X-HAM-Duration"] = String(prepared.duration);
    if (prepared.name) headers["X-HAM-Name"] = encodeURIComponent(prepared.name);
    let resp;
    try { resp = await this._fetchAuth("/api/ha_messenger/upload", { method: "POST", body: prepared.blob, headers }); }
    catch (_) { throw new Error("Нет связи с сервером при загрузке файла"); }
    let data = null;
    try { data = await resp.json(); } catch (_) {}
    if (!resp.ok || !data || !data.ok) throw new Error(this._uploadError(data, resp.status));
    return this._api({ type: "ha_messenger/send", chat_id: chatId, text, attachment_id: data.upload_id });
  }

  _asFile(file) {
    const remote = this._chat && this._chat.type === "remote";
    const mb = (remote ? this._attach.max_video_remote_mb : this._attach.max_file_mb) || (remote ? 15 : 25);
    const limit = mb * 1024 * 1024;
    if (file.size > limit) throw new Error(`Файл слишком большой${remote ? " для отправки на другой сервер" : ""} (лимит ${this._fmtBytes(limit)})`);
    return { blob: file, mime: "application/octet-stream", name: file.name || "file", kind: "file" };
  }

  async _prepareFile(file) {
    const kind = file.type.startsWith("video/") ? "video" : file.type.startsWith("image/") ? "image" : "file";
    if (kind === "file") return this._asFile(file);
    if (kind === "video" && !["video/mp4", "video/webm", "video/quicktime"].includes(file.type)) return this._asFile(file);
    if (kind === "video") {
      const limit = (this._attach.max_video_mb || 25) * 1024 * 1024;
      if (file.size > limit) throw new Error(`Видео слишком большое (лимит ${this._fmtBytes(limit)})`);
      const rl = (this._attach.max_video_remote_mb || 15) * 1024 * 1024;
      if (this._chat && this._chat.type === "remote" && file.size > rl) throw new Error(`Видео слишком большое для отправки на другой сервер (лимит ${this._fmtBytes(rl)})`);
      return { blob: file, mime: file.type, name: file.name };
    }
    if (file.type === "image/gif" && file.size <= 8 * 1024 * 1024) return { blob: file, mime: "image/gif", name: file.name };
    try {
      const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
      const k = Math.min(1, MAX_IMAGE_SIDE / Math.max(bmp.width, bmp.height));
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(bmp.width * k)); c.height = Math.max(1, Math.round(bmp.height * k));
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(bmp, 0, 0, c.width, c.height);
      const blob = await new Promise(res => c.toBlob(res, "image/jpeg", 0.82));
      if (blob) return { blob, mime: "image/jpeg", name: (file.name || "photo").replace(/\.\w+$/, "") + ".jpg" };
    } catch (_) {}
    if (["image/jpeg", "image/png", "image/webp"].includes(file.type) && file.size <= 8 * 1024 * 1024) {
      return { blob: file, mime: file.type, name: file.name };
    }
    return this._asFile(file);   // например HEIC/SVG: отправляем как обычный файл
  }

  _pendSet(file) {
    this._pendClear();
    const kind = file.type.startsWith("video/") ? "video" : file.type.startsWith("image/") ? "image" : "file";
    let url = "";
    try { if (kind === "image") url = URL.createObjectURL(file); } catch (_) {}
    this._pendingAtt = { file, kind, url };
    const icon = { video: "🎬", file: "📎", image: "🖼" }[kind];
    const dflt = { video: "Видео", file: "Файл", image: "Фото" }[kind];
    this.$("#pend-name").innerHTML = `${url ? `<img src="${url}" alt="">` : icon} ${this._escape(file.name || dflt)} · ${this._escape(this._fmtBytes(file.size))}`;
    this.$("#pending").hidden = false;
    this.$("#message").focus();
  }

  _pendClear() {
    if (this._pendingAtt && this._pendingAtt.url) { try { URL.revokeObjectURL(this._pendingAtt.url); } catch (_) {} }
    this._pendingAtt = null;
    const p = this.$("#pending"); if (p) p.hidden = true;
  }

  _updateCompose() {
    const chat = this._chat;
    const ok = this._attach.enabled && !!chat;
    this.$("#attach-btn").hidden = !ok;
    this.$("#mic-btn").hidden = !ok;
    this.$("#cam-btn").hidden = !ok;
    this.$("#photo-btn").hidden = !ok;
    if (!ok) { this._pendClear(); this._recStop(false); }
  }

  _videoLimit() {
    const remote = this._chat && this._chat.type === "remote";
    return ((remote ? this._attach.max_video_remote_mb : this._attach.max_video_mb) || (remote ? 15 : 25)) * 1024 * 1024;
  }

  async _recStart(video) {
    if (this._rec) return;
    const md = navigator.mediaDevices;
    if (!md || !md.getUserMedia || typeof MediaRecorder === "undefined") {
      this._error = video
        ? "Запись видео недоступна: нужен адрес https:// и поддержка камеры. В приложении Home Assistant проверьте разрешения «Камера» и «Микрофон» в настройках телефона."
        : "Запись голоса недоступна: нужен адрес https:// и поддержка микрофона. В приложении Home Assistant проверьте разрешение «Микрофон» в настройках телефона.";
      this._updateError(); return;
    }
    let stream;
    try {
      stream = await md.getUserMedia(video
        ? { audio: true, video: { facingMode: { ideal: this._facing || "user" }, width: { ideal: 480 }, height: { ideal: 480 } } }
        : { audio: true });
    } catch (e) {
      const what = video ? "камере или микрофону" : "микрофону";
      this._error = e && e.name === "NotAllowedError"
        ? `Доступ к ${what} запрещён. Разрешите его в настройках браузера или приложения Home Assistant.`
        : `Не удалось включить ${video ? "камеру" : "микрофон"}: ${this._errText(e)}`;
      this._updateError(); return;
    }
    const st = { rec: null, stream, chunks: [], bytes: 0, video: !!video, facing: this._facing || "user",
                 phase: video ? "preview" : "rec", t0: 0, cancelled: false, mime: "", timer: null };
    this._rec = st;
    this.$("#compose-row").hidden = true;
    this.$("#rec").hidden = false;
    const flip = this.$("#rec-flip"); if (flip) flip.hidden = !video;
    const pv = this.$("#rec-preview");
    if (pv) {
      pv.hidden = !video;
      pv.style.transform = st.facing === "environment" ? "none" : "scaleX(-1)";
      if (video) { try { pv.srcObject = stream; const p = pv.play(); if (p && p.catch) p.catch(() => {}); } catch (_) {} }
    }
    if (video) { this._recUi(st); return; }   // видео: сначала предпросмотр, запись — по кнопке
    this._recBegin();
  }

  _recUi(st) {
    const rec = st.phase === "rec";
    const set = (sel, hidden) => { const e = this.$(sel); if (e) e.hidden = hidden; };
    set("#rec-dot", !rec); set("#rec-time", !rec); set("#rec-send", !rec); set("#rec-go", rec || !st.video);
    set("#rec-hint", rec || !st.video);
    const go = this.$("#rec-go"); if (go) go.textContent = st.photo ? "📷 Снять" : "⏺ Начать запись";
    const hint = this.$("#rec-hint"); if (hint) hint.textContent = st.photo ? "Выберите камеру 🔄 и нажмите «Снять»" : "Выберите камеру 🔄 и нажмите «Начать запись»";
    const t = this.$("#rec-time"); if (t && rec) t.textContent = "0:00";
  }

  _recBegin() {
    const st = this._rec;
    if (!st || st.rec) return;
    const video = st.video;
    const mimes = video
      ? ["video/mp4", "video/webm;codecs=vp8,opus", "video/webm"]
      : ["audio/mp4", "audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus"];
    const mime = mimes.find(m => { try { return MediaRecorder.isTypeSupported(m); } catch (_) { return false; } }) || "";
    const opts = mime ? { mimeType: mime } : {};
    if (video) { opts.videoBitsPerSecond = 700000; opts.audioBitsPerSecond = 64000; }
    const rec = new MediaRecorder(st.stream, opts);
    st.rec = rec;
    st.phase = "rec";
    st.mime = (rec.mimeType || mime || (video ? "video/webm" : "audio/webm")).split(";")[0];
    rec.ondataavailable = e => { if (e.data && e.data.size) { st.chunks.push(e.data); st.bytes += e.data.size; } };
    st.t0 = Date.now();
    rec.start(video ? 1000 : undefined);
    this._recUi(st);
    const limit = this._videoLimit() * 0.93;
    st.timer = window.setInterval(() => {
      const sec = (Date.now() - st.t0) / 1000;
      const t = this.$("#rec-time"); if (t) t.textContent = this._fmtDur(sec);
      if (sec >= (video ? MAX_VIDEO_SEC : MAX_VOICE_SEC) || (video && st.bytes >= limit)) this._recStop(true);
    }, 250);
  }

  async _photoStart() {
    if (this._rec) return;
    const md = navigator.mediaDevices;
    if (!md || !md.getUserMedia) {
      this._error = "Съёмка недоступна: нужен адрес https:// и доступ к камере. В приложении Home Assistant проверьте разрешение «Камера» в настройках телефона. Можно также выбрать готовое фото кнопкой 📎.";
      this._updateError(); return;
    }
    let stream;
    try {
      stream = await md.getUserMedia({ audio: false, video: { facingMode: { ideal: this._facing || "user" }, width: { ideal: 1600 }, height: { ideal: 1600 } } });
    } catch (e) {
      this._error = e && e.name === "NotAllowedError"
        ? "Доступ к камере запрещён. Разрешите его в настройках браузера или приложения Home Assistant."
        : `Не удалось включить камеру: ${this._errText(e)}`;
      this._updateError(); return;
    }
    const st = { rec: null, stream, chunks: [], bytes: 0, video: true, photo: true, facing: this._facing || "user",
                 phase: "photo", t0: 0, cancelled: false, mime: "", timer: null };
    this._rec = st;
    this.$("#compose-row").hidden = true;
    this.$("#rec").hidden = false;
    const flip = this.$("#rec-flip"); if (flip) flip.hidden = false;
    const pv = this.$("#rec-preview");
    if (pv) {
      pv.hidden = false;
      pv.style.transform = st.facing === "environment" ? "none" : "scaleX(-1)";
      try { pv.srcObject = stream; const p = pv.play(); if (p && p.catch) p.catch(() => {}); } catch (_) {}
    }
    this._recUi(st);
  }

  async _photoSnap() {
    const st = this._rec, pv = this.$("#rec-preview");
    if (!st || !st.photo || !pv) return;
    const w = pv.videoWidth, h = pv.videoHeight;
    if (!w || !h) { this._error = "Камера ещё не готова, попробуйте через секунду"; this._updateError(); return; }
    let blob = null;
    try {
      const k = Math.min(1, MAX_IMAGE_SIDE / Math.max(w, h));
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k));
      c.getContext("2d").drawImage(pv, 0, 0, c.width, c.height);
      blob = await new Promise(res => c.toBlob(res, "image/jpeg", 0.85));
    } catch (_) {}
    this._recStop(false);   // закрыть камеру
    if (!blob) { this._error = "Не удалось сделать снимок"; this._updateError(); return; }
    this._error = ""; this._updateError();
    this._pendSet(new File([blob], `photo_${Date.now()}.jpg`, { type: "image/jpeg" }));
  }

  async _recFlip() {
    const st = this._rec;
    if (!st || !st.video) return;
    this._facing = st.facing === "environment" ? "user" : "environment";
    this._rec = null;
    window.clearInterval(st.timer);
    if (st.rec) {
      st.rec.onstop = () => {};
      try { if (st.rec.state !== "inactive") st.rec.stop(); } catch (_) {}
    }
    st.stream.getTracks().forEach(t => t.stop());
    await (st.photo ? this._photoStart() : this._recStart(true));   // снова предпросмотр с другой камерой
  }

  _recStop(send) {
    const st = this._rec;
    if (!st) return;
    this._rec = null;
    window.clearInterval(st.timer);
    const row = this.$("#compose-row"), bar = this.$("#rec");
    if (!st.rec) {   // предпросмотр без записи: просто закрыть камеру
      st.stream.getTracks().forEach(t => t.stop());
      if (row) row.hidden = false;
      if (bar) bar.hidden = true;
      const pv0 = this.$("#rec-preview");
      if (pv0) { try { pv0.srcObject = null; } catch (_) {} pv0.hidden = true; }
      return;
    }
    if (row) row.hidden = false;
    if (bar) bar.hidden = true;
    const pv = this.$("#rec-preview");
    if (pv) { try { pv.srcObject = null; } catch (_) {} pv.hidden = true; }
    const chatId = this._selectedId;
    st.rec.onstop = async () => {
      st.stream.getTracks().forEach(t => t.stop());
      if (!send) return;
      const duration = Math.round((Date.now() - st.t0) / 100) / 10;
      if (duration < 0.7 || !st.chunks.length) { this._error = "Слишком короткое сообщение"; this._updateError(); return; }
      const blob = new Blob(st.chunks, { type: st.mime });
      try {
        if (st.video && blob.size > this._videoLimit()) throw new Error(`Видео слишком большое (лимит ${this._fmtBytes(this._videoLimit())})`);
        const res = await this._uploadAndSend(chatId, { blob, mime: st.mime, duration, name: st.video ? "video" : "voice" }, "");
        this._error = ""; this._updateError();
        this._addSent(chatId, res.message);
      } catch (e) { this._error = this._errText(e); this._updateError(); }
    };
    try { if (st.rec.state !== "inactive") st.rec.stop(); else st.rec.onstop(); } catch (_) { st.stream.getTracks().forEach(t => t.stop()); }
  }

  // --------------------------------------------------------------- звонки
  _callAvail() {
    return !!(this._calls && this._calls.enabled && window.RTCPeerConnection && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  }

  _updateCallBtn() {
    const b = this.$("#call-btn"); if (!b) return;
    const c = this._chat;
    b.hidden = !(c && c.type === "direct" && this._calls && this._calls.enabled && window.RTCPeerConnection);
  }

  async _loadCalls() {
    try {
      const r = await this._api({ type: "ha_messenger/call_config" });
      this._calls = { enabled: !!r.enabled, turn: !!r.turn };
      const pending = r.pending || [];
      if (r.enabled && !this._call && pending[0]) this._callIncoming(pending[0].call_id, pending[0].from, this._uname(pending[0].from));
      else if (this._call && this._call.state === "incoming" && !pending.some(x => x.call_id === this._call.id)) this._callCleanup("Звонок завершён");
    } catch (_) {}
    this._updateCallBtn();
  }

  async _callMic() {
    try { return await navigator.mediaDevices.getUserMedia({ audio: true }); }
    catch (e) {
      this._error = e && e.name === "NotAllowedError"
        ? "Доступ к микрофону запрещён. Разрешите его в настройках браузера или приложения Home Assistant."
        : `Не удалось включить микрофон: ${this._errText(e)}`;
      this._updateError(); return null;
    }
  }

  async _callStart(peerId) {
    if (this._call || !peerId) return;
    if (!this._callAvail()) {
      this._error = "Звонки недоступны: нужен адрес https:// и поддержка микрофона (WebRTC)."; this._updateError(); return;
    }
    const stream = await this._callMic(); if (!stream) return;
    let res;
    try { res = await this._api({ type: "ha_messenger/call_start", callee_id: peerId }); }
    catch (e) { stream.getTracks().forEach(t => t.stop()); this._error = this._errText(e); this._updateError(); return; }
    this._error = ""; this._updateError();
    this._call = { id: res.call_id, role: "caller", peerId, peerName: this._uname(peerId), state: "calling", stream,
                   ice: res.ice, pc: null, pendIce: [], muted: false, t0: 0, timer: null };
    this._callShow();
  }

  _callIncoming(id, fromId, name) {
    if (this._call) return;
    this._call = { id, role: "callee", peerId: fromId, peerName: name || this._uname(fromId), state: "incoming", stream: null,
                   ice: null, pc: null, pendIce: [], muted: false, t0: 0, timer: null };
    try { if (navigator.vibrate) navigator.vibrate([300, 200, 300, 200, 300]); } catch (_) {}
    this._callShow();
  }

  async _callAccept() {
    const c = this._call; if (!c || c.state !== "incoming") return;
    const stream = await this._callMic(); if (!stream) return;
    if (this._call !== c) { stream.getTracks().forEach(t => t.stop()); return; }
    c.stream = stream; c.state = "connecting"; this._callShow();
    try {
      const cfg = await this._api({ type: "ha_messenger/call_config" }); c.ice = cfg.ice;
      this._callPc(c);
      await this._api({ type: "ha_messenger/call_signal", call_id: c.id, kind: "accept" });
    } catch (e) { this._callCleanup(this._errText(e)); }
  }

  _callSend(c, kind, data) {
    const p = { type: "ha_messenger/call_signal", call_id: c.id, kind };
    if (data !== undefined) p.data = data;
    return this._api(p).catch(() => {});
  }

  _callPc(c) {
    const pc = new RTCPeerConnection({ iceServers: c.ice || [] });
    c.pc = pc;
    c.stream.getTracks().forEach(t => pc.addTrack(t, c.stream));
    pc.onicecandidate = e => { if (e.candidate) this._callSend(c, "ice", e.candidate.toJSON ? e.candidate.toJSON() : e.candidate); };
    pc.ontrack = e => {
      const a = this.$("#call-audio");
      if (a && e.streams && e.streams[0]) { a.srcObject = e.streams[0]; try { const p = a.play(); if (p && p.catch) p.catch(() => {}); } catch (_) {} }
    };
    pc.onconnectionstatechange = () => {
      if (this._call !== c) return;
      if (pc.connectionState === "connected" && c.state !== "active") {
        c.state = "active"; c.t0 = Date.now();
        c.timer = window.setInterval(() => this._callShow(), 500);
        this._callShow();
      } else if (pc.connectionState === "failed") {
        this._callEnd("hangup", "Не удалось соединиться" + (this._calls && this._calls.turn ? "" : " (возможно, нужен TURN-сервер)"));
      }
    };
  }

  async _callFlush(c) {
    const list = c.pendIce.splice(0);
    for (const cand of list) { try { await c.pc.addIceCandidate(cand); } catch (_) {} }
  }

  async _onCallEvent(ev) {
    if (ev.type === "incoming") { this._callIncoming(ev.call_id, ev.from, ev.from_name); return; }
    const c = this._call;
    if (!c || c.id !== ev.call_id) return;
    try {
      if (ev.type === "accept" && c.role === "caller") {
        c.state = "connecting"; this._callShow();
        this._callPc(c);
        const offer = await c.pc.createOffer();
        await c.pc.setLocalDescription(offer);
        await this._callSend(c, "offer", { type: offer.type, sdp: offer.sdp });
      } else if (ev.type === "offer" && c.pc) {
        await c.pc.setRemoteDescription(ev.data);
        await this._callFlush(c);
        const answer = await c.pc.createAnswer();
        await c.pc.setLocalDescription(answer);
        await this._callSend(c, "answer", { type: answer.type, sdp: answer.sdp });
      } else if (ev.type === "answer" && c.pc) {
        await c.pc.setRemoteDescription(ev.data);
        await this._callFlush(c);
      } else if (ev.type === "ice") {
        if (c.pc && c.pc.remoteDescription) { try { await c.pc.addIceCandidate(ev.data); } catch (_) {} }
        else c.pendIce.push(ev.data);
      } else if (ev.type === "ended") {
        const note = { declined: "Звонок отклонён", missed: c.role === "caller" ? "Нет ответа" : "Пропущенный звонок", failed: "Звонок не состоялся" }[ev.outcome] || "Звонок завершён";
        this._callCleanup(note);
      }
    } catch (e) { this._callEnd("hangup", `Ошибка звонка: ${this._errText(e)}`); }
  }

  _callEnd(kind, note) {
    const c = this._call; if (!c) return;
    this._callSend(c, kind);
    this._callCleanup(note);
  }

  _callMute() {
    const c = this._call; if (!c || !c.stream) return;
    c.muted = !c.muted;
    c.stream.getAudioTracks().forEach(t => { t.enabled = !c.muted; });
    this._callShow();
  }

  _callCleanup(note) {
    const c = this._call; this._call = null;
    if (c) {
      if (c.timer) window.clearInterval(c.timer);
      try { if (c.stream) c.stream.getTracks().forEach(t => t.stop()); } catch (_) {}
      try { if (c.pc) c.pc.close(); } catch (_) {}
      const a = this.$("#call-audio"); if (a) { try { a.srcObject = null; } catch (_) {} }
    }
    const el = this.$("#call"); if (!el) return;
    if (c && note) {
      el.hidden = false;
      el.querySelector("#call-name").textContent = c.peerName;
      el.querySelector("#call-avatar").textContent = (c.peerName || "?").trim().charAt(0).toUpperCase();
      el.querySelector("#call-status").textContent = note;
      ["#call-mute", "#call-decline", "#call-accept", "#call-hang"].forEach(sel => { el.querySelector(sel).hidden = true; });
      window.setTimeout(() => { if (!this._call) el.hidden = true; }, 1800);
    } else el.hidden = true;
  }

  _callShow() {
    const el = this.$("#call"), c = this._call;
    if (!el) return;
    if (!c) { el.hidden = true; return; }
    el.hidden = false;
    const status = { calling: "Вызов…", incoming: "Входящий звонок", connecting: "Соединение…" }[c.state]
      || this._fmtDur((Date.now() - c.t0) / 1000);
    el.querySelector("#call-name").textContent = c.peerName;
    el.querySelector("#call-avatar").textContent = (c.peerName || "?").trim().charAt(0).toUpperCase();
    el.querySelector("#call-status").textContent = status;
    el.querySelector("#call-accept").hidden = c.state !== "incoming";
    el.querySelector("#call-decline").hidden = c.state !== "incoming";
    el.querySelector("#call-hang").hidden = c.state === "incoming";
    const m = el.querySelector("#call-mute");
    m.hidden = c.state === "incoming";
    m.textContent = c.muted ? "🔇" : "🎤";
    m.classList.toggle("on", !!c.muted);
  }

  // --------------------------------------------------------------- смайлы
  _recentEmoji() {
    try { return JSON.parse(window.localStorage.getItem("ham_recent_emoji") || "[]").slice(0, 24); } catch (_) { return []; }
  }

  _rememberEmoji(e) {
    try {
      const r = [e, ...this._recentEmoji().filter(x => x !== e)].slice(0, 24);
      window.localStorage.setItem("ham_recent_emoji", JSON.stringify(r));
    } catch (_) {}
  }

  _toggleEmojiPanel(force) {
    const p = this.$("#emoji-panel");
    const open = force !== undefined ? force : p.hidden;
    p.hidden = !open;
    if (open) { this._emojiCat = this._emojiCat ?? 0; this._renderEmoji(""); }
  }

  _renderEmoji(query) {
    const p = this.$("#emoji-panel");
    const q = query.trim().toLowerCase();
    let items;
    let label = "";
    if (q) {
      items = EMOJI_CATS.flatMap(c => c[2]).filter(x => x.toLowerCase().includes(q)).map(x => x.split(" ")[0]);
    } else if (this._emojiCat === -1) {
      items = this._recentEmoji(); label = "Недавние";
    } else {
      items = EMOJI_CATS[this._emojiCat][2].map(x => x.split(" ")[0]);
    }
    const recent = this._recentEmoji().length ? `<button class="ecat ${this._emojiCat === -1 ? "active" : ""}" data-ecat="-1" title="Недавние">🕘</button>` : "";
    p.innerHTML = `<input type="text" id="emoji-q" placeholder="Поиск: сердце, кот, ура…" value="${this._escape(query)}">
      <div class="ecats">${recent}${EMOJI_CATS.map((c, i) => `<button class="ecat ${i === this._emojiCat ? "active" : ""}" data-ecat="${i}" title="${c[1]}">${c[0]}</button>`).join("")}</div>
      <div class="egrid">${label ? `<div class="elabel">${label}</div>` : ""}${items.map(e => `<button data-emoji="${e}">${e}</button>`).join("") || '<div class="elabel">Ничего не найдено</div>'}</div>`;
    const qi = p.querySelector("#emoji-q");
    qi.addEventListener("input", () => { this._renderEmoji(qi.value); const n = p.querySelector("#emoji-q"); n.focus(); n.setSelectionRange(n.value.length, n.value.length); });
    p.querySelectorAll("[data-ecat]").forEach(b => b.addEventListener("click", () => { this._emojiCat = parseInt(b.dataset.ecat, 10); this._renderEmoji(""); }));
    p.querySelectorAll("[data-emoji]").forEach(b => b.addEventListener("click", () => this._insertEmoji(b.dataset.emoji)));
  }

  _insertEmoji(e) {
    const ta = this.$("#message");
    const max = ta.maxLength > 0 ? ta.maxLength : 4000;
    if (ta.value.length + e.length > max) return;
    const a = typeof ta.selectionStart === "number" ? ta.selectionStart : ta.value.length;
    const b = typeof ta.selectionEnd === "number" ? ta.selectionEnd : a;
    ta.value = ta.value.slice(0, a) + e + ta.value.slice(b);
    const pos = a + e.length;
    try { ta.setSelectionRange(pos, pos); } catch (_) {}
    ta.dispatchEvent(new Event("input", { bubbles: true }));
    this._rememberEmoji(e);
  }

  async _react(msgId, emoji) {
    try {
      await this._api({ type: "ha_messenger/react", chat_id: this._selectedId, msg_id: msgId, emoji });
    } catch (e) { this._error = this._errText(e); this._updateError(); }
  }

  // ------------------------------------------------------------- helpers
  _escape(v) {
    return String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  }

  // Записи о присутствии для удалённого собеседника: этот сервер ("here") и сосед ("there").
  _entriesRemote(u, peerName) {
    const e = [];
    if (u && u.here) e.push({ name: this._serverName || "этот сервер", p: u.here });
    if (u && u.there) e.push({ name: peerName, p: u.there });
    return e;
  }

  // Записи для локального собеседника: этот сервер + все соседи, где есть человек с таким именем.
  _entriesLocal(chat) {
    const e = [];
    if (chat.presence) e.push({ name: this._serverName || "этот сервер", p: chat.presence });
    for (const peer of this._peers) {
      const u = peer.users.find(x => x.name.toLowerCase() === (chat.name || "").toLowerCase());
      if (u && u.there) e.push({ name: peer.name, p: u.there });
    }
    return e;
  }

  _whereInfo(entries) {
    if (!entries.length) return null;
    const on = entries.filter(e => e.p.online);
    let line;
    if (on.length) {
      line = { cls: "on", text: "в сети · " + on.map(e => e.name).join(", ") };
    } else {
      const seen = entries.filter(e => e.p.last_seen)
        .sort((a, b) => new Date(b.p.last_seen) - new Date(a.p.last_seen));
      line = seen.length
        ? { cls: "off", text: `был(а) в сети ${this._time(seen[0].p.last_seen)} · ${seen[0].name}` }
        : { cls: "off", text: "ещё не заходил(а)" };
    }
    const apps = entries.filter(e => e.p.app).map(e => e.name);
    line.apps = apps.length ? "📱 " + apps.join(", ") : "";
    return line;
  }

  _whereHtml(entries) {
    const w = this._whereInfo(entries);
    if (!w) return "";
    return `<div class="where ${w.cls}"><span class="pdot ${w.cls}"></span>${this._escape(w.text)}${w.apps ? ` <span class="apps" title="Приложение HA Companion подключено к этим серверам — push дойдёт">${this._escape(w.apps)}</span>` : ""}</div>`;
  }

  _peerUser(peerId, name) {
    const p = this._peers.find(x => x.id === peerId);
    if (!p) return null;
    return p.users.find(u => u.name.toLowerCase() === (name || "").toLowerCase()) || null;
  }

  // Галочки: ⏳ в очереди, ⚠ ошибка, ✓ отправлено, ✓✓ доставлено, синие ✓✓ прочитано.
  _tickInfo(m) {
    if (m.status === "queued") {
      return { html: `<span class="st wait" title="${this._escape(m.error || "Ожидает отправки")}">⏳</span>` };
    }
    if (m.status === "failed") {
      return { html: `<span class="st bad" title="Не доставлено">⚠ не доставлено</span> <button class="retry" data-retry="${this._escape(m.id)}">Повторить</button>` };
    }
    const chat = this._chat;
    let level, total = 1, dl = 0, rd = 0;
    if (m.status) {                          // сообщение между серверами
      level = { sent: 1, delivered: 2, read: 3 }[m.status] || 1;
    } else {                                 // обычный чат или группа
      total = m.total ?? Math.max(1, (chat && chat.members ? chat.members.length : 2) - 1);
      dl = (m.dlv || []).length;
      rd = (m.rd || []).length;
      level = rd >= total ? 3 : (dl >= total ? 2 : 1);
    }
    const names = ["", "Отправлено", "Доставлено", "Прочитано"];
    let title = names[level];
    let count = "";
    if (!m.status && total > 1) {
      title = `Отправлено. Доставлено: ${dl} из ${total}. Прочитано: ${rd} из ${total}`;
      // счётчик только пока ступень достигнута не всеми: доставка (✓) или прочтение (✓✓)
      if (level === 1 && dl > 0) count = ` <span class="cnt">${dl}/${total}</span>`;
      else if (level === 2 && rd > 0) count = ` <span class="cnt">${rd}/${total}</span>`;
    }
    const cls = level === 3 ? "read" : "";
    return { html: `<span class="tick ${cls}" title="${this._escape(title)}">${level === 1 ? "✓" : "✓✓"}</span>${count}` };
  }

  _refreshMsgEl(m) {
    const el = [...this.shadowRoot.querySelectorAll("[data-msg]")].find(x => x.dataset.msg === m.id);
    if (el) { el.outerHTML = this._msgHtml(m); this._hydrate(this.$("#history")); }
  }

  // ---- «печатает…»
  _typingSet(chatId, userId, name) {
    let m = this._typing.get(chatId);
    if (!m) { m = new Map(); this._typing.set(chatId, m); }
    m.set(userId, { name: name || "Кто-то", exp: Date.now() + TYPING_TTL_MS });
    if (!this._typingTimer) this._typingTimer = window.setInterval(() => this._typingTick(), 1000);
    this._typingRender();
  }

  _typingClear(chatId, userId) {
    const m = this._typing.get(chatId);
    if (m && m.delete(userId)) {
      if (!m.size) this._typing.delete(chatId);
      this._typingRender();
    }
  }

  _typingTick() {
    const now = Date.now();
    let changed = false;
    for (const [chatId, m] of this._typing) {
      for (const [uid, t] of m) if (t.exp <= now) { m.delete(uid); changed = true; }
      if (!m.size) this._typing.delete(chatId);
    }
    if (!this._typing.size && this._typingTimer) { window.clearInterval(this._typingTimer); this._typingTimer = null; }
    if (changed) this._typingRender();
  }

  _typingText(chatId) {
    const m = this._typing.get(chatId);
    if (!m || !m.size) return "";
    const chat = this._chats.find(c => c.id === chatId);
    const names = [...m.values()].map(t => t.name);
    if (!chat || chat.type !== "group") return "печатает…";
    if (names.length === 1) return `${names[0]} печатает…`;
    if (names.length <= 3) return `${names.join(", ")} печатают…`;
    return `${names.length} человека печатают…`;
  }

  _typingRender() {
    this._renderChatList();
    this._renderChatHeader();
    const line = this.$("#typing");
    if (line) {
      const t = this._selectedId ? this._typingText(this._selectedId) : "";
      line.textContent = t;
      line.hidden = !t;
    }
  }

  _typingNotify() {
    if (!this._selectedId) return;
    const v = this.$("#message").value;
    if (!v.trim()) return;
    const now = Date.now();
    if (this._typingSentChat === this._selectedId && now - this._typingSentAt < TYPING_SEND_MS) return;
    this._typingSentAt = now;
    this._typingSentChat = this._selectedId;
    this._api({ type: "ha_messenger/typing", chat_id: this._selectedId }).catch(() => {});
  }

  _uname(id) { return this._users.get(id) || "Удалённый пользователь"; }

  _time(value, short = false) {
    try {
      const d = new Date(value);
      const today = new Date();
      const sameDay = d.toDateString() === today.toDateString();
      const opts = sameDay || short
        ? { hour: "2-digit", minute: "2-digit" }
        : { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" };
      return new Intl.DateTimeFormat("ru-RU", opts).format(d);
    } catch (_) { return ""; }
  }

  // --------------------------------------------------------------- build
  _build() {
    this._built = true;
    this.shadowRoot.innerHTML = `
      <style>
        :host { display:block; height:100%; box-sizing:border-box; color:var(--primary-text-color); background:var(--primary-background-color); }
        * { box-sizing:border-box; }
        button, input, textarea { font:inherit; color:inherit; }
        [hidden] { display:none !important; }
        .root { display:flex; flex-direction:column; height:100%; }
        .bar { display:flex; align-items:center; gap:8px; padding:8px 12px; background:var(--app-header-background-color, var(--primary-color)); color:var(--app-header-text-color, var(--text-primary-color, white)); flex:none; }
        .bar h1 { font-size:20px; font-weight:400; margin:0; flex:1; }
        .bar button { background:transparent; color:inherit; border:0; font-size:20px; line-height:1; padding:6px 10px; cursor:pointer; border-radius:8px; }
        .bar button:hover { background:rgba(255,255,255,.15); }
        #menu { display:none; font-size:24px; }
        #menu.show { display:block; }
        .state { padding:28px 12px; text-align:center; color:var(--secondary-text-color); }
        .error { color:var(--error-color, #c62828); white-space:pre-wrap; padding:8px 14px; }
        .layout { flex:1; min-height:0; display:grid; grid-template-columns:320px 1fr; grid-template-rows:minmax(0,1fr); }
        .side { border-right:1px solid var(--divider-color); display:flex; flex-direction:column; min-height:0; background:var(--card-background-color); }
        .side-head { display:flex; align-items:center; justify-content:space-between; padding:10px 14px; border-bottom:1px solid var(--divider-color); font-weight:500; }
        .btn { border:0; border-radius:10px; padding:8px 14px; background:var(--primary-color); color:var(--text-primary-color, white); cursor:pointer; }
        .btn.secondary { background:var(--secondary-background-color); color:var(--primary-text-color); }
        .composebox { position:relative; flex:none; }
        .compose { align-items:flex-end; }
        .root { --ib:22px; --big:34px; --em:24px; }
        .root[data-scale="s"] { --ib:16px; --big:26px; --em:20px; }
        .root[data-scale="l"] { --ib:28px; --big:42px; --em:30px; }
        .ib { background:transparent; border:0; font-size:var(--ib); line-height:1; padding:6px 4px; cursor:pointer; border-radius:8px; flex:none; align-self:center; color:inherit; }
        .ib:hover { background:var(--secondary-background-color); }
        .grow { flex:1; }
        .pendbar { display:flex; align-items:center; gap:10px; padding:6px 14px; background:var(--secondary-background-color); font-size:13px; border-top:1px solid var(--divider-color); }
        .pendbar img { height:40px; border-radius:6px; }
        .callov { position:fixed; inset:0; z-index:60; background:rgba(20,24,28,.96); color:#fff; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:12px; padding:24px; box-sizing:border-box; }
        .callov .avatar { width:104px; height:104px; border-radius:50%; background:var(--primary-color, #03a9f4); display:flex; align-items:center; justify-content:center; font-size:46px; }
        .callov .cname { font-size:24px; text-align:center; }
        .callov .cstat { opacity:.8; font-size:16px; min-height:1.3em; text-align:center; }
        .callov .cbtns { display:flex; gap:22px; margin-top:24px; }
        .callov .cbtn { width:64px; height:64px; border-radius:50%; border:none; font-size:26px; cursor:pointer; color:#fff; background:#555; }
        .callov .cbtn.green { background:#2e9e4f; } .callov .cbtn.red { background:#d32f2f; } .callov .cbtn.on { background:#fff; color:#000; }
        .callov #call-hang { transform:rotate(135deg); }
        .recbar { flex-wrap:wrap; }
        .recbar .muted { font-size:12px; opacity:.7; }
        .recprev { height:64px; width:64px; object-fit:cover; border-radius:50%; background:#000; transform:scaleX(-1); }
        .recdot { width:10px; height:10px; border-radius:50%; background:var(--error-color, #c62828); animation:rp 1s infinite; }
        @keyframes rp { 50% { opacity:.25; } }
        .emoji-panel { position:absolute; left:8px; bottom:100%; margin-bottom:4px; width:min(340px, calc(100% - 16px)); background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:12px; box-shadow:0 4px 16px rgba(0,0,0,.25); z-index:5; padding:8px; }
        .emoji-panel input { width:100%; box-sizing:border-box; margin-bottom:6px; }
        .ecats { display:flex; gap:2px; margin-bottom:4px; }
        .ecat { flex:1; border:0; background:transparent; font-size:18px; padding:4px; cursor:pointer; border-radius:6px; border-bottom:2px solid transparent; }
        .ecat.active { border-bottom-color:var(--primary-color); }
        .egrid { display:flex; flex-wrap:wrap; max-height:190px; overflow:auto; }
        .egrid button { border:0; background:transparent; font-size:var(--em); width:12.5%; padding:3px 0; cursor:pointer; border-radius:6px; }
        .egrid button:hover { background:var(--secondary-background-color); }
        .egrid .elabel { width:100%; font-size:11px; color:var(--secondary-text-color); padding:2px 4px; }
        .bubble.big { font-size:var(--big); line-height:1.2; padding:4px 10px; }
        .bubble.media { padding:4px; }
        .bubble.media .cap { padding:6px 9px 4px; }
        .att-img { display:block; max-width:min(320px, 100%); max-height:320px; border-radius:10px; cursor:zoom-in; background:var(--secondary-background-color); min-width:80px; min-height:60px; }
        .att-video { display:block; max-width:min(320px, 100%); max-height:360px; border-radius:10px; background:#000; }
        .att-audio { display:block; width:min(260px, 100%); height:40px; }
        .att-file { display:flex; align-items:center; gap:8px; padding:8px 10px; border-radius:10px; background:var(--secondary-background-color); color:inherit; text-decoration:none; max-width:min(320px, 100%); box-sizing:border-box; }
        .att-file .fn { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-weight:500; }
        .att-file .fs { font-size:12px; color:var(--secondary-text-color); white-space:nowrap; }
        .att-gone { color:var(--secondary-text-color); font-style:italic; padding:4px 8px; font-size:13px; }
        .reacts { display:flex; flex-wrap:wrap; gap:4px; margin:3px 5px 0; align-items:center; }
        .rchip { border:1px solid var(--divider-color); background:var(--card-background-color); border-radius:12px; padding:1px 8px; font-size:13px; cursor:pointer; color:inherit; }
        .rchip.mine { border-color:var(--primary-color); background:var(--secondary-background-color); }
        .radd { border:0; background:transparent; color:var(--secondary-text-color); cursor:pointer; font-size:14px; opacity:.55; padding:0 4px; }
        .radd:hover { opacity:1; }
        .rpick { display:flex; gap:2px; background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:14px; padding:2px 6px; margin:3px 5px 0; }
        .rpick button { border:0; background:transparent; font-size:20px; cursor:pointer; padding:2px 4px; }
        .viewer { background:rgba(0,0,0,.88); z-index:20; }
        .viewer img { max-width:100%; max-height:100%; object-fit:contain; }
        .viewer .x { position:absolute; top:12px; right:16px; color:#fff; font-size:26px; }
        .dialog.wide { width:min(760px,100%); }
        .stabs { display:flex; gap:2px; overflow-x:auto; border-bottom:1px solid var(--divider-color); margin:0 -4px 12px; }
        .stab { flex:none; padding:8px 12px; border:0; background:transparent; color:var(--secondary-text-color); cursor:pointer; border-bottom:2px solid transparent; font:inherit; }
        .stab.active { color:var(--primary-text-color); border-bottom-color:var(--primary-color); font-weight:500; }
        .card { border:1px solid var(--divider-color); border-radius:12px; padding:10px 12px; margin:8px 0; }
        .card .top { display:flex; align-items:center; gap:8px; }
        .card .top b { flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; }
        .card .btns { display:flex; gap:6px; flex-wrap:wrap; margin-top:8px; }
        .btn.small { padding:5px 10px; font-size:13px; }
        .hint { font-size:12px; color:var(--secondary-text-color); margin:4px 0 0; line-height:1.4; }
        .dialog textarea.code { width:100%; box-sizing:border-box; min-height:96px; font-family:monospace; font-size:12px; resize:vertical; }
        .dialog textarea.targets { width:100%; box-sizing:border-box; min-height:52px; resize:vertical; font:inherit; }
        .test { font-size:13px; margin-top:6px; }
        .test.ok { color:var(--success-color, #43a047); }
        .test.bad { color:var(--error-color, #c62828); }
        .kv { display:grid; grid-template-columns:auto 1fr; gap:4px 14px; font-size:14px; }
        .kv span:nth-child(odd) { color:var(--secondary-text-color); }
        .btn.danger { background:var(--error-color, #c62828); }
        .btn:disabled { opacity:.5; cursor:default; }
        .list { overflow:auto; flex:1; }
        .item { display:flex; gap:10px; align-items:center; padding:10px 14px; cursor:pointer; border-bottom:1px solid var(--divider-color); }
        .item:hover { background:var(--secondary-background-color); }
        .item.active { background:var(--secondary-background-color); }
        .avatar { flex:none; width:40px; height:40px; border-radius:50%; background:var(--primary-color); color:var(--text-primary-color, white); display:flex; align-items:center; justify-content:center; font-weight:500; }
        .avatar.group { background:var(--accent-color, var(--primary-color)); }
        .info { flex:1; min-width:0; }
        .row { display:flex; justify-content:space-between; gap:8px; align-items:baseline; }
        .name { font-weight:500; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
        .when { font-size:12px; color:var(--secondary-text-color); flex:none; }
        .preview { font-size:13px; color:var(--secondary-text-color); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
        .tabs { display:flex; border-bottom:1px solid var(--divider-color); }
        .tab { flex:1; padding:10px 6px; text-align:center; cursor:pointer; border:0; background:transparent; border-bottom:2px solid transparent; color:var(--secondary-text-color); }
        .tab.active { color:var(--primary-text-color); border-bottom-color:var(--primary-color); font-weight:500; }
        .tab .badge { display:inline-flex; margin-left:6px; vertical-align:middle; }
        .peer { padding:10px 14px 4px; display:flex; align-items:center; gap:8px; font-weight:500; background:var(--secondary-background-color); }
        .dot { width:10px; height:10px; border-radius:50%; background:var(--disabled-text-color, #999); flex:none; }
        .dot.on { background:var(--success-color, #43a047); }
        .dot.off { background:var(--error-color, #c62828); }
        .peer-note { padding:0 14px 8px; font-size:12px; color:var(--secondary-text-color); background:var(--secondary-background-color); }
        .st.ok { color:var(--success-color, #43a047); }
        .st.wait { color:var(--secondary-text-color); }
        .st.bad { color:var(--error-color, #c62828); }
        .own .meta { text-align:right; }
        .typing { color:var(--success-color, #43a047) !important; font-style:italic; }
        .typing-line { padding:2px 16px 0; min-height:18px; font-size:12px; font-style:italic; color:var(--success-color, #43a047); flex:none; }
        .tick { letter-spacing:-3px; font-size:13px; font-weight:600; color:var(--secondary-text-color); cursor:default; }
        .tick.read { color:var(--info-color, #2196f3); }
        .cnt { font-size:11px; color:var(--secondary-text-color); }
        .retry { border:0; background:transparent; color:var(--primary-color); cursor:pointer; text-decoration:underline; padding:0; }
        .msg-err { font-size:12px; color:var(--error-color, #c62828); margin:3px 6px 0; max-width:85%; text-align:right; }
        .pdot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; background:var(--disabled-text-color, #999); }
        .pdot.on { background:var(--success-color, #43a047); }
        .where { font-size:12px; color:var(--secondary-text-color); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
        .where.on { color:var(--success-color, #43a047); }
        .apps { color:var(--secondary-text-color); margin-left:4px; }
        .avatar { position:relative; }
        .avatar .adot { position:absolute; right:-1px; bottom:-1px; width:12px; height:12px; border-radius:50%; background:var(--success-color, #43a047); border:2px solid var(--card-background-color); }
        .badge { flex:none; min-width:20px; height:20px; padding:0 6px; border-radius:10px; background:var(--primary-color); color:var(--text-primary-color, white); font-size:12px; display:flex; align-items:center; justify-content:center; margin-left:6px; }
        .main { display:flex; flex-direction:column; min-height:0; min-width:0; }
        .chat-head { display:flex; align-items:center; gap:10px; padding:8px 14px; border-bottom:1px solid var(--divider-color); background:var(--card-background-color); flex:none; }
        .chat-head .title { flex:1; min-width:0; font-weight:500; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
        .chat-head .sub { font-size:12px; color:var(--secondary-text-color); font-weight:400; }
        #back { display:none; background:transparent; border:0; font-size:22px; cursor:pointer; padding:4px 8px; }
        .history { flex:1; min-height:0; overflow:auto; padding:12px 14px; }
        .message { display:flex; flex-direction:column; align-items:flex-start; margin:6px 0 12px; }
        .message.own { align-items:flex-end; }
        .message.system { align-items:center; }
        .meta { font-size:12px; color:var(--secondary-text-color); margin:0 5px 3px; }
        .bubble { max-width:85%; overflow-wrap:anywhere; padding:9px 13px; border-radius:14px; background:var(--secondary-background-color); line-height:1.45; }
        .own .bubble { background:var(--primary-color); color:var(--text-primary-color, white); }
        .system .bubble { background:transparent; color:var(--secondary-text-color); font-size:13px; padding:2px 8px; }
        .compose { display:flex; gap:8px; padding:10px 14px; border-top:1px solid var(--divider-color); background:var(--card-background-color); flex:none; }
        textarea, input[type=text] { border:1px solid var(--divider-color); border-radius:10px; padding:10px; background:var(--primary-background-color); }
        textarea { flex:1; min-width:0; resize:none; min-height:44px; max-height:140px; }
        .placeholder { flex:1; display:flex; align-items:center; justify-content:center; color:var(--secondary-text-color); padding:20px; text-align:center; }
        .overlay { position:fixed; inset:0; background:rgba(0,0,0,.5); display:flex; align-items:center; justify-content:center; padding:16px; z-index:10; }
        .dialog { background:var(--card-background-color); color:var(--primary-text-color); border-radius:14px; padding:18px; width:min(440px,100%); max-height:90vh; overflow:auto; }
        .dialog h3 { margin:0 0 12px; font-weight:500; }
        .dialog label.field { display:block; margin:10px 0 4px; font-size:13px; color:var(--secondary-text-color); }
        .dialog input[type=text] { width:100%; }
        .pick { display:flex; align-items:center; gap:8px; padding:6px 2px; }
        .pick.removed .pname { text-decoration:line-through; opacity:.6; }
        .pname { flex:1; }
        .tag { font-size:12px; color:var(--secondary-text-color); }
        .dialog select, .dialog input[type=number] { width:100%; box-sizing:border-box; border:1px solid var(--divider-color); border-radius:10px; padding:9px; background:var(--primary-background-color); color:inherit; font:inherit; }
        .dialog hr { border:0; border-top:1px solid var(--divider-color); margin:16px 0 4px; }
        .dialog .info { font-size:13px; color:var(--secondary-text-color); line-height:1.5; }
        .dialog .ok { color:var(--success-color, #43a047); font-size:13px; margin-top:8px; }
        .actions { display:flex; gap:8px; justify-content:flex-end; margin-top:16px; flex-wrap:wrap; }
        .x { background:transparent; border:0; cursor:pointer; font-size:16px; color:var(--error-color, #c62828); }
        @media (max-width:700px) {
          .layout { grid-template-columns:1fr; }
          .main { display:none; }
          .layout.chat-open .side { display:none; }
          .layout.chat-open .main { display:flex; }
          #back { display:block; }
          .bubble { max-width:92%; }
          .root:not([data-scale="s"]):not([data-scale="m"]):not([data-scale="l"]) { --ib:18px; --big:28px; --em:22px; }
        }
        @media (max-width:700px) {
          .compose { flex-wrap:wrap; gap:4px 8px; padding:8px 10px; }
          .compose textarea { flex:1 1 100%; order:-1; }
          .compose #send { margin-left:auto; }
        }
      </style>
      <div class="root">
        <div class="bar">
          <button id="menu" title="Меню" aria-label="Меню">☰</button>
          <h1>Мессенджер</h1>
          <button id="notif" title="Включить уведомления в браузере" aria-label="Уведомления" hidden>🔔</button>
          <button id="cleanup" title="Очистка истории" aria-label="Очистка" hidden>🧹</button>
          <button id="settings" title="Настройки" aria-label="Настройки" hidden>⚙</button>
        </div>
        <div id="state" class="state">Загрузка…</div>
        <div id="error" class="error" hidden></div>
        <div class="layout" hidden>
          <div class="side">
            <div class="tabs" id="tabs" hidden>
              <button class="tab active" id="tab-local">Чаты</button>
              <button class="tab" id="tab-remote">Между серверами<span class="badge" id="remote-badge" hidden></span></button>
            </div>
            <div class="side-head" id="side-head"><span>Чаты</span><button class="btn" id="newgroup">+ Группа</button></div>
            <div class="list" id="list"></div>
          </div>
          <div class="main">
            <div class="callov" id="call" hidden>
              <div class="avatar" id="call-avatar"></div>
              <div class="cname" id="call-name"></div>
              <div class="cstat" id="call-status"></div>
              <div class="cbtns">
                <button class="cbtn" id="call-mute" title="Микрофон" aria-label="Микрофон" hidden>🎤</button>
                <button class="cbtn red" id="call-decline" title="Отклонить" aria-label="Отклонить" hidden>✖</button>
                <button class="cbtn green" id="call-accept" title="Принять" aria-label="Принять" hidden>📞</button>
                <button class="cbtn red" id="call-hang" title="Завершить" aria-label="Завершить" hidden>📞</button>
              </div>
              <audio id="call-audio" autoplay playsinline></audio>
            </div>
            <div class="chat-head" id="head" hidden>
              <button id="back" aria-label="Назад">←</button>
              <div class="title" id="title"></div>
              <button class="ib" id="call-btn" title="Позвонить" aria-label="Позвонить" hidden>📞</button>
              <button class="btn secondary" id="manage" hidden>Участники</button>
            </div>
            <div class="placeholder" id="ph">Выберите чат слева или создайте группу.</div>
            <div class="history" id="history" aria-live="polite" hidden></div>
            <div class="typing-line" id="typing" hidden></div>
            <div class="composebox" id="compose" hidden>
              <div class="emoji-panel" id="emoji-panel" hidden></div>
              <div class="pendbar" id="pending" hidden><span id="pend-name"></span><button class="ib" id="pend-x" title="Убрать вложение">✕</button></div>
              <div class="pendbar recbar" id="rec" hidden><video id="rec-preview" class="recprev" muted playsinline hidden></video><span class="recdot" id="rec-dot"></span><span id="rec-time">0:00</span><span id="rec-hint" class="muted" hidden>Выберите камеру 🔄 и нажмите «Начать запись»</span><button class="ib" id="rec-flip" title="Переключить камеру" aria-label="Переключить камеру" hidden>🔄</button><span class="grow"></span><button class="btn secondary small" id="rec-cancel">Отмена</button><button class="btn small" id="rec-go" hidden>⏺ Начать запись</button><button class="btn small" id="rec-send">Отправить</button></div>
              <div class="compose" id="compose-row">
                <button class="ib" id="emoji-btn" title="Смайлы" aria-label="Смайлы">😊</button>
                <button class="ib" id="attach-btn" title="Фото или видео" aria-label="Прикрепить">📎</button>
                <textarea id="message" maxlength="4000" rows="1" placeholder="Сообщение… (Enter — отправить, Shift+Enter — новая строка)"></textarea>
                <button class="ib" id="photo-btn" title="Сделать фото" aria-label="Сделать фото">📷</button>
                <button class="ib" id="cam-btn" title="Видеосообщение" aria-label="Видеосообщение">🎥</button>
                <button class="ib" id="mic-btn" title="Голосовое сообщение" aria-label="Голосовое сообщение">🎤</button>
                <button class="btn" id="send">Отправить</button>
              </div>
              <input type="file" id="file-input" hidden>
            </div>
          </div>
        </div>
      </div>`;

    this.$("#menu").addEventListener("click", () =>
      this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })));
    this.$("#notif").addEventListener("click", () => this._askNotificationPermission());
    this.$("#cleanup").addEventListener("click", () => this._openCleanupDialog());
    this.$("#settings").addEventListener("click", () => this._openSettings());
    this.$("#back").addEventListener("click", () => this._back());
    this.$("#send").addEventListener("click", () => this._sendMessage());
    this.$("#newgroup").addEventListener("click", () => this._openGroupDialog(null));
    this.$("#tab-local").addEventListener("click", () => this._setTab("local"));
    this.$("#tab-remote").addEventListener("click", () => this._setTab("remote"));
    this.$("#call-btn").addEventListener("click", () => { const c = this._chat; if (c && c.type === "direct") this._callStart((c.members || []).find(x => x !== this._me)); });
    this.$("#call-accept").addEventListener("click", () => this._callAccept());
    this.$("#call-decline").addEventListener("click", () => this._callEnd("decline", "Звонок отклонён"));
    this.$("#call-hang").addEventListener("click", () => this._callEnd("hangup", "Звонок завершён"));
    this.$("#call-mute").addEventListener("click", () => this._callMute());
    this.$("#manage").addEventListener("click", () => { const c = this._chat; if (c) this._openGroupDialog(c); });
    this.$("#list").addEventListener("click", e => {
      const item = e.target.closest(".item");
      if (!item) return;
      if (item.dataset.peer) this._openRemote(item.dataset.peer, item.dataset.name);
      else this._selectChat(item.dataset.id);
    });
    this.$("#history").addEventListener("click", e => {
      const b = e.target.closest("[data-retry]");
      if (b) { this._retry(b.dataset.retry); return; }
      const msgEl = e.target.closest("[data-msg]");
      const view = e.target.closest("[data-view]");
      if (view) { this._openViewer(view.dataset.view); return; }
      const rc = e.target.closest("[data-react]");
      if (rc && msgEl) { this._react(msgEl.dataset.msg, rc.dataset.react); return; }
      if (e.target.closest("[data-radd]") && msgEl) {
        const old = msgEl.querySelector(".rpick");
        if (old) { old.remove(); return; }
        msgEl.querySelectorAll(".rpick").forEach(x => x.remove());
        msgEl.querySelector(".reacts").insertAdjacentHTML("afterend",
          `<div class="rpick">${REACTIONS.map(x => `<button data-react="${x}">${x}</button>`).join("")}</div>`);
      }
    });
    this.$("#emoji-btn").addEventListener("click", () => this._toggleEmojiPanel());
    this.$("#attach-btn").addEventListener("click", () => this.$("#file-input").click());
    this.$("#file-input").addEventListener("change", e => {
      const f = e.target.files && e.target.files[0];
      e.target.value = "";
      if (!f) return;
      this._error = ""; this._updateError();
      this._pendSet(f);
    });
    this.$("#pend-x").addEventListener("click", () => this._pendClear());
    this.$("#mic-btn").addEventListener("click", () => this._recStart());
    this.$("#cam-btn").addEventListener("click", () => this._recStart(true));
    this.$("#photo-btn").addEventListener("click", () => this._photoStart());
    this.$("#rec-cancel").addEventListener("click", () => this._recStop(false));
    this.$("#rec-send").addEventListener("click", () => this._recStop(true));
    this.$("#rec-flip").addEventListener("click", () => this._recFlip());
    this.$("#rec-go").addEventListener("click", () => { if (this._rec && this._rec.photo) this._photoSnap(); else this._recBegin(); });
    this.shadowRoot.addEventListener("keydown", e => { if (e.key === "Escape") this._toggleEmojiPanel(false); });
    this.shadowRoot.addEventListener("mousedown", e => {
      const p = this.$("#emoji-panel");
      if (p && !p.hidden && !e.target.closest("#emoji-panel") && !e.target.closest("#emoji-btn")) p.hidden = true;
    });
    this.$("#message").addEventListener("input", () => this._typingNotify());
    this.$("#message").addEventListener("keydown", e => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); this._sendMessage(); }
    });
    this._updateMenuButton();
    this._updateNotifButton();
    this._applyUiScale();
  }

  _showMain() {
    this.$("#state").hidden = true;
    this.$(".layout").hidden = false;
    this._updateError();
  }

  _updateTabs() {
    if (!this._built) return;
    this.$("#tabs").hidden = !this._remoteEnabled;
    if (!this._remoteEnabled && this._tab !== "local") this._tab = "local";
    this.$("#tab-local").classList.toggle("active", this._tab === "local");
    this.$("#tab-remote").classList.toggle("active", this._tab === "remote");
    this.$("#side-head").hidden = this._tab !== "local";
    const unread = this._chats.filter(c => c.type === "remote").reduce((n, c) => n + (c.unread || 0), 0);
    const b = this.$("#remote-badge");
    b.hidden = !unread;
    b.textContent = unread > 99 ? "99+" : String(unread);
  }

  _uiScale() {
    try { const v = window.localStorage.getItem("ham_ui_scale"); return ["s", "m", "l"].includes(v) ? v : "auto"; } catch (_) { return "auto"; }
  }

  _setUiScale(v) {
    try { if (v === "auto") window.localStorage.removeItem("ham_ui_scale"); else window.localStorage.setItem("ham_ui_scale", v); } catch (_) {}
    this._applyUiScale();
  }

  _applyUiScale() {
    const r = this.$(".root");
    if (r) r.dataset.scale = this._uiScale();
  }

  _isAdmin() { return !!(this._hass && this._hass.user && this._hass.user.is_admin); }

  _updateMenuButton() { this.$("#menu").classList.toggle("show", this._narrow); }

  _updateNotifButton() {
    const b = this.$("#notif");
    b.hidden = !("Notification" in window) || Notification.permission !== "default";
  }

  _updateError() {
    const el = this.$("#error");
    el.textContent = this._error;
    el.hidden = !this._error;
    if (this._error && this._initState !== "done") this.$("#state").hidden = true;
  }

  // ----------------------------------------------------------- rendering
  _chatItemHtml(c) {
    const last = c.last_message;
    let preview = "";
    if (last) {
      preview = last.system ? last.text
        : (c.type === "group" ? `${last.sender_name}: ` : (last.sender_name === c.name ? "" : "Вы: ")) + last.text;
    }
    const initial = c.type === "group" ? "👥" : this._escape((c.name || "?").trim().charAt(0).toUpperCase());
    const title = c.type === "remote" ? `${c.name} · ${c.peer_name || ""}` : c.name;
    const typingText = this._typingText(c.id);
    if (typingText) preview = typingText;
    const dot = c.type === "direct" && c.presence && c.presence.online ? '<span class="adot"></span>' : "";
    let where = "";
    if (c.type === "remote") where = this._whereHtml(this._entriesRemote(this._peerUser(c.peer, c.name), c.peer_name || ""));
    else if (c.type === "direct") where = this._whereHtml(this._entriesLocal(c));
    return `<div class="item ${c.id === this._selectedId ? "active" : ""}" data-id="${this._escape(c.id)}">
      <div class="avatar ${c.type === "group" ? "group" : ""}">${initial}${dot}</div>
      <div class="info">
        <div class="row"><div class="name">${this._escape(title)}</div><div class="when">${last ? this._escape(this._time(last.timestamp)) : ""}</div></div>
        ${where}
        <div class="row"><div class="preview ${typingText ? "typing" : ""}">${this._escape(preview)}</div>${c.unread ? `<div class="badge">${c.unread > 99 ? "99+" : c.unread}</div>` : ""}</div>
      </div></div>`;
  }

  _renderChatList() {
    const list = this.$("#list");
    if (!list) return;
    this._updateTabs();
    if (this._tab === "remote") { list.innerHTML = this._remoteListHtml(); return; }
    const local = this._chats.filter(c => c.type !== "remote");
    list.innerHTML = local.length ? local.map(c => this._chatItemHtml(c)).join("")
      : '<div class="state">Нет других пользователей. Добавьте пользователей в настройках НА.</div>';
  }

  _remoteListHtml() {
    const remote = this._chats.filter(c => c.type === "remote");
    if (!this._peers.length && !remote.length) {
      return `<div class="state">${this._peersLoading ? "Проверяю связь с серверами…" : "Нет доступных серверов."}</div>`;
    }
    const out = [];
    const peerIds = new Set(this._peers.map(p => p.id));
    for (const p of this._peers) {
      const dot = p.online ? "on" : "off";
      out.push(`<div class="peer"><span class="dot ${dot}"></span>${this._escape(p.name)}</div>`);
      out.push(`<div class="peer-note">${p.online ? "на связи" : "нет связи: " + this._escape(p.error || "") + ". Сообщения встанут в очередь."}</div>`);
      const have = new Set();
      const mine = remote.filter(c => c.peer === p.id);
      for (const c of mine) have.add(c.name.toLowerCase());
      // сначала чаты с историей
      for (const c of mine) out.push(this._chatItemHtml(c));
      // затем остальные доступные собеседники
      for (const u of p.users) {
        if (have.has(u.name.toLowerCase())) continue;
        out.push(`<div class="item" data-peer="${this._escape(p.id)}" data-name="${this._escape(u.name)}">
          <div class="avatar">${this._escape(u.name.trim().charAt(0).toUpperCase())}</div>
          <div class="info"><div class="name">${this._escape(u.name)}</div>${this._whereHtml(this._entriesRemote(u, p.name)) || '<div class="preview">Написать</div>'}</div></div>`);
      }
    }
    // чаты с серверами, которых сейчас нет в ответе (например, оффлайн)
    const orphan = remote.filter(c => !peerIds.has(c.peer));
    if (orphan.length) {
      out.push('<div class="peer">Другие</div>');
      for (const c of orphan) out.push(this._chatItemHtml(c));
    }
    return out.join("");
  }

  _renderChatHeader() {
    const chat = this._chat;
    this.$("#head").hidden = !chat;
    this.$("#compose").hidden = !chat;
    this.$("#history").hidden = !chat;
    this.$("#ph").hidden = !!chat;
    if (!chat) return;
    let sub = "";
    if (chat.type === "group") {
      sub = `<div class="sub">${chat.members.length} участн.</div>`;
    } else if (chat.type === "remote") {
      const w = this._whereInfo(this._entriesRemote(this._peerUser(chat.peer, chat.name), chat.peer_name || ""));
      sub = `<div class="sub">чат через сервер «${this._escape(chat.peer_name || "")}»${w ? " · " + this._escape(w.text) + (w.apps ? " " + this._escape(w.apps) : "") : ""}</div>`;
    } else if (chat.type === "direct") {
      const w = this._whereInfo(this._entriesLocal(chat));
      if (w) sub = `<div class="sub">${this._escape(w.text)}${w.apps ? " " + this._escape(w.apps) : ""}</div>`;
    }
    const typingNow = this._typingText(chat.id);
    if (typingNow) sub = `<div class="sub typing">${this._escape(typingNow)}</div>`;
    this.$("#title").innerHTML = `${this._escape(chat.name)}${sub}`;
    this._updateCallBtn();
    this.$("#manage").hidden = chat.type !== "group";
    this.$("#manage").textContent = chat.can_manage ? "Участники" : "О группе";
    this._updateCompose();
  }

  _isEmojiOnly(t) {
    const x = String(t || "").trim();
    if (!x || x.length > 40) return false;
    try { return /^(?:\p{Extended_Pictographic}|\p{Emoji_Modifier}|[‍️⃣]|\s){1,16}$/u.test(x) && /\p{Extended_Pictographic}/u.test(x); }
    catch (_) { return false; }
  }

  _attHtml(a) {
    if (a.deleted) {
      const lbl = { image: "Фото", video: "Видео", voice: "Голосовое сообщение", file: "Файл" }[a.kind] || "Вложение";
      return `<div class="att-gone">🗑 ${lbl} удалено</div>`;
    }
    const id = this._escape(a.id);
    if (a.kind === "image") return `<img class="att-img" data-att="${id}" data-view="${id}" alt="Фото">`;
    if (a.kind === "video") return `<video class="att-video" data-att="${id}" controls playsinline preload="metadata"></video>`;
    if (a.kind === "voice") {
      const d = a.duration ? ` <span class="tag">${this._escape(this._fmtDur(a.duration))}</span>` : "";
      return `<audio class="att-audio" data-att="${id}" controls preload="none"></audio>${d}`;
    }
    if (a.kind === "file") {
      return `<a class="att-file" data-att="${id}" download="${this._escape(a.name || "file")}" target="_blank" rel="noopener"><span class="fi">📎</span><span class="fn">${this._escape(a.name || "Файл")}</span><span class="fs">${this._escape(this._fmtBytes(a.size || 0))}</span></a>`;
    }
    return "";
  }

  _fmtDur(sec) {
    const n = Math.max(0, Math.round(sec));
    return `${Math.floor(n / 60)}:${String(n % 60).padStart(2, "0")}`;
  }

  _reactHtml(m) {
    const chat = this._chat;
    if (!chat) return "";
    const r = m.reactions || {};
    const chips = Object.keys(r).filter(e => r[e] && r[e].length).map(e => {
      const names = r[e].map(id => id === this._me ? "Вы" : (String(id).startsWith("r:") ? (chat.name || "Собеседник") : this._uname(id))).join(", ");
      return `<button class="rchip ${r[e].includes(this._me) ? "mine" : ""}" data-react="${this._escape(e)}" title="${this._escape(names)}">${e} ${r[e].length}</button>`;
    }).join("");
    return `<div class="reacts">${chips}<button class="radd" data-radd title="Добавить реакцию" aria-label="Реакция">☺</button></div>`;
  }

  _msgHtml(m) {
    if (m.system) {
      return `<div class="message system"><div class="bubble">${this._escape(m.text)}</div></div>`;
    }
    const own = m.sender_id === this._me;
    const name = this._users.has(m.sender_id) ? this._users.get(m.sender_id) : m.sender_name;
    const t = own ? this._tickInfo(m) : null;
    const status = t ? ` · ${t.html}` : "";
    const err = own && m.status && m.error && ["queued", "failed"].includes(m.status)
      ? `<div class="msg-err">${this._escape(m.error)}</div>` : "";
    const text = this._escape(m.text).replace(/\n/g, "<br>");
    let bubble;
    if (m.attachment) {
      bubble = `<div class="bubble media">${this._attHtml(m.attachment)}${m.text ? `<div class="cap">${text}</div>` : ""}</div>`;
    } else {
      bubble = `<div class="bubble ${this._isEmojiOnly(m.text) ? "big" : ""}">${text}</div>`;
    }
    return `<div class="message ${own ? "own" : ""}" data-msg="${this._escape(m.id)}">
      <div class="meta">${own ? "" : this._escape(name) + " · "}${this._escape(this._time(m.timestamp))}${status}</div>
      ${bubble}${this._reactHtml(m)}${err}</div>`;
  }

  // --- подписанные ссылки на вложения
  async _attUrl(id, force = false) {
    const c = this._attUrls.get(id);
    if (c && !force && c.exp > Date.now() + 60000) return c.url;
    const r = await this._api({ type: "auth/sign_path", path: `/api/ha_messenger/file/${id}`, expires: 21600 });
    this._attUrls.set(id, { url: r.path, exp: Date.now() + 21600 * 1000 });
    return r.path;
  }

  _hydrate(root) {
    if (!root) return;
    root.querySelectorAll("[data-att]").forEach(el => {
      if (el.dataset.ready) return;
      el.dataset.ready = "1";
      const id = el.dataset.att;
      const setUrl = url => { if (el.tagName === "A") el.href = url; else el.src = url; };
      this._attUrl(id).then(setUrl).catch(() => {});
      el.addEventListener("error", () => {
        if (el.dataset.retried) return;
        el.dataset.retried = "1";
        this._attUrl(id, true).then(setUrl).catch(() => {});
      });
    });
  }

  async _openViewer(id) {
    let url;
    try { url = await this._attUrl(id); } catch (_) { return; }
    const wrap = document.createElement("div");
    wrap.className = "overlay viewer";
    wrap.innerHTML = `<img alt="Фото"><button class="x" aria-label="Закрыть">✕</button>`;
    wrap.querySelector("img").src = url;
    wrap.addEventListener("click", () => wrap.remove());
    this.shadowRoot.appendChild(wrap);
  }

  _renderMessages(toBottom) {
    const h = this.$("#history");
    if (!h) return;
    h.innerHTML = this._messages.length
      ? this._messages.map(m => this._msgHtml(m)).join("")
      : '<div class="state">Сообщений пока нет. Напишите первым.</div>';
    this._hydrate(h);
    if (toBottom) this._stickBottom();
  }

  // Открыли чат: показываем конец переписки и удерживаем его внизу, пока
  // догружаются фото/видео (они меняют высоту уже после отрисовки).
  _stickBottom() {
    const h = this.$("#history");
    if (!h) return;
    this._stickUntil = Date.now() + 4000;
    const go = () => {
      if (Date.now() >= this._stickUntil) return;
      h.scrollTop = h.scrollHeight;
      // если прокручивается не сама лента, а страница целиком — показываем последнее сообщение через предков
      const last = h.lastElementChild;
      if (last && h.scrollHeight <= h.clientHeight + 1 && last.scrollIntoView) last.scrollIntoView({ block: "end" });
    };
    go();
    window.requestAnimationFrame(go);
    [60, 200, 600, 1500].forEach(ms => window.setTimeout(go, ms));
    if (!h.dataset.stick) {
      h.dataset.stick = "1";
      ["load", "loadedmetadata", "loadeddata"].forEach(ev => h.addEventListener(ev, go, true));
      ["wheel", "touchstart", "keydown", "mousedown"].forEach(ev => h.addEventListener(ev, () => { this._stickUntil = 0; }, { passive: true }));
    }
  }

  _appendMessage(m, force = false) {
    const h = this.$("#history");
    if (!h) return;
    if (this._messages.length === 1) h.innerHTML = "";
    const near = h.scrollHeight - h.scrollTop - h.clientHeight < 80;
    h.insertAdjacentHTML("beforeend", this._msgHtml(m));
    this._hydrate(h);
    if (force || near) h.scrollTop = h.scrollHeight;
  }

  // -------------------------------------------------------------- dialogs
  _closeDialog() { const o = this.$(".overlay"); if (o) o.remove(); }

  _openDialog(html) {
    this._closeDialog();
    const wrap = document.createElement("div");
    wrap.className = "overlay";
    wrap.innerHTML = `<div class="dialog" role="dialog" aria-modal="true">${html}</div>`;
    wrap.addEventListener("mousedown", e => { if (e.target === wrap) this._closeDialog(); });
    this.shadowRoot.appendChild(wrap);
    return wrap;
  }

  _otherUsers() {
    return [...this._users.entries()].filter(([id]) => id !== this._me)
      .sort((a, b) => a[1].localeCompare(b[1], "ru"));
  }

  _openGroupDialog(chat) {
    if (!chat) return this._openCreateDialog();
    const canManage = chat.can_manage;
    const removed = new Set();
    const members = chat.members;
    const rows = members.map(id => `<div class="pick" data-id="${this._escape(id)}">
        <span class="pname">${this._escape(this._uname(id))}${id === this._me ? " (вы)" : ""}</span>
        ${id === chat.owner ? '<span class="tag">владелец</span>' : ""}
        ${canManage && id !== chat.owner && id !== this._me ? '<button class="x" title="Удалить из группы" data-remove>✕</button>' : ""}
      </div>`).join("");
    const candidates = this._otherUsers().filter(([id]) => !members.includes(id));
    const addRows = candidates.map(([id, n]) =>
      `<label class="pick"><input type="checkbox" value="${this._escape(id)}"><span class="pname">${this._escape(n)}</span></label>`).join("");

    const wrap = this._openDialog(`
      <h3>${canManage ? "Управление группой" : "О группе"}</h3>
      <label class="field">Название</label>
      <input type="text" id="g-name" maxlength="60" value="${this._escape(chat.name)}" ${canManage ? "" : "disabled"}>
      <label class="field">Участники</label>
      <div id="members">${rows}</div>
      ${canManage && candidates.length ? `<label class="field">Добавить</label><div id="adds">${addRows}</div>` : ""}
      <div class="actions">
        <button class="btn danger" id="leave">Покинуть группу</button>
        <button class="btn secondary" id="close">Закрыть</button>
        ${canManage ? '<button class="btn" id="save">Сохранить</button>' : ""}
      </div>
      <div class="error" id="d-err" hidden></div>`);

    const err = msg => { const e = wrap.querySelector("#d-err"); e.textContent = msg; e.hidden = !msg; };
    wrap.querySelector("#close").addEventListener("click", () => this._closeDialog());
    wrap.querySelectorAll("[data-remove]").forEach(btn => btn.addEventListener("click", () => {
      const row = btn.closest(".pick");
      const id = row.dataset.id;
      if (removed.has(id)) removed.delete(id); else removed.add(id);
      row.classList.toggle("removed", removed.has(id));
    }));
    wrap.querySelector("#leave").addEventListener("click", async () => {
      if (!window.confirm("Покинуть группу?")) return;
      try {
        await this._api({ type: "ha_messenger/leave_group", chat_id: chat.id });
        this._closeDialog();
        this._back();
        await this._loadChats();
      } catch (e) { err(this._errText(e)); }
    });
    const save = wrap.querySelector("#save");
    if (save) save.addEventListener("click", async () => {
      const name = wrap.querySelector("#g-name").value.trim();
      const add = [...wrap.querySelectorAll("#adds input:checked")].map(i => i.value);
      try {
        await this._api({
          type: "ha_messenger/update_group", chat_id: chat.id,
          name, add, remove: [...removed]
        });
        this._closeDialog();
        await this._loadChats();
        await this._loadMessages();
      } catch (e) { err(this._errText(e)); }
    });
  }

  // ------------------------------------------------------------- очистка
  _fmtBytes(n) {
    if (n < 1024) return `${n} Б`;
    if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} КБ`;
    return `${(n / 1024 / 1024).toFixed(1)} МБ`;
  }

  async _openCleanupDialog() {
    if (!this._isAdmin()) return;
    const wrap = this._openDialog('<h3>Очистка истории</h3><div class="info">Загрузка…</div>');
    let info;
    try { info = await this._api({ type: "ha_messenger/cleanup_info" }); }
    catch (e) {
      wrap.querySelector(".dialog").innerHTML =
        `<h3>Очистка истории</h3><div class="error">${this._escape(this._errText(e))}</div>
         <div class="actions"><button class="btn secondary" id="close">Закрыть</button></div>`;
      wrap.querySelector("#close").addEventListener("click", () => this._closeDialog());
      return;
    }
    this._renderCleanupDialog(wrap, info);
  }

  _renderCleanupDialog(wrap, info) {
    const st = info.settings || {};
    const chatOpts = (info.chats || []).map(c =>
      `<option value="${this._escape(c.id)}">${this._escape(c.title)} — ${c.count}</option>`).join("");
    const oldest = info.oldest ? this._time(info.oldest) : "—";
    wrap.querySelector(".dialog").innerHTML = `
      <h3>Очистка истории</h3>
      <div class="info" id="c-info">
        Сообщений: <b>${info.total}</b> (в чатах: ${info.local}, между серверами: ${info.remote})<br>
        Размер данных: ${this._fmtBytes(info.bytes)} · самое старое: ${this._escape(oldest)}<br>
        В очереди на отправку: ${info.queue_messages} сообщ., ${info.queue_receipts} квитанций<br>
        Вложений: ${info.attach_files || 0} (${this._fmtBytes(info.attach_bytes || 0)})
      </div>

      <label class="field">Что очистить</label>
      <select id="c-scope">
        <option value="all">Все чаты</option>
        <option value="local">Только чаты и группы этого сервера</option>
        <option value="remote">Только переписку между серверами</option>
        <option value="chat">Один выбранный чат…</option>
      </select>
      <select id="c-chat" hidden style="margin-top:6px">${chatOpts || '<option value="">Нет чатов с сообщениями</option>'}</select>

      <label class="field">Какие сообщения</label>
      <select id="c-days">
        <option value="0">Все</option>
        <option value="1">Старше 1 дня</option>
        <option value="7">Старше 7 дней</option>
        <option value="30" selected>Старше 30 дней</option>
        <option value="90">Старше 90 дней</option>
        <option value="180">Старше 180 дней</option>
        <option value="365">Старше года</option>
      </select>
      <label class="pick"><input type="checkbox" id="c-unread" checked><span class="pname">Не удалять непрочитанные</span></label>
      <label class="pick"><input type="checkbox" id="c-att"><span class="pname">Только вложения (текст сообщений останется)</span></label>
      <label class="pick" id="c-queue-row"><input type="checkbox" id="c-queue"><span class="pname">Также очистить очередь неотправленных сообщений</span></label>
      <div class="actions"><button class="btn danger" id="c-run">Очистить</button></div>
      <div class="ok" id="c-res" hidden></div>

      <hr>
      <h3 style="margin-top:12px">Автоочистка</h3>
      <div class="info">Работает раз в час. 0 — выключено.</div>
      <label class="field">Хранить сообщения, дней</label>
      <input type="number" id="a-days" min="0" max="3650" value="${Number(st.auto_days) || 0}">
      <label class="field">Не больше сообщений в одном чате (от 20, либо 0)</label>
      <input type="number" id="a-max" min="0" max="1000" value="${Number(st.auto_max_per_chat) || 0}">
      <label class="pick"><input type="checkbox" id="a-unread" ${st.auto_keep_unread !== false ? "checked" : ""}><span class="pname">Не удалять непрочитанные</span></label>
      <div class="actions">
        <button class="btn secondary" id="close">Закрыть</button>
        <button class="btn" id="a-save">Сохранить автоочистку</button>
      </div>
      <div class="ok" id="a-res" hidden></div>
      <div class="error" id="d-err" hidden></div>`;

    const q = s => wrap.querySelector(s);
    const err = msg => { q("#d-err").textContent = msg; q("#d-err").hidden = !msg; };
    const sync = () => {
      const scope = q("#c-scope").value;
      q("#c-chat").hidden = scope !== "chat";
      q("#c-queue-row").hidden = scope === "local";
    };
    q("#c-scope").addEventListener("change", sync);
    sync();
    q("#close").addEventListener("click", () => this._closeDialog());

    q("#c-run").addEventListener("click", async () => {
      err("");
      const scope = q("#c-scope").value;
      const days = parseInt(q("#c-days").value, 10);
      const chat_id = q("#c-chat").value;
      if (scope === "chat" && !chat_id) { err("Нет чата для очистки"); return; }
      const what = days === 0 ? "ВСЕ сообщения" : `сообщения ${q("#c-days").selectedOptions[0].textContent.toLowerCase()}`;
      const where = scope === "chat" ? `чата «${q("#c-chat").selectedOptions[0].textContent}»`
        : q("#c-scope").selectedOptions[0].textContent.toLowerCase();
      if (!window.confirm(`Удалить ${what} — ${where}? Это необратимо.`)) return;
      const payload = {
        type: "ha_messenger/cleanup", scope, older_days: days,
        keep_unread: q("#c-unread").checked,
        clear_outbox: scope !== "local" && q("#c-queue").checked,
        attachments_only: q("#c-att").checked,
      };
      if (scope === "chat") payload.chat_id = chat_id;
      try {
        const res = await this._api(payload);
        const r = q("#c-res");
        r.textContent = payload.attachments_only
          ? `Удалено вложений: ${res.files || 0}` + (res.bytes ? ` (${this._fmtBytes(res.bytes)})` : "")
          : `Удалено сообщений: ${res.removed}` + (res.queue ? `, из очереди: ${res.queue}` : "");
        r.hidden = false;
        const fresh = await this._api({ type: "ha_messenger/cleanup_info" });
        this._renderCleanupDialog(wrap, fresh);
        const r2 = q("#c-res");
        r2.textContent = r.textContent; r2.hidden = false;
        await this._loadChats();
        await this._loadMessages(true);
      } catch (e) { err(this._errText(e)); }
    });

    q("#a-save").addEventListener("click", async () => {
      err("");
      const auto_days = parseInt(q("#a-days").value || "0", 10);
      const auto_max_per_chat = parseInt(q("#a-max").value || "0", 10);
      if (!(auto_days >= 0) || !(auto_max_per_chat >= 0)) { err("Введите числа, 0 или больше"); return; }
      if (auto_max_per_chat > 0 && auto_max_per_chat < 20) { err("Лимит на чат: 0 (выкл.) или не меньше 20"); return; }
      try {
        const res = await this._api({
          type: "ha_messenger/cleanup_settings", auto_days, auto_max_per_chat,
          auto_keep_unread: q("#a-unread").checked,
        });
        const n = res.cleaned ? res.cleaned.removed : 0;
        const fresh = await this._api({ type: "ha_messenger/cleanup_info" });
        this._renderCleanupDialog(wrap, fresh);
        const r = wrap.querySelector("#a-res");
        r.textContent = "Сохранено." + (n ? ` Сразу удалено: ${n}.` : "");
        r.hidden = false;
        if (n) { await this._loadChats(); await this._loadMessages(true); }
      } catch (e) { err(this._errText(e)); }
    });
  }

  // ------------------------------------------------------------ настройки
  async _loadSettingsMeta() {
    try {
      const res = await this._api({ type: "ha_messenger/settings" });
      this._sMeta = { is_admin: !!res.is_admin, personal_visible: !!res.personal_visible };
      if (res.attach) { this._attach = res.attach; this._updateCompose(); }
    } catch (_) { this._sMeta = { is_admin: this._isAdmin(), personal_visible: false }; }
    this.$("#settings").hidden = false;   // размер значков настраивается у всех
  }

  async _openSettings(tab) {
    const wrap = this._openDialog('<h3>Настройки</h3><div class="info">Загрузка…</div>');
    wrap.querySelector(".dialog").classList.add("wide");
    try { this._st = await this._api({ type: "ha_messenger/settings" }); }
    catch (e) {
      wrap.querySelector(".dialog").innerHTML = `<h3>Настройки</h3><div class="error">${this._escape(this._errText(e))}</div>
        <div class="actions"><button class="btn secondary" id="close">Закрыть</button></div>`;
      wrap.querySelector("#close").addEventListener("click", () => this._closeDialog());
      return;
    }
    this._sWrap = wrap;
    this._sView = { name: "list" };
    this._sTest = {};
    this._sNote = "";
    this._sErr = "";
    const tabs = this._sTabs();
    this._sTab = tabs.some(t => t[0] === tab) ? tab : tabs[0][0];
    this._renderSettings();
  }

  _sTabs() {
    const st = this._st, t = [];
    if (st.is_admin) t.push(["general", "Общие"], ["servers", "Серверы"], ["notify", "Уведомления"], ["storage", "Хранилище"], ["calls", "Звонки"]);
    t.push(["personal", "Личные"]);
    if (st.is_admin) t.push(["diag", "Диагностика"]);
    return t;
  }

  _adopt(res) {
    if (res && res.admin) {
      const keep = this._st.admin && this._st.admin.attachments;
      this._st.admin = res.admin;
      if (!res.admin.attachments && keep) this._st.admin.attachments = keep;
      this._st.personal_visible = res.admin.personal_visible;
    }
  }

  _renderSettings() {
    const w = this._sWrap; if (!w || !w.isConnected) return;
    const tabs = this._sTabs();
    const body = { general: () => this._sGeneral(), servers: () => this._sServers(), notify: () => this._sNotify(), storage: () => this._sStorage(), calls: () => this._sCalls(),
                   personal: () => this._sPersonal(), diag: () => this._sDiag() }[this._sTab]();
    w.querySelector(".dialog").innerHTML = `
      <h3>Настройки</h3>
      <div class="stabs">${tabs.map(([id, n]) => `<button class="stab ${id === this._sTab ? "active" : ""}" data-stab="${id}">${n}</button>`).join("")}</div>
      <div id="sbody">${body}</div>
      <div class="ok" id="s-note" ${this._sNote ? "" : "hidden"}>${this._escape(this._sNote)}</div>
      <div class="error" id="s-err" ${this._sErr ? "" : "hidden"}>${this._escape(this._sErr)}</div>
      <div class="actions"><button class="btn secondary" id="s-close">Закрыть</button></div>`;
    const d = w.querySelector(".dialog");
    d.querySelector("#s-close").addEventListener("click", () => this._closeDialog());
    d.querySelectorAll("[data-stab]").forEach(b => b.addEventListener("click", () => {
      this._sTab = b.dataset.stab; this._sView = { name: "list" }; this._sNote = ""; this._sErr = ""; this._renderSettings();
    }));
    this._sBind(d);
  }

  _sSay(note, err) { this._sNote = note || ""; this._sErr = err || ""; }
  _sFail(e) { this._sSay("", this._errText(e)); this._renderSettings(); }

  _chk(id, label, checked, hint) {
    return `<label class="pick"><input type="checkbox" id="${id}" ${checked ? "checked" : ""}><span class="pname">${label}${hint ? `<div class="hint">${hint}</div>` : ""}</span></label>`;
  }

  // --- Звонки
  _sCalls() {
    const c = (this._st.admin && this._st.admin.calls) || {};
    const e = v => this._escape(v || "");
    return `${this._chk("c-enabled", "Разрешить звонки", c.enabled !== false, "Голосовые звонки один на один внутри этого сервера.")}
      <label class="field">STUN-сервер</label>
      <input type="text" id="c-stun" value="${e(c.stun_url)}" placeholder="stun:stun.l.google.com:19302">
      <label class="field">TURN-сервер</label>
      <input type="text" id="c-turn" value="${e(c.turn_url)}" placeholder="turn:ВАШ_IP:3478">
      <label class="field">Секрет TURN (static-auth-secret)</label>
      <input type="password" id="c-secret" autocomplete="new-password" placeholder="${c.turn_secret_set ? "задан — оставьте пустым, чтобы не менять" : "не задан"}">
      <div class="hint">STUN нужен всегда (публичный подойдёт). TURN нужен, когда прямое соединение невозможно (мобильные сети, строгий NAT); секрет общий с настройкой coturn (use-auth-secret), телефонам выдаются временные логины. Адреса можно перечислять через пробел.</div>
      <div class="actions"><button class="btn secondary" id="c-clear" ${c.turn_secret_set ? "" : "disabled"}>Удалить секрет</button><button class="btn" id="c-save">Сохранить</button></div>`;
  }

  // --- Личные
  _sPersonal() {
    const st = this._st, p = st.prefs || {};
    const cur = this._uiScale();
    const scale = `<label class="field">Размер значков и кнопок (только на этом устройстве)</label>
      <select id="p-scale">${[["auto", "Авто"], ["s", "Мелкий"], ["m", "Обычный"], ["l", "Крупный"]]
        .map(([v, n]) => `<option value="${v}" ${v === cur ? "selected" : ""}>${n}</option>`).join("")}</select>
      <div class="hint">Если на телефоне кнопки слишком крупные, выберите «Мелкий». Настройка не меняется на других устройствах.</div>`;
    if (!st.personal_visible) {
      return `${scale}<div class="info" style="margin-top:12px">Остальные личные настройки отключены администратором.</div>`;
    }
    return `${scale}<div class="info" style="margin-top:12px">Эти настройки относятся только к вашей учётной записи.</div>
      ${this._chk("p-mute", "Не присылать push-уведомления о сообщениях", p.mute_push)}
      ${this._chk("p-typing", "Не показывать другим, что я печатаю", p.hide_typing)}
      ${this._chk("p-presence", "Не показывать другим, что я в сети", p.hide_presence)}`;
  }

  // --- Общие
  _sGeneral() {
    const a = this._st.admin, g = a.general;
    return `
      ${this._chk("g-notify", "Push-уведомления", g.notify, "Отправлять уведомления в приложение HA Companion о новых сообщениях.")}
      ${this._chk("g-text", "Показывать текст сообщения в push", g.notify_include_text, "Если выключено, в уведомлении будет только «Новое сообщение».")}
      ${this._chk("g-typing", "Показывать «печатает…»", g.share_typing)}
      ${this._chk("g-presence", "Показывать «в сети / был(а) в сети»", g.share_presence)}
      ${this._chk("g-read", "Показывать «прочитано» (синие галочки)", g.read_receipts)}
      ${this._chk("g-personal", "Разрешить пользователям личные настройки", a.personal_visible, "Если выключить, раздел «Личные» скрывается, а их выбор временно не действует.")}
      <label class="field">Название этого сервера</label>
      <input type="text" id="g-name" maxlength="60" value="${this._escape(a.server.name)}" placeholder="Например, Балашиха">
      <label class="field">Идентификатор этого сервера</label>
      <input type="text" id="g-sid" maxlength="40" value="${this._escape(a.server.id)}" placeholder="например, balashiha">
      <div class="hint">Нужен для связи между серверами: латинские буквы, цифры и _. На соседнем сервере этот сервер записан под тем же идентификатором, поэтому после подключения соседей его менять не нужно.</div>
      <div class="actions"><button class="btn" id="g-save">Сохранить</button></div>`;
  }

  // --- Уведомления
  _sNotify() {
    const a = this._st.admin, tg = a.notify_targets || {};
    const rows = a.users.map(u => `<div><label class="field">${this._escape(u.name)}</label>
      <textarea class="targets" data-user="${this._escape(u.name)}" placeholder="notify.telegram_vera">${this._escape((tg[u.name] || tg[u.id] || []).join("\n"))}</textarea></div>`).join("");
    return `<div class="info">Приложение HA Companion находится автоматически. Здесь можно добавить другие каналы
      (например, Telegram): по одному сервису notify на строке.</div>${rows}
      <div class="actions"><button class="btn" id="n-save">Сохранить</button></div>`;
  }

  // --- Хранилище вложений
  _sStorage() {
    const a = this._st.admin, at = a.attachments || {};
    const free = at.free != null ? `${this._fmtBytes(at.free)} свободно из ${this._fmtBytes(at.total)}` : "место не определено";
    return `
      ${this._chk("s-enabled", "Разрешить фото, видео и голосовые сообщения", at.enabled !== false)}
      <label class="field">Папка для файлов</label>
      <input type="text" id="s-path" value="${this._escape(at.path || "")}" placeholder="${this._escape(at.default_path || "")}" style="font-family:monospace">
      <div class="hint">${at.custom_path ? "Задана вручную." : "Папка по умолчанию."} ${this._escape(free)}${at.exists === false ? " · папки пока нет, она будет создана" : ""}.
        Путь должен быть виден Home Assistant (например, /media/..., /share/... или подключённое сетевое/дополнительное хранилище).</div>
      ${this._chk("s-move", "Перенести уже загруженные файлы в новую папку", true)}
      <div class="btns" style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">
        <button class="btn small" id="s-path-apply">Применить путь</button>
        <button class="btn small secondary" id="s-path-reset">Вернуть по умолчанию</button>
      </div>
      <label class="field">Максимальный размер видео, МБ</label>
      <input type="number" id="s-video" min="1" max="500" value="${Number(at.max_video_mb) || 25}">
      <label class="field">Максимальный размер файла (любого типа), МБ</label>
      <input type="number" id="s-file" min="1" max="500" value="${Number(at.max_file_mb) || 25}">
      <label class="field">Максимальный размер видео и файлов для другого сервера, МБ</label>
      <input type="number" id="s-video-r" min="1" max="100" value="${Number(at.max_video_remote_mb) || 15}">
      <div class="hint">Лимит приёма от соседних серверов. Фото и голосовые передаются в обычных пределах (фото до 8 МБ, голос до 10 МБ). Крупное видео через интернет и прокси может не проходить.</div>
      <label class="field">Хранить вложения, дней (0 — не удалять)</label>
      <input type="number" id="s-days" min="0" max="3650" value="${Number(at.days) || 0}">
      <div class="hint">Через заданное время файлы удаляются, а текст сообщений остаётся с пометкой «вложение удалено».</div>
      <div class="kv" style="margin-top:12px"><span>Файлов</span><span>${at.files || 0}</span><span>Занято</span><span>${this._escape(this._fmtBytes(at.bytes || 0))}</span>
        <span>ffmpeg</span><span>${at.ffmpeg ? "найден: голосовые приводятся к единому формату" : "не найден: голосовые остаются в формате телефона и могут не играть на другой платформе"}</span></div>
      <div class="actions"><button class="btn secondary" id="s-clean">Очистка…</button><button class="btn" id="s-save">Сохранить</button></div>`;
  }

  // --- Диагностика
  _sDiag() {
    const d = this._st.admin.diag;
    return `<div class="kv">
        <span>Версия</span><span>${this._escape(d.version)}</span>
        <span>Размер данных</span><span>${this._escape(this._fmtBytes(d.bytes))}</span>
        <span>Сообщений</span><span>${d.messages}</span>
        <span>В очереди на отправку</span><span>${d.queue_messages} сообщ., ${d.queue_receipts} квитанций</span>
        <span>Пользователей онлайн</span><span>${d.online_clients}</span>
        <span>Активных кодов сопряжения</span><span>${d.pending_pairs}</span>
      </div>
      <div class="actions"><button class="btn secondary" id="d-clean">Очистка истории…</button></div>`;
  }

  // --- Серверы
  _peerDot(p) { const s = p.status; return `<span class="dot ${s ? (s.online ? "on" : "off") : ""}"></span>`; }

  _sServers() {
    const a = this._st.admin, v = this._sView;
    if (v.name === "edit") return this._sPeerEdit(v.peer);
    if (v.name === "pc") return this._sPairCreate();
    if (v.name === "pa") return this._sPairAccept();
    if (!a.server.id) {
      return `<div class="info">Чтобы подключать другие серверы, сначала задайте идентификатор этого сервера на вкладке «Общие».</div>`;
    }
    const cards = a.peers.map(p => {
      const t = this._sTest[p.id];
      const users = p.users === "all" ? "все пользователи" : `пользователи: ${p.users.length}`;
      const st = p.status && !p.status.online && p.status.error && !t ? `<div class="test bad">${this._escape(p.status.error)}</div>` : "";
      return `<div class="card" data-peer="${this._escape(p.id)}">
        <div class="top">${this._peerDot(p)}<b>${this._escape(p.name)}</b><span class="tag">${this._escape(p.id)}</span></div>
        <div class="hint">${this._escape(p.url)} · ${users} · ключ ••••${this._escape(p.key_tail)}</div>
        ${t ? `<div class="test ${t.ok ? "ok" : "bad"}">${this._escape(t.message)}</div>` : st}
        <div class="btns">
          <button class="btn small secondary" data-act="test">Проверить связь</button>
          <button class="btn small secondary" data-act="edit">Изменить</button>
          <button class="btn small secondary" data-act="del">Удалить</button>
        </div></div>`;
    }).join("");
    return `<div class="info">Этот сервер: <b>${this._escape(a.server.name || a.server.id)}</b> (${this._escape(a.server.id)}).</div>
      ${cards || '<div class="info" style="margin:10px 0">Соседних серверов пока нет.</div>'}
      <div class="actions">
        <button class="btn secondary" id="v-pa">Ввести код сопряжения</button>
        <button class="btn secondary" id="v-pc">Создать код сопряжения</button>
        <button class="btn" id="v-add">Добавить вручную</button>
      </div>
      <div class="hint">Быстрее всего подключить сервер кодом: на одном сервере «Создать код», на другом «Ввести код». Второй сервер подключится сам.</div>`;
  }

  _usersPick(selected) {
    const all = selected === "all";
    const set = new Set(all ? [] : (selected || []).map(x => String(x).toLowerCase()));
    const rows = this._st.admin.users.map(u =>
      `<label class="pick"><input type="checkbox" class="u-pick" value="${this._escape(u.name)}" ${set.has(u.name.toLowerCase()) ? "checked" : ""}><span class="pname">${this._escape(u.name)}</span></label>`).join("");
    return `<label class="pick"><input type="radio" name="u-mode" value="all" ${all ? "checked" : ""}><span class="pname">Все пользователи этого сервера</span></label>
      <label class="pick"><input type="radio" name="u-mode" value="list" ${all ? "" : "checked"}><span class="pname">Только выбранные</span></label>
      <div id="u-list" style="padding-left:22px">${rows}</div>`;
  }

  _sPeerEdit(peer) {
    const isNew = !peer;
    return `<h4 style="margin:0 0 6px;font-weight:500">${isNew ? "Новый сервер" : "Сервер «" + this._escape(peer.name) + "»"}</h4>
      <label class="field">Название</label>
      <input type="text" id="e-name" maxlength="60" value="${this._escape(peer ? peer.name : "")}" placeholder="Например, Анапа">
      <label class="field">Идентификатор (должен совпадать с идентификатором того сервера)</label>
      <input type="text" id="e-id" maxlength="40" value="${this._escape(peer ? peer.id : "")}" ${isNew ? "" : "disabled"} placeholder="например, anapa">
      <label class="field">Адрес</label>
      <input type="text" id="e-url" value="${this._escape(peer ? peer.url : "")}" placeholder="https://haos.example.keenetic.pro">
      <label class="field">Ключ (общий для двух серверов, от 16 символов)</label>
      <input type="text" id="e-key" autocomplete="off" placeholder="${isNew ? "" : "оставьте пустым, чтобы не менять"}" style="font-family:monospace">
      <div class="btns" style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">
        <button class="btn small secondary" id="e-gen">Сгенерировать</button>
        ${isNew ? "" : '<button class="btn small secondary" id="e-show">Показать текущий</button>'}
        <button class="btn small secondary" id="e-copy">Копировать</button>
      </div>
      <label class="field">Кто с этого сервера может переписываться</label>
      ${this._usersPick(peer ? peer.users : "all")}
      <div class="actions"><button class="btn secondary" id="e-cancel">Отмена</button><button class="btn" id="e-save">Сохранить</button></div>`;
  }

  _sPairCreate() {
    const v = this._sView;
    if (!v.code) {
      return `<h4 style="margin:0 0 6px;font-weight:500">Создать код сопряжения</h4>
        <div class="info">Адрес ЭТОГО сервера, по которому до него достучится второй сервер:</div>
        <input type="text" id="pc-url" value="${this._escape(v.url || window.location.origin)}">
        <div class="actions"><button class="btn secondary" id="pc-cancel">Назад</button><button class="btn" id="pc-make">Создать код</button></div>`;
    }
    return `<h4 style="margin:0 0 6px;font-weight:500">Код сопряжения</h4>
      <div class="info">Откройте на втором сервере: Настройки → Серверы → «Ввести код сопряжения» и вставьте этот код.
      Код действует 15 минут, работает один раз и содержит ключ — передавайте его только по защищённому каналу.</div>
      <textarea class="code" id="pc-code" readonly>${this._escape(v.code)}</textarea>
      <div class="actions"><button class="btn secondary" id="pc-copy">Копировать</button><button class="btn danger" id="pc-revoke">Отменить код</button></div>`;
  }

  _sPairAccept() {
    const v = this._sView;
    return `<h4 style="margin:0 0 6px;font-weight:500">Ввести код сопряжения</h4>
      <label class="field">Код с другого сервера</label>
      <textarea class="code" id="pa-code" placeholder="HAM1.…">${this._escape(v.code || "")}</textarea>
      <label class="field">Адрес ЭТОГО сервера, по которому до него достучится второй сервер</label>
      <input type="text" id="pa-url" value="${this._escape(v.url || window.location.origin)}">
      <div class="actions"><button class="btn secondary" id="pa-cancel">Назад</button><button class="btn" id="pa-go">Подключить</button></div>`;
  }

  async _copy(text, node) {
    try { await navigator.clipboard.writeText(text); return true; } catch (_) {}
    try { if (node) { node.select(); return document.execCommand("copy"); } } catch (_) {}
    return false;
  }

  _sNoteNow(d, text) { const n = d.querySelector("#s-note"); n.textContent = text; n.hidden = !text; }

  _sBind(d) {
    const q = s => d.querySelector(s);
    const on = (s, fn) => { const el = q(s); if (el) el.addEventListener("click", fn); };
    // личные: сохраняется сразу при переключении
    const pref = () => ({ mute_push: q("#p-mute").checked, hide_typing: q("#p-typing").checked, hide_presence: q("#p-presence").checked });
    const sc = q("#p-scale");
    if (sc) sc.addEventListener("change", () => { this._setUiScale(sc.value); this._sNoteNow(d, "Сохранено"); });
    ["#p-mute", "#p-typing", "#p-presence"].forEach(sel => { const el = q(sel); if (el) el.addEventListener("change", async () => {
      try { const r = await this._api({ type: "ha_messenger/prefs_set", ...pref() }); this._st.prefs = r.prefs; this._sNoteNow(d, "Сохранено"); }
      catch (e) { this._sNoteNow(d, ""); const er = q("#s-err"); er.textContent = this._errText(e); er.hidden = false; }
    }); });
    // общие
    on("#g-save", async () => {
      try {
        const res = await this._api({ type: "ha_messenger/settings_save",
          notify: q("#g-notify").checked, notify_include_text: q("#g-text").checked, share_typing: q("#g-typing").checked,
          share_presence: q("#g-presence").checked, read_receipts: q("#g-read").checked, personal_visible: q("#g-personal").checked,
          server_name: q("#g-name").value, server_id: q("#g-sid").value.trim() });
        this._adopt(res);
        this._sMeta = { is_admin: true, personal_visible: this._st.personal_visible };
        this._sSay("Сохранено"); this._renderSettings();
      } catch (e) { this._sFail(e); }
    });
    // уведомления
    on("#n-save", async () => {
      const targets = {};
      d.querySelectorAll("textarea.targets").forEach(t => {
        const lines = t.value.split("\n").map(x => x.trim()).filter(Boolean);
        if (lines.length) targets[t.dataset.user] = lines;
      });
      try { this._adopt(await this._api({ type: "ha_messenger/settings_save", notify_targets: targets })); this._sSay("Сохранено"); this._renderSettings(); }
      catch (e) { this._sFail(e); }
    });
    // хранилище
    const saveCalls = async extra => {
      try {
        const body = { type: "ha_messenger/settings_save", calls_enabled: q("#c-enabled").checked,
          stun_url: q("#c-stun").value, turn_url: q("#c-turn").value, ...extra };
        const res = await this._api(body);
        this._adopt(res);
        const r = await this._api({ type: "ha_messenger/settings" }); if (r.admin) this._st.admin = r.admin;
        this._loadCalls();
        this._sSay("Сохранено"); this._renderSettings();
      } catch (e) { this._sFail(e); }
    };
    on("#c-save", () => { const v = q("#c-secret").value.trim(); saveCalls(v ? { turn_secret: v } : {}); });
    on("#c-clear", () => saveCalls({ turn_secret: "" }));
    on("#s-save", async () => {
      try {
        const res = await this._api({ type: "ha_messenger/settings_save", attach_enabled: q("#s-enabled").checked,
          max_video_mb: Math.max(1, parseInt(q("#s-video").value || "25", 10)), max_video_remote_mb: Math.min(100, Math.max(1, parseInt(q("#s-video-r").value || "15", 10))), max_file_mb: Math.min(500, Math.max(1, parseInt(q("#s-file").value || "25", 10))), attach_days: Math.max(0, parseInt(q("#s-days").value || "0", 10)) });
        this._adopt(res);
        const r = await this._api({ type: "ha_messenger/settings" }); if (r.admin) this._st.admin = r.admin;
        if (r.attach) { this._attach = r.attach; this._updateCompose(); }
        this._sSay("Сохранено"); this._renderSettings();
      } catch (e) { this._sFail(e); }
    });
    const applyPath = async path => {
      try {
        await this._api({ type: "ha_messenger/attach_path", path, move: q("#s-move").checked });
        const r = await this._api({ type: "ha_messenger/settings" }); if (r.admin) this._st.admin = r.admin;
        this._sSay("Папка изменена"); this._renderSettings();
      } catch (e) { this._sFail(e); }
    };
    on("#s-path-apply", () => applyPath(q("#s-path").value.trim()));
    on("#s-path-reset", () => applyPath(""));
    on("#s-clean", () => { this._closeDialog(); this._openCleanupDialog(); });
    // диагностика
    on("#d-clean", () => { this._closeDialog(); this._openCleanupDialog(); });
    // серверы: список
    on("#v-add", () => { this._sView = { name: "edit", peer: null }; this._sSay(); this._renderSettings(); });
    on("#v-pc", () => { this._sView = { name: "pc" }; this._sSay(); this._renderSettings(); });
    on("#v-pa", () => { this._sView = { name: "pa" }; this._sSay(); this._renderSettings(); });
    d.querySelectorAll(".card [data-act]").forEach(b => b.addEventListener("click", async () => {
      const id = b.closest(".card").dataset.peer, peer = this._st.admin.peers.find(p => p.id === id);
      if (b.dataset.act === "edit") { this._sView = { name: "edit", peer }; this._sSay(); this._renderSettings(); }
      else if (b.dataset.act === "del") {
        if (!window.confirm(`Удалить сервер «${peer.name}»? Переписка с ним останется в истории, но отправка прекратится.`)) return;
        try { this._adopt(await this._api({ type: "ha_messenger/peer_delete", peer_id: id })); this._sSay("Сервер удалён"); this._renderSettings(); } catch (e) { this._sFail(e); }
      } else if (b.dataset.act === "test") {
        b.disabled = true; b.textContent = "Проверяю…";
        try {
          this._sTest[id] = await this._api({ type: "ha_messenger/peer_test", peer_id: id });
          const r = await this._api({ type: "ha_messenger/settings" }); if (r.admin) this._st.admin = r.admin;
        } catch (e) { this._sTest[id] = { ok: false, message: this._errText(e) }; }
        this._sSay(); this._renderSettings();
      }
    }));
    // серверы: редактирование
    const modeSync = () => { const l = q("#u-list"), m = q("input[name=u-mode]:checked"); if (l && m) l.style.opacity = m.value === "all" ? ".4" : "1"; };
    d.querySelectorAll("input[name=u-mode]").forEach(r => r.addEventListener("change", modeSync)); modeSync();
    on("#e-cancel", () => { this._sView = { name: "list" }; this._sSay(); this._renderSettings(); });
    on("#e-gen", async () => { try { q("#e-key").value = (await this._api({ type: "ha_messenger/gen_key" })).secret; } catch (e) { this._sFail(e); } });
    on("#e-show", async () => {
      try { q("#e-key").value = (await this._api({ type: "ha_messenger/peer_key", peer_id: this._sView.peer.id })).secret; } catch (e) { this._sFail(e); }
    });
    on("#e-copy", async () => { const k = q("#e-key"); if (k.value) { await this._copy(k.value, k); this._sNoteNow(d, "Скопировано"); } });
    on("#e-save", async () => {
      const peer = this._sView.peer, mode = q("input[name=u-mode]:checked").value;
      const users = mode === "all" ? "all" : [...d.querySelectorAll(".u-pick:checked")].map(i => i.value);
      const payload = { type: "ha_messenger/peer_save", peer_id: peer ? peer.id : q("#e-id").value.trim(),
        name: q("#e-name").value, url: q("#e-url").value, users, create: !peer };
      const key = q("#e-key").value.trim(); if (key) payload.secret = key;
      try { this._adopt(await this._api(payload)); this._sView = { name: "list" }; this._sSay("Сохранено"); this._renderSettings(); } catch (e) { this._sFail(e); }
    });
    // сопряжение: создать
    on("#pc-cancel", () => { this._sView = { name: "list" }; this._renderSettings(); });
    on("#pc-make", async () => {
      try {
        const r = await this._api({ type: "ha_messenger/pair_create", url: q("#pc-url").value.trim() });
        this._sView = { name: "pc", code: r.code }; this._sSay(); this._renderSettings();
      } catch (e) { this._sFail(e); }
    });
    on("#pc-copy", async () => { const ok = await this._copy(q("#pc-code").value, q("#pc-code")); this._sNoteNow(d, ok ? "Код скопирован" : "Выделите код и скопируйте вручную"); });
    on("#pc-revoke", async () => {
      try { await this._api({ type: "ha_messenger/pair_cancel" }); this._sView = { name: "list" }; this._sSay("Код отменён"); this._renderSettings(); } catch (e) { this._sFail(e); }
    });
    // сопряжение: ввести
    on("#pa-cancel", () => { this._sView = { name: "list" }; this._sSay(); this._renderSettings(); });
    on("#pa-go", async () => {
      const code = q("#pa-code").value.trim(), url = q("#pa-url").value.trim();
      const go = async replace => {
        try {
          const r = await this._api({ type: "ha_messenger/pair_accept", code, url, replace });
          this._adopt(r); this._sView = { name: "list" }; this._sSay("Сервер подключён: " + r.peer_id); this._renderSettings();
        } catch (e) {
          if (e && e.code === "exists" && window.confirm(this._errText(e) + "\n\nЗаменить ключ?")) return go(true);
          this._sView = { name: "pa", code, url }; this._sFail(e);
        }
      };
      go(false);
    });
  }

  _openCreateDialog() {
    const others = this._otherUsers();
    const rows = others.map(([id, n]) =>
      `<label class="pick"><input type="checkbox" value="${this._escape(id)}"><span class="pname">${this._escape(n)}</span></label>`).join("");
    const wrap = this._openDialog(`
      <h3>Новая группа</h3>
      <label class="field">Название</label>
      <input type="text" id="g-name" maxlength="60" placeholder="Например, Семья">
      <label class="field">Участники</label>
      <div>${rows || '<div class="tag">Нет других пользователей</div>'}</div>
      <div class="actions">
        <button class="btn secondary" id="close">Отмена</button>
        <button class="btn" id="create">Создать</button>
      </div>
      <div class="error" id="d-err" hidden></div>`);
    const err = msg => { const e = wrap.querySelector("#d-err"); e.textContent = msg; e.hidden = !msg; };
    wrap.querySelector("#close").addEventListener("click", () => this._closeDialog());
    wrap.querySelector("#create").addEventListener("click", async () => {
      const name = wrap.querySelector("#g-name").value.trim();
      const members = [...wrap.querySelectorAll("input:checked")].map(i => i.value);
      if (!name) { err("Введите название группы"); return; }
      if (!members.length) { err("Выберите хотя бы одного участника"); return; }
      try {
        const res = await this._api({ type: "ha_messenger/create_group", name, members });
        this._closeDialog();
        await this._loadChats();
        this._selectChat(res.chat_id);
      } catch (e) { err(this._errText(e)); }
    });
    wrap.querySelector("#g-name").focus();
  }
}

customElements.define("ha-messenger-panel", HaMessengerPanel);
