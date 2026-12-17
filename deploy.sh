#!/usr/bin/env bash
# Run on the VPS in a private application directory.
set -euo pipefail
umask 077
ip=$(curl -4fsS --max-time 10 --retry 2 https://api.ipify.org ||
     curl -4fsS --max-time 10 https://checkip.amazonaws.com)
python3 server.py "$ip" 443
./xray run -test -c server.json >/dev/null
echo SERVER_CONFIG_OK
# The enclosing directory is 0700. Only the server config is mounted.
chmod 644 server.json
docker compose -p vpn-vps config -q
docker compose -p vpn-vps up --force-recreate --build --wait --wait-timeout 30 xray
docker compose -p vpn-vps exec -T xray /xray run -test -c /config.json >/dev/null
echo CONTAINER_OK
