"""Patch the generated Synapse and bridge configs. Runs inside the Synapse image (has PyYAML)."""
import os
import shutil
import yaml


def patch(path, change):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    change(cfg)
    with open(path, "w") as f:
        yaml.safe_dump(cfg, f, sort_keys=False)


def bridge(c):
    c["homeserver"].update(address="http://synapse:8008", domain="localhost")
    c["appservice"].update(address="http://bridge:29319", hostname="0.0.0.0", port=29319)
    c["database"].update(type="sqlite3-fk-wal", uri="file:/data/bridge.db?_txlock=immediate")
    c["bridge"]["permissions"] = {"@aarav:localhost": "admin"}
    c["encryption"]["allow"] = False  # the UI reads plain events
    c["backfill"]["enabled"] = True


def synapse(c):
    c["listeners"] = [{"port": 8008, "type": "http", "bind_addresses": ["0.0.0.0"],
                       "resources": [{"names": ["client"], "compress": False}]}]
    c["presence"] = {"enabled": False}
    c["federation_domain_whitelist"] = []
    c["trusted_key_servers"] = []
    if os.path.exists("/data/registration.yaml"):
        c["app_service_config_files"] = ["/data/registration.yaml"]


patch("/bridge/config.yaml", bridge)
if os.path.exists("/bridge/registration.yaml"):
    shutil.copy("/bridge/registration.yaml", "/data/registration.yaml")
patch("/data/homeserver.yaml", synapse)
