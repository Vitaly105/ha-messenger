# HA Messenger

[Русская документация](README_RU.md) · [English](#english)

**HA Messenger 1.3.1** is a custom integration for [Home Assistant](https://www.home-assistant.io/) that adds an in-dashboard messenger with direct and group chats, communication between paired Home Assistant servers, push notifications, attachments, voice messages, reactions, and voice calls between users on the same server.

> **Testing status:** The backend and inter-server communication have been checked with Home Assistant test doubles, including real request signing and validation. The frontend has been checked in a browser emulator. Version 1.3.1 has not yet been run on two live Home Assistant servers. Make a full backup before installing or upgrading, and begin with a one-way test.

## Features

- Direct and group chats.
- Messaging between paired Home Assistant servers.
- Message delivery and read receipts, online and typing indicators.
- Push notifications through Home Assistant Companion, with optional additional `notify.*` targets.
- Photo, video, voice-message, and general file attachments.
- Camera capture from the device and camera/event notifications through the `ha_messenger.send` action.
- Emoji picker and message reactions.
- Voice calls between users on the same Home Assistant server.
- Attachment storage settings and automatic history cleanup.
- Server pairing through a temporary pairing code.
- Queued inter-server delivery when a paired server is temporarily unavailable.

See [README_RU.md](README_RU.md) for the full user guide, configuration details, limits, troubleshooting, and upgrade instructions.

## What's new in 1.3.1

- Fixed chat scrolling.
- The chat area now has a constrained height, allowing the message list to scroll correctly.
- Opening a conversation now takes you to the latest messages.

## Installation

### HACS

1. Open HACS in Home Assistant.
2. Go to **Integrations**.
3. Open the menu and select **Custom repositories**.
4. Add `Vitaly105/ha-messenger` and select the **Integration** category.
5. Find **HA Messenger** and install it.
6. Restart Home Assistant.
7. Configure the integration using the [Russian user guide](README_RU.md).

### Manual installation

1. Download the ZIP archive from the [latest GitHub release](https://github.com/Vitaly105/ha-messenger/releases/latest).
2. Extract the `custom_components/ha_messenger` directory into the `custom_components` directory of your Home Assistant configuration.
3. Restart Home Assistant.
4. Configure the integration using the [Russian user guide](README_RU.md).

## Documentation

- [Русская инструкция — полное руководство пользователя](README_RU.md)
- [English overview](README.md)
- [Releases and downloads](https://github.com/Vitaly105/ha-messenger/releases)

## Important security notes

- Do not publish `/config/.storage/ha_messenger_data`. It contains messenger data and server pairing keys.
- Pairing codes contain connection credentials. Share them only through a trusted, private channel.
- Use HTTPS for camera, microphone, and browser media permissions.
- Keep Home Assistant backups before installing or upgrading.
- Do not expose Home Assistant or this integration's endpoints directly to the Internet without understanding your network and authentication setup.

## Compatibility and support

HA Messenger is a community-made custom integration, not an official Home Assistant component. Testing on live Home Assistant servers and phones is still incomplete. Make a full backup before installation or upgrade, and start with one-way communication before enabling two-way use.

Bug reports and feature requests are welcome through [GitHub Issues](https://github.com/Vitaly105/ha-messenger/issues). When reporting a problem, include:

- Home Assistant version;
- HA Messenger version;
- relevant log messages (remove personal data, tokens, URLs, and pairing keys);
- steps to reproduce the issue.

Never attach `.storage` files, backups, access tokens, pairing codes, or private user data to an issue.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).

---

## English

HA Messenger is a custom Home Assistant integration that provides an in-dashboard messenger. Version 1.3.1 includes direct and group chats, communication between paired Home Assistant servers, push notifications, photo/video/voice and general file attachments, camera and event messages, message delivery/read receipts, online and typing indicators, emoji and reactions, same-server voice calls, configurable attachment storage, history cleanup, and server pairing through a temporary code.

**Testing note:** Version 1.3.1 has not yet been run on two live Home Assistant servers. The backend and inter-server communication have been checked with test doubles, and the frontend has been checked in a browser emulator. Back up Home Assistant before upgrading and test one-way communication first.
