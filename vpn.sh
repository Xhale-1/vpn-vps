#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
compose=(docker compose -p vpn-vps -f compose.yml)
case "${1:-status}" in
  status)
    echo "VLESS + REALITY | tcp | vpn-vps"
    "${compose[@]}" ps -a xray
    ;;
  profile) cat client.uri ;;
  qr)
    command -v qrencode >/dev/null || { echo "Install qrencode or use: bash vpn.sh profile" >&2; exit 1; }
    qrencode -t ANSIUTF8 < client.uri
    ;;
  logs) "${compose[@]}" logs --tail 60 xray ;;
  *) echo "Usage: bash vpn.sh [status|profile|qr|logs]" >&2; exit 2 ;;
esac
