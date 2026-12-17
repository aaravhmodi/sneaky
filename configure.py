"""Patch the generated Synapse and bridge configs. Runs inside the Synapse image (has PyYAML)."""
import os
import secrets
import shutil
import yaml


def patch(path, change):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    change(cfg)
    with open(path, "w") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)


PUPPET = "/data/doublepuppet.yaml"
if not os.path.exists(PUPPET):
    with open(PUPPET, "w") as f:
        yaml.safe_dump({"id": "doublepuppet", "url": None, "as_token": secrets.token_hex(32),
                        "hs_token": secrets.token_hex(32), "sender_localpart": secrets.token_hex(16),
                        "rate_limited": False,
                        "namespaces": {"users": [{"regex": "@.*:localhost", "exclusive": False}]}}, f)
with open(PUPPET) as f:
    puppet_token = yaml.safe_load(f)["as_token"]


def bridge(c):
    # lets the bridge act as you: messages sent from your phone show as yours, and reads sync back
    c["double_puppet"]["secrets"] = {"localhost": "as_token:" + puppet_token}
    c["homeserver"].update(address="http://synapse:8008", domain="localhost")
    c["appservice"].update(address="http://bridge:29319", hostname="0.0.0.0", port=29319)
    c["database"].update(type="sqlite3-fk-wal", uri="file:/data/bridge.db?_txlock=immediate")  # replaced below when Postgres is set
    c["bridge"]["permissions"] = {"@aarav:localhost": "admin"}
    c["encryption"]["allow"] = False  # the UI reads plain events
    c["backfill"]["enabled"] = True
    if os.environ.get("BRIDGE_DB_PASSWORD"):
        c["database"].update(type="postgres", uri=f"postgres://mautrix:{os.environ['BRIDGE_DB_PASSWORD']}@postgres/mautrix_instagram?sslmode=disable")
    c["network"]["disable_xma_backfill"] = False  # fetch reel and post video when importing history too


def synapse(c):
    if os.environ.get("SYNAPSE_DB_PASSWORD"):  # Postgres from ~/homelab; without it Synapse keeps SQLite
        c["database"] = {"name": "psycopg2", "args": {"user": "synapse", "password": os.environ["SYNAPSE_DB_PASSWORD"],
                         "database": "synapse", "host": "postgres", "cp_min": 2, "cp_max": 5}}
    c["listeners"] = [{"port": 8008, "type": "http", "bind_addresses": ["0.0.0.0"],
                       "resources": [{"names": ["client"], "compress": False}]}]
    c["presence"] = {"enabled": False}
    c["federation_domain_whitelist"] = []
    c["trusted_key_servers"] = []
    files = ["/data/registration.yaml", PUPPET]
    c["app_service_config_files"] = [f for f in files if os.path.exists(f)]


patch("/bridge/config.yaml", bridge)
if os.path.exists("/bridge/registration.yaml"):
    shutil.copy("/bridge/registration.yaml", "/data/registration.yaml")
patch("/data/homeserver.yaml", synapse)
