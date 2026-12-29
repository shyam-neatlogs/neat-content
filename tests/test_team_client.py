import unittest


class ClientTests(unittest.TestCase):
    def test_only_tls_or_loopback(self):
        from scripts.team_client import config

        for addr in [
            "http://team.example/mcp",
            "https://team.example/mcp?token=123",
            "https://foo@team.example/mcp",
            "http://127.0.0.1.example/mcp",
            "file:///mcp",
        ]:
            with self.assertRaises(ValueError):
                config(addr)
        for addr in ["http://127.0.0.1:8765/mcp", "https://team.example/mcp"]:
            server = config(addr)["mcpServers"]["neat-content"]
            self.assertEqual(server["url"], addr)
            self.assertEqual(server["headers"]["Authorization"], "Bearer ${NEAT_CONTENT_TOKEN}")

    def test_private_preflight_rejects_wrong_owner_and_revocation(self):
        import os
        import tempfile
        import threading
        from pathlib import Path
        from unittest.mock import patch

        from neatcontent import app, mcp
        from scripts.team_client import verify
        from tests.test_bot import FakeSlack

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(os.environ, NEATCONTENT_ENGINE="1", NEATCONTENT_ALLOWED_USERS="U1,U2"),
        ):
            api = mcp.Api(app.Bot(FakeSlack(), Path(tmp)))
            server = mcp.serve(api, 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            url = f"http://127.0.0.1:{server.server_port}/mcp"
            token = api.new_token("U1")
            verify(url, token, "U1")
            with self.assertRaises(ValueError):
                verify(url, token, "U2")
            api.revoke("U1")
            with self.assertRaises(ValueError):
                verify(url, token, "U1")
