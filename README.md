# sneaky

Read your Instagram DMs without sending "Seen".

```
Instagram <-> mautrix-instagram bridge <-> Synapse <-> index.html (served by nginx)
```

The bridge only forwards a public `m.read` receipt to Instagram. This app behaves in two ways:

- **Incognito on (default):** no receipt and no typing indicator. A receipt goes out
  only when you press **Mark as read**.
- **Incognito off:** a normal DM app. Opening a chat marks it seen.

In both modes, **replying, reacting, editing or unsending marks the chat as seen**: the
bridge treats anything you send as having read the chat.

It also does photos, video and files, replies, reactions, edit, unsend and new chats.
Not supported: voice recording, calls, stories, message requests and notifications.

The look is text only. Double-tap a message to ❤️ it, or tap once for more reactions.
On a phone, install Tailscale, open the address and choose *Add to Home Screen*. The app
stays logged in until you press **log out**.

**⋯** in a chat pins or mutes it (in this app only) or sets a reminder for tonight or tomorrow.
Search covers chat names and message text. Unsent text is kept as a draft on that device.

`watch.py` pushes a phone alert through `~/homelab/alerts/notify.sh` if Instagram
disconnects or a reminder is due. Run it from cron:
`*/5 * * * * /usr/bin/python3 ~/projects/sneaky/watch.py`

Check the incognito rule with `node test.mjs`.

## Run it

On a server with Docker and Tailscale:

```sh
sh setup.sh
```

The UI is then on port 8096 of the server's Tailscale address. It is not exposed
anywhere else. Log in as `aarav` with the password in `.env`.

Press **Bridge bot**, send `login instagram`, and paste the cookies it asks for.

## Warnings

- The bridge uses Instagram's unofficial API. That is against Instagram's terms and
  the account can be challenged or banned.
- `data/` holds your messages and Instagram session unencrypted. Never commit it.
- Opening a chat in the official Instagram app still marks it seen.

## Data

Synapse and the bridge keep their data in the shared Postgres from `~/homelab` (databases `synapse` and
`mautrix_instagram`, roles `synapse` and `mautrix`, reached as `postgres` over the `homelab_default` network).
Their passwords are `SYNAPSE_DB_PASSWORD` and `BRIDGE_DB_PASSWORD` in the server's `.env`. Uploaded photos and
videos still live as files in `data/synapse/media_store`. Pins, mutes, reminders and focus sessions are Matrix
account data, so they are in Postgres too. The old SQLite files were left in place, unused, and copied to
`~/backups/` before the move.
