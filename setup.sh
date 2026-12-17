#!/bin/sh
# Run on the server. Safe to run again: it keeps the existing password, keys and data.
set -eu
cd "$(dirname "$0")"
umask 077
[ -f .env ] || printf 'TAILSCALE_IP=%s\nPASSWORD=%s\n' "$(tailscale ip -4)" "$(openssl rand -hex 12)" > .env
mkdir -p data/synapse data/bridge
set -a; . ./.env; set +a   # DB passwords (when Postgres is used) reach configure.py below

[ -f data/synapse/homeserver.yaml ] ||
  docker compose run --rm -e SYNAPSE_SERVER_NAME=localhost -e SYNAPSE_REPORT_STATS=no synapse generate
# first bridge run writes an example config and exits
[ -f data/bridge/config.yaml ] || docker compose run --rm -T --no-deps bridge || true

configure() {
  # the bridge writes its files as root; hand them to the user who patches them
  docker compose run --rm -T --no-deps --entrypoint chown bridge -R 1000:1000 /data
  docker compose run --rm -T --no-deps --user 1000:1000 -e SYNAPSE_DB_PASSWORD -e BRIDGE_DB_PASSWORD -v "$PWD/data/bridge:/bridge" \
    -v "$PWD/configure.py:/configure.py:ro" --entrypoint python synapse /configure.py
}
configure
# second bridge run writes registration.yaml and exits
[ -f data/bridge/registration.yaml ] || docker compose run --rm -T --no-deps bridge || true
configure

docker compose up -d --force-recreate   # configs may have changed
until docker compose exec -T synapse curl -fs http://localhost:8008/health >/dev/null; do sleep 2; done
. ./.env
docker compose exec -T synapse register_new_matrix_user -u aarav -p "$PASSWORD" --no-admin \
  --exists-ok -c /data/homeserver.yaml http://localhost:8008
docker compose ps
