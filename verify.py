"""Read the actual v2rayNG URI and test it from outside the VPS."""
from contextlib import contextmanager
import ipaddress
import json
from pathlib import Path
import socket
import subprocess as sp
import sys
import time
from urllib.parse import urlsplit, parse_qsl
import uuid


def parse(uri):
    u = urlsplit(uri)
    q = dict(parse_qsl(u.query, strict_parsing=True))
    if (u.scheme, q["type"], q["security"], q["encryption"], q["flow"]) != (
            "vless", "tcp", "reality", "none", "xtls-rprx-vision"):
        sys.exit("Unexpected client settings")
    addr = str(ipaddress.IPv4Address(u.hostname))
    user = {"id": str(uuid.UUID(u.username)), "flow": q["flow"], "encryption": q["encryption"]}
    return {
        "log": {"loglevel": "error"},
        "inbounds": [{"listen": "127.0.0.1", "port": 11080, "protocol": "socks"}],
        "outbounds": [{
            "protocol": "vless",
            "settings": {"vnext": [{"address": addr, "port": u.port, "users": [user]}]},
            "streamSettings": {
                "network": q["type"], "security": q["security"],
                "realitySettings": {"serverName": q["sni"], "fingerprint": q["fp"],
                                    "publicKey": q["pbk"], "shortId": q["sid"], "spiderX": q["spx"]},
            },
        }],
    }


@contextmanager
def client(cfg):
    with sp.Popen(["./xray", "run", "-c", "stdin:"], stdin=sp.PIPE,
                  stdout=sp.DEVNULL, stderr=sp.DEVNULL) as proc:
        try:
            proc.stdin.write(json.dumps(cfg).encode())
            proc.stdin.close()
            for _ in range(50):
                time.sleep(0.1)
                if proc.poll() is not None:
                    sys.exit("Client start failed")
                try:
                    socket.create_connection(("127.0.0.1", 11080), 1).close()
                    break
                except OSError:
                    pass
            else:
                sys.exit("SOCKS listener did not start")
            yield
        finally:
            proc.terminate()


def fetch(url):
    return sp.run(["curl", "--silent", "--fail", "--max-time", "15", "--noproxy", "",
                   "--proxy", "socks5h://127.0.0.1:11080", url], stdout=sp.PIPE)


def verify(cfg):
    target = cfg["outbounds"][0]["settings"]["vnext"][0]
    try:
        socket.create_connection((target["address"], target["port"]), 10).close()
    except OSError:
        sys.exit("VPS TCP port unreachable")
    print("TCP_OK", flush=True)
    with client(cfg):
        for url in ("https://api.ipify.org", "https://checkip.amazonaws.com"):
            response = fetch(url)
            if response.returncode == 0 and response.stdout.strip() == target["address"].encode():
                break
        else:
            sys.exit("HTTPS through proxy failed or exit IP differs from VPS")
        print("REALITY_HTTPS_EXIT_IP_OK", flush=True)
    target["users"][0]["id"] = str(uuid.uuid4())
    with client(cfg):
        if fetch(url).returncode == 0:
            sys.exit("Invalid UUID accepted")
    print("INVALID_UUID_REJECTED")


if __name__ == "__main__":
    verify(parse(Path(sys.argv[1]).read_text().strip()))
