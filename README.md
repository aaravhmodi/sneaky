# sneaky

Read your Instagram DMs without sending "Seen".

```
Instagram <-> mautrix-instagram bridge <-> Synapse <-> index.html (served by nginx)
```

The bridge only forwards a public `m.read` receipt to Instagram. This app sends one
only when you press **Mark as read**. **Replying also marks the chat as seen**: the
bridge treats anything you send as having read the chat.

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
