#!/usr/bin/env python3
"""Run every few minutes by cron on the server: pushes to your phone if Instagram
disconnects or a chat reminder comes due. `--test` checks the decision logic.

Pushes go through a public service (ntfy), so they never include names or messages.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "data", "watch.json")
NOTIFY = os.path.expanduser("~/homelab/alerts/notify.sh")
USER = "@aarav:localhost"
FINE = {"CONNECTED", "CONNECTING", "BACKFILLING"}


def decide(state, logins, reminders, now_ms):
    """logins: list of bridge state names, or None if the bridge could not be asked."""
    state = dict(state)
    pushes = []
    if logins is not None:
        ok = bool(logins) and all(s in FINE for s in logins)
        state["bad"] = 0 if ok else state.get("bad", 0) + 1
        if state["bad"] >= 2 and not state.get("alerted"):  # twice in a row: not a blip
            state["alerted"] = True
            pushes.append((4, "sneaky lost Instagram",
                           "New DMs are not arriving.\n👉 Open sneaky, press ⚙ and send: login instagram"))
        elif ok and state.get("alerted"):
            state["alerted"] = False
            pushes.append((2, "sneaky is connected again", "DMs are arriving again.\n👉 Nothing to do."))

    due = {f"{room}:{at}" for room, at in reminders.items() if at <= now_ms}
    new = due - set(state.get("sent", []))
    if new:
        count = "a chat" if len(new) == 1 else f"{len(new)} chats"
        pushes.append((3, "Reply reminder", f"You wanted to reply to {count}.\n👉 Open sneaky; it is at the top."))
    state["sent"] = sorted(due)
    return state, pushes


def read(path):
    with open(os.path.join(HERE, path)) as f:
        return f.read()


def bridge_logins():
    command = ('S=$(yq .provisioning.shared_secret /data/config.yaml 2>/dev/null); '
               'curl -fsS -m 15 -H "Authorization: Bearer $S" '
               f'"http://localhost:29319/_matrix/provision/v3/whoami?user_id={USER}"')
    done = subprocess.run(["docker", "compose", "exec", "-T", "bridge", "sh", "-c", command],
                          cwd=HERE, capture_output=True, text=True, timeout=60)
    if done.returncode:
        return None  # a stopped container is already alerted by the server's own watcher
    return [(login.get("state") or {}).get("state_event") for login in json.loads(done.stdout).get("logins") or []]


def reminders():
    token = re.search(r"as_token: (\S+)", read("data/synapse/doublepuppet.yaml")).group(1)
    ip = re.search(r"TAILSCALE_IP=(\S+)", read(".env")).group(1)
    url = f"http://{ip}:8096/_matrix/client/v3/user/{USER}/account_data/sneaky.chats?user_id={USER}"
    try:
        request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token})
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response).get("remind", {})
    except urllib.error.HTTPError as error:
        if error.code == 404:  # nothing pinned, muted or reminded yet
            return {}
        raise


def main():
    try:
        with open(STATE) as f:
            state = json.load(f)
    except FileNotFoundError:
        state = {}
    new_state, pushes = decide(state, bridge_logins(), reminders(), time.time() * 1000)
    for priority, title, message in pushes:
        ip = re.search(r"TAILSCALE_IP=(\S+)", read(".env")).group(1)
        subprocess.run([NOTIFY, str(priority), "", title, message, f"http://{ip}:8096"], check=False)
    with open(STATE, "w") as f:
        json.dump(new_state, f)


def test():
    state, pushes = decide({}, ["BAD_CREDENTIALS"], {}, 0)
    assert not pushes, "one bad check is not enough"
    state, pushes = decide(state, [], {}, 0)
    assert [p[1] for p in pushes] == ["sneaky lost Instagram"]
    state, pushes = decide(state, [], {}, 0)
    assert not pushes, "alerts once"
    state, pushes = decide(state, ["CONNECTED"], {"!a": 5, "!b": 50}, 10)
    assert [p[1] for p in pushes] == ["sneaky is connected again", "Reply reminder"]
    assert not decide(state, None, {"!a": 5}, 10)[1], "a reminder is pushed once"
    print("ok")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
