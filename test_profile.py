import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import server
import verify


class TestProfile(unittest.TestCase):
    def test_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "state.json"
            credentials = server.credentials(state)
            self.assertEqual(credentials, server.credentials(state))
            config = server.server(credentials)
            uri = server.profile(credentials, "192.0.2.1", 443)
            client = verify.parse(uri)
            self.assertNotIn(credentials["private"], uri)
            inbound = config["inbounds"][0]
            outbound = client["outbounds"][0]
            target = outbound["settings"]["vnext"][0]
            self.assertEqual(target["address"], "192.0.2.1")
            self.assertEqual(target["port"], 443)
            for field in ("id", "flow"):
                self.assertEqual(inbound["settings"]["clients"][0][field], target["users"][0][field])
            tls = outbound["streamSettings"]["realitySettings"]
            reality = inbound["streamSettings"]["realitySettings"]
            self.assertIn(tls["serverName"], reality["serverNames"])
            self.assertIn(tls["shortId"], reality["shortIds"])
            self.assertEqual(tls["publicKey"], credentials["public"])
            for obj in (config, client):
                subprocess.run(["./xray", "run", "-test", "-c", "stdin:"],
                               input=json.dumps(obj), text=True, check=True,
                               stdout=subprocess.DEVNULL)
            with self.assertRaises(SystemExit):
                verify.parse(uri.replace("security=reality", "security=none"))
