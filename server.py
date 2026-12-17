"""Keep the REALITY private key on the VPS. Generate matching server and phone profiles."""
import ipaddress
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import uuid
from urllib.parse import urlencode

SNI = "www.microsoft.com"
FLOW = "xtls-rprx-vision"
PRIVATE = [
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8",
    "169.254.0.0/16", "172.16.0.0/12", "192.168.0.0/16", "224.0.0.0/3",
    "::/128", "::1/128", "fc00::/7", "fe80::/10", "ff00::/8",
]


def credentials(path):
    if path.exists():
        return json.loads(path.read_text())
    output = subprocess.check_output(["./xray", "x25519"], text=True)
    pair = dict(line.split(": ", 1) for line in output.splitlines())
    state = dict(private=pair["PrivateKey"], public=pair["Password (PublicKey)"],
                 user=str(uuid.uuid4()), sid=secrets.token_hex(8))
    with path.open("x") as f:
        json.dump(state, f)
    return state


def server(c):
    return {
        "log": {"loglevel": "error", "access": "none"},
        "inbounds": [{
            "port": 10443, "protocol": "vless",
            "settings": {"decryption": "none", "clients": [{"id": c["user"], "flow": FLOW}]},
            "streamSettings": {
                "network": "raw", "security": "reality",
                "realitySettings": {
                    "target": SNI + ":443", "serverNames": [SNI],
                    "privateKey": c["private"], "shortIds": [c["sid"]],
                },
            },
        }],
        "outbounds": [{"protocol": "freedom",
                       "streamSettings": {"sockopt": {"domainStrategy": "ForceIPv4"}},
                       "settings": {
            "firewall": [{"action": "block", "ip": PRIVATE}, {"action": "block", "port": "25"}],
        }}],
    }


def profile(c, ip, port):
    query = urlencode(dict(encryption="none", flow=FLOW, security="reality",
                           sni=SNI, fp="chrome", pbk=c["public"], sid=c["sid"],
                           type="tcp", headerType="none", spx="/"))
    return f'vless://{c["user"]}@{ip}:{port}?{query}#VPN-VPS'


if __name__ == "__main__":
    os.umask(0o077)
    address = ipaddress.IPv4Address(sys.argv[1])
    keys = credentials(Path("state.json"))
    Path("server.new").write_text(json.dumps(server(keys), indent=2))
    Path("server.new").replace("server.json")
    Path("client.uri").write_text(profile(keys, address, int(sys.argv[2])) + "\n")
