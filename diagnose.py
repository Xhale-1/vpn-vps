"""Probe the deployed profile without printing client credentials or browsing history."""
from pathlib import Path
import socket
import subprocess
import sys
import verify


def diagnose(cfg):
    target = cfg["outbounds"][0]["settings"]["vnext"][0]
    try:
        socket.create_connection((target["address"], target["port"]), 8).close()
    except OSError as exc:
        sys.exit(f"TCP connection failed ({type(exc).__name__})")
    print("TCP_OK")
    failures = 0
    with verify.client(cfg):
        for proxy, url in [
            ("socks5h", "https://api.ipify.org/"),
            ("socks5h", "https://www.gstatic.com/generate_204"),
            ("socks5h", "https://www.google.com/generate_204"),
            ("socks5", "https://www.google.com/generate_204"),
            ("socks5h", "https://www.google.com/"),
            ("socks5h", "https://example.com/"),
            ("socks5h", "https://1.1.1.1/cdn-cgi/trace"),
        ]:
            result = subprocess.run([
                "curl", "--max-time", "12", "--silent", "--noproxy", "",
                "--proxy", f"{proxy}://127.0.0.1:11080", "-w", "\n%{http_code}", url,
            ], capture_output=True)
            data, _, status = result.stdout.rpartition(b"\n")
            ok = result.returncode == 0 and status[:1] in (b"2", b"3")
            if "ipify" in url:
                ok = ok and data.strip() == target["address"].encode()
                print("Exit IP matches:", ok)
            if "generate_204" in url:
                ok = ok and status == b"204"
            resolution = "remote DNS" if proxy == "socks5h" else "local DNS"
            print(url, resolution, "HTTP", status.decode(), "curl", result.returncode,
                  "bytes", len(data), "OK" if ok else "FAIL")
            failures += int(not ok)
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(diagnose(verify.parse(Path(sys.argv[1]).read_text().strip())))
