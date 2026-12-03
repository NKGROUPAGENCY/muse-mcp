import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from muse import GatewayError  # noqa: E402
from muse_mcp.client import MuseClient, _compact_health  # noqa: E402
from test_mcp import FakeGateway, config_for  # noqa: E402


def big_health():
    """A health payload shaped like Muse's real one: plain fields plus large nested sections."""
    return {
        "all_healthy": "HEALTHY",
        "active_turn_count": 0,
        "storage_status": "OK",
        "components": [
            {"name": "daemon", "healthy": "ALIVE", "active_state": "active", "crash_loop": "NONE", "pid": 7, "message": "x" * 200},
            {"name": "worker", "healthy": "DEAD", "active_state": "failed", "crash_loop": "NONE", "pid": 8, "message": "y" * 200},
            {"name": "sync", "healthy": "ALIVE", "active_state": "active", "crash_loop": "LOOPING", "pid": 9},
        ],
        "resources": {"cpu_usage_percent": 3.5, "memory_usage_percent": 40.0, "memory_available_percent": 60.0,
                      "disk_available_percent": 90.0, "load_factor_5m": 0.2, "oom_kill_count": 0,
                      "network_usage": {"eth0": list(range(500))}, "vm_page_in_bytes": 123},
        "core_loop": {"contracts": ["c" * 100] * 300, "latency": {"p50": 1}},
        "build": {"version": "1.2.3", "git_sha": "abc"},
    }


class CompactHealthTests(unittest.TestCase):
    def test_keeps_plain_fields_component_states_and_a_few_resources(self):
        out = _compact_health(big_health())
        self.assertEqual((out["all_healthy"], out["active_turn_count"], out["storage_status"]), ("HEALTHY", 0, "OK"))
        self.assertEqual([c["name"] for c in out["components"]], ["daemon", "worker", "sync"])
        self.assertEqual(out["components_not_alive"], ["worker", "sync"])          # dead, and crash-looping
        self.assertNotIn("message", out["components"][0])
        self.assertNotIn("pid", out["components"][0])
        self.assertEqual(out["resources"], {"cpu_usage_percent": 3.5, "memory_usage_percent": 40.0, "memory_available_percent": 60.0,
                                            "disk_available_percent": 90.0, "load_factor_5m": 0.2, "oom_kill_count": 0})
        self.assertEqual(out["omitted_sections"], ["build", "components", "core_loop", "resources"])
        self.assertIn("raw=true", out["note"])
        self.assertNotIn("core_loop", out)

    def test_is_much_smaller_than_the_payload(self):
        self.assertLess(len(json.dumps(_compact_health(big_health()))), len(json.dumps(big_health())) // 5)

    def test_does_not_change_small_or_odd_payloads(self):
        self.assertEqual(_compact_health({"status": "healthy"}), {"status": "healthy"})
        self.assertEqual(_compact_health({"error": {"code": "GATEWAY_ERROR"}}), {"error": {"code": "GATEWAY_ERROR"}})
        self.assertEqual(_compact_health("odd"), "odd")
        self.assertEqual(_compact_health(None), None)


class StatusToolTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.cookie_file = Path(self.tempdir.name) / "cookies.txt"
        self.cookie_file.write_text("hatch_sess=session\n", encoding="utf-8")

    def tearDown(self):
        self.tempdir.cleanup()

    def make_client(self, gateway):
        return MuseClient(config_loader=lambda: config_for(self.cookie_file), gateway_factory=lambda *a, **k: gateway)

    def status_gateway(self):
        return FakeGateway(responses={
            "sessions.list": {"sessions": [{"session_id": "one"}, {"session_id": "two"}]},
            "chat.unread_count": {"count": 2},
            "identity": {"name": "Muse"},
            "vm.health": big_health(),
        })

    def test_status_is_compact_by_default(self):
        result = self.make_client(self.status_gateway()).status()
        self.assertTrue(result["ok"] and result["authenticated"])
        self.assertEqual((result["session_count"], result["unread_count"]), (2, 2))
        health = result["vm"]["health"]
        self.assertEqual(health["all_healthy"], "HEALTHY")
        self.assertNotIn("core_loop", health)
        self.assertEqual(health["components_not_alive"], ["worker", "sync"])

    def test_status_raw_returns_everything(self):
        health = self.make_client(self.status_gateway()).status(raw=True)["vm"]["health"]
        self.assertIn("core_loop", health)
        self.assertEqual(len(health["components"]), 3)
        self.assertIn("message", health["components"][0])

    def test_a_health_error_is_passed_through(self):
        gateway = self.status_gateway()
        gateway.responses["vm.health"] = lambda: (_ for _ in ()).throw(GatewayError(500, "health down"))
        health = self.make_client(gateway).status()["vm"]["health"]
        self.assertIn("error", health)

    def test_the_server_tool_takes_a_raw_flag(self):
        import asyncio
        from muse_mcp import server
        tools = asyncio.run(server.mcp.list_tools())
        status = next(t for t in tools if t.name == "muse_status")
        self.assertIn("raw", status.inputSchema.get("properties", {}))


if __name__ == "__main__":
    unittest.main()
