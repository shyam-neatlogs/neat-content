import json
import tempfile
import unittest
from pathlib import Path

from neatcontent import tracing
from neatcontent.jobs import Job, Result


def rec(kind, ts, content, mid=None, usage=None):
    msg = {"content": content}
    if mid:
        msg.update(id=mid, model="claude-x", usage=usage or {"input_tokens": 3, "cache_read_input_tokens": 100,
                                                             "output_tokens": 7})
    return {"type": kind, "timestamp": ts, "message": msg}


class TracingTest(unittest.TestCase):
    def setUp(self):
        step = 'step --macro "Map the digest" --meso "Read the code" --micro "Find the digest route" -- grep -rn digest'
        self.records = [
            rec("user", "2026-12-18T10:00:00.000Z", "The Slack thread so far: draw it <system-reminder>me@x.com</system-reminder>"),
            rec("assistant", "2026-12-18T10:00:02.000Z", [{"type": "text", "text": "Looking."},
                {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": step}}], mid="m1"),
            rec("user", "2026-12-18T10:00:03.000Z", [{"type": "tool_result", "tool_use_id": "t1",
                "content": [{"type": "text", "text": "route.ts:12 ask a@b.co"},
                            {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBO"}}]}]),
            rec("assistant", "2026-12-18T10:00:05.000Z", [{"type": "tool_use", "id": "t2", "name": "Read",
                "input": {"file_path": "/x/out/1/plate.png"}}], mid="m2"),
            rec("user", "2026-12-18T10:00:06.000Z", [{"type": "tool_result", "tool_use_id": "t2", "is_error": True,
                "content": "no such file"}]),
        ]
        self.job = Job(channel="C1", thread="111.2", user="U1", text="draw it")

    def test_tree_names_io_and_redaction(self):
        res = Result(ok=True, reply="Here it is.", session="s1", seconds=6.0)
        t = tracing.build(self.job, res, "draw it", self.records, [], 1797566400.0)
        body = json.dumps(t)
        self.assertEqual(t["name"], "draw it")
        self.assertEqual(t["attributes"]["neatlogs.workflow_name"], "neatcontent-test")
        self.assertEqual(t["attributes"]["neatlogs.session.id"], "slack:C1:111.2")
        names = [c["name"] for c in t["children"]]
        self.assertEqual(names, ["Step 01 · Read the code", "Deliver"])
        step = t["children"][0]["children"]
        self.assertEqual([s["kind"] for s in step], ["LLM", "TOOL", "LLM", "TOOL"])
        self.assertEqual(step[1]["name"], "Find the digest route")
        self.assertIn("](data:image/png;base64,iVBO)", step[1]["output"])
        self.assertIn("Next: Find the digest route", step[0]["output"])
        self.assertIn("route.ts:12", step[2]["input"])
        self.assertIn("2 calls, 1 refused or failed", t["children"][0]["output"])
        self.assertEqual(t["input"], "draw it")
        self.assertEqual(step[3]["status"], "ERROR")
        self.assertEqual(step[0]["tokens"]["prompt"], 103)
        self.assertNotIn("system-reminder", body)
        self.assertNotIn("a@b.co", body)
        self.assertNotIn("me@x.com", body)
        for span in [t] + t["children"] + step:
            self.assertEqual(span["attributes"]["neatlogs.tags"], ["test", "neatcontent"])

    def test_debug_details_ride_along(self):
        res = Result(ok=False, reply="That run failed.", session="s1", seconds=6.0,
                     debug={"exit_code": 1, "num_turns": 4, "stderr_tail": "boom xoxb-123-abc", "folder": "/x"})
        progress = [{"id": 1, "macro": "Map the digest", "meso": "Read the code", "micro": "Find it", "event": "start"},
                    {"id": 1, "event": "done", "code": 0}]
        t = tracing.build(self.job, res, "draw it", self.records, progress, 1797566400.0)
        self.assertEqual(t["name"], "Map the digest")
        self.assertEqual(t["status"], "ERROR")
        self.assertEqual(t["metadata"]["run"]["num_turns"], 4)
        self.assertNotIn("stderr_tail", t["metadata"]["run"])
        self.assertEqual(t["metadata"]["plan"], [{"meso": "Read the code", "micro": "Find it", "event": "done", "code": 0}])
        self.assertIn("boom", t["logs"][0]["message"])
        self.assertNotIn("xoxb-123", json.dumps(t))
        tool = t["children"][0]["children"][1]
        self.assertEqual(tool["metadata"]["meso"], "Read the code")
        self.assertEqual(tool["metadata"]["tool_use_id"], "t1")
        self.assertEqual(t["children"][0]["children"][0]["metadata"]["message_id"], "m1")

    def test_records_since_skips_meta_sidechain_and_old(self):
        rows = [{"type": "user", "timestamp": "2026-12-18T09:00:00Z"},
                {"type": "user", "timestamp": "2026-12-18T10:00:01Z", "isMeta": True},
                {"type": "assistant", "timestamp": "2026-12-18T10:00:02Z", "isSidechain": True},
                {"type": "api-request-blob", "timestamp": "2026-12-18T10:00:03Z"},
                {"type": "assistant", "timestamp": "2026-12-18T10:00:04Z"}]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            fh.write("\n".join(json.dumps(r) for r in rows))
        got = tracing.records_since(Path(fh.name), "2026-12-18T10:00:00Z")
        self.assertEqual([r["timestamp"] for r in got], ["2026-12-18T10:00:04Z"])


if __name__ == "__main__":
    unittest.main()
