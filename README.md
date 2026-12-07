# HA Messenger

[Русская версия](README_RU.md) · [English overview below](#english)

**HA Messenger** is a custom integration for [Home Assistant](https://www.home-assistant.io/) that adds an in-dashboard messenger with direct and group chats, push notifications, attachments, voice messages, reactions, and communication between paired Home Assistant servers.

> **Version:** 1.0.3  
> **Important:** This is a custom integration. The backend and communication between servers have been tested on real Home Assistant servers, including actual signature and request validation through the web interface. Testing has been performed only on Android phones; Apple devices have not been tested. Back up your Home Assistant installation and begin with a one-way test (see below).

## Features

- Direct and group chats.
- Communication between paired Home Assistant servers.
- Message delivery/read status and typing/online indicators.
- Push notifications and optional additional `notify.*` targets.
- Emoji picker and message reactions.
- Photo, video, and voice-message attachments.
- Take a photo directly from the device camera (HTTPS and camera permission required).
- Camera/event notifications through the `ha_messenger.send` action.
- Attachment storage management and history cleanup.
- Server pairing using a temporary pairing code.

Feature availability and limits are described in the Russian user guide.

## Repository status

**The Russian user guide is now published.** The complete integration source package has not yet been committed, so the repository is not ready for installation. The installation sections below describe the intended setup only.

## Intended installation

### HACS

1. Open HACS in Home Assistant.
2. Open **Integrations**.
3. Open the menu and choose **Custom repositories**.
4. Add `Vitaly105/ha-messenger` and select category **Integration**.
5. Find **HA Messenger** in HACS and install it.
6. Restart Home Assistant.
7. Configure the integration following the user guide.

### Manual installation

1. Copy the `custom_components/ha_messenger` directory into the `custom_components` directory of your Home Assistant configuration.
2. Restart Home Assistant.
3. Configure the integration following the user guide.

## Documentation

- [Русская инструкция](README_RU.md) — полное руководство пользователя для версии 1.0.3.
- [English overview](README.md)

## Important security notes

- Do not publish the contents of `/config/.storage/ha_messenger_data`. It stores messenger data and server pairing keys.
- Pairing codes contain connection credentials. Share them only through a trusted, private channel.
- Use HTTPS for camera, microphone, and browser media permissions.
- Keep Home Assistant backups before upgrading or testing.
- Do not expose Home Assistant or this integration's endpoints directly to the Internet without understanding your network and authentication setup.

## Compatibility and testing

This project is a custom integration and is not an official Home Assistant component. The 1.0.3 release notes explicitly list several items that were not validated on live installations, including real phone camera/microphone permissions and larger video uploads through reverse proxies. Test first with a small photo and a non-critical test account.

## Contributing and support

Bug reports and feature requests are welcome through [GitHub Issues](https://github.com/Vitaly105/ha-messenger/issues). When reporting a problem, include:

- Home Assistant version;
- HA Messenger version;
- relevant log messages (remove personal data, tokens, URLs and pairing keys);
- steps to reproduce the issue.

Never attach `.storage` files, backups, access tokens, pairing codes, or private user data to an issue.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).

---

## English

HA Messenger is a custom Home Assistant integration that provides an in-dashboard messenger. It supports direct and group conversations, paired-server messaging, notifications, media attachments, voice messages, emoji reactions, camera event messages, and configurable storage/history cleanup.

**Important:** Version 1.0.3 documentation says that the backend and inter-server exchange were tested with Home Assistant stubs and request-signature checks, and the frontend was tested in a browser emulator. The package had not been tested on two live Home Assistant servers. Always make a backup and test carefully.
