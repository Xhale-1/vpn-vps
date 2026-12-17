#!/usr/bin/env bash
set -euo pipefail
curl -fsSL --retry 3 --max-time 120 -o xray.zip \
  https://github.com/XTLS/Xray-core/releases/download/v26.11.9/Xray-linux-64.zip
echo 'b651f7e1d9966ee2c1b1ee1bf8b52c72771824d3065dce96bbc8bcc19ed95f82  xray.zip' | sha256sum -c -
unzip -o xray.zip xray
chmod 755 xray
./xray version
