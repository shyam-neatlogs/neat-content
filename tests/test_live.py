"""Live progress: it moves as things finish, never looks stuck, and shows only what people should see."""
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from neatcontent import filmkit, hear, live


class Client:
    def __init__(self):
        self.posts, self.edits = [], []

    def chat_postMessage(self, **kw):
        self.posts.append(kw)
        return {"ts": "1.1"}

    def chat_update(self, **kw):
        self.edits.append(kw)


def text(blocks):
    return "\n".join(b["text"]["text"] if "text" in b else b["elements"][0]["text"] for b in blocks)


def delta(tool, given, cut=7):
    """A tool call as it arrives: in small pieces."""
    raw = json.dumps(given)
    yield {"type": "stream_event", "event": {"type": "content_block_start", "index": 1, "content_block": {"type": "tool_use", "name": tool}}}
    for i in range(0, len(raw), cut):
        yield {"type": "stream_event", "event": {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": raw[i:i + cut]}}}
    yield {"type": "stream_event", "event": {"type": "content_block_stop", "index": 1}}


class Live(unittest.TestCase):
    def test_a_step_with_nothing_to_do_is_not_ticked_off_and_nothing_is_folded(self):
        watch = live.Message(Client(), "C", "1", "Making", filmkit.STEPS, every=60)
        for n in range(6):  # a film of real screens: nobody drawn, nobody speaks
            watch.step(n)
        shown = watch.blocks()
        self.assertNotIn("Voices", text(shown))
        self.assertNotIn("Characters", text(shown))
        self.assertIn("Editor", text(shown))
        self.assertTrue(shown[0]["expand"])
        watch.log("Judge: sent back " + "one long reason " * 30)
        self.assertTrue(text(watch.blocks()).endswith("reason…") or text(watch.blocks()).endswith("long…") or text(watch.blocks()).endswith("one…"))
        watch.finish("done")

    def test_a_later_shot_counts_while_the_first_is_still_drawn(self):
        client = Client()
        watch = live.Message(client, "C", "1", "Drawing", ["Pictures"], every=60)
        watch.step(0)
        hold, second = threading.Event(), threading.Event()

        def work(i):
            filmkit.SENDING.tell()  # what call() does when a request really goes out
            if i == 0:
                hold.wait(5)
            else:
                second.set()
            return i

        run = threading.Thread(target=lambda: filmkit.gather(work, [0, 1], watch, lambda i: f"{i} s  shot", "a model"))
        run.start()
        second.wait(5)
        for _ in range(200):
            if "1 of 2" in text(watch.blocks()):
                break
            threading.Event().wait(0.01)
        seen = text(watch.blocks())
        hold.set()
        run.join(5)
        self.assertIn("1 of 2", seen)
        self.assertIn("so far", seen)
        self.assertIn("sent to a model", seen)
        watch.finish("Drawn")
        self.assertIn("Drawn", text(client.edits[-1]["blocks"]))
        self.assertNotIn("sent to a model", text(client.edits[-1]["blocks"]))

    def test_what_was_there_already_is_never_said_to_be_sent(self):
        client = Client()
        watch = live.Message(client, "C", "1", "Fixing", ["Pictures", "Sounds"], every=60)
        watch.step(0)
        self.assertEqual(filmkit.gather(lambda i: i, [1, 2], watch, lambda i: f"{i} s  shot", "a model", had={0: 9}), {0: 9, 1: 1, 2: 2})
        watch.step(1)
        seen = text(watch.blocks())
        self.assertNotIn("sent to", seen)
        self.assertIn("Pictures   _kept from before_", seen)

    def test_it_redraws_by_itself_and_stops_when_it_is_over(self):
        client = Client()
        watch = live.Message(client, "C", "1", "Drawing", ["Pictures"], every=0.01)
        watch.step(0)
        for _ in range(200):
            if len(client.edits) >= 3:
                break
            threading.Event().wait(0.01)
        self.assertGreaterEqual(len(client.edits), 3)
        watch.finish()
        self.assertFalse(watch.thread_.is_alive())

    def test_a_restart_goes_on_in_the_same_message_and_a_stop_shows_where(self):
        keep = Path(tempfile.mkdtemp()) / "progress"
        first = live.Message(Client(), "C", "1", "Making", ["Pictures", "Voices"], every=60, keep=keep)
        first.step(0)
        client = Client()
        again = live.Message(client, "C", "1", "Making", ["Pictures", "Voices"], every=60, keep=keep)
        again.step(0)
        self.assertEqual((client.posts, client.edits[0]["ts"]), ([], "1.1"))
        self.assertIn("Carrying on", text(again.blocks()))
        again.finish()
        self.assertIn(live.ICON[live.FAILED] + " Pictures", text(again.blocks()))
        self.assertFalse(keep.exists())
        first.over.set()

    def test_a_long_film_fits_and_markup_in_a_plan_is_harmless(self):
        watch = live.Message(Client(), "C", "1", "Making <!channel>", ["Pictures"], every=60)
        watch.step(0)
        for i in range(24):
            watch.part(i, "x" * 300, live.NOW)
        blocks = watch.blocks()
        self.assertTrue(all(len(b["text"]["text"]) <= 3000 for b in blocks if "text" in b))
        self.assertNotIn("<!channel>", text(blocks))
        watch.finish()

    def test_a_part_that_fails_twice_is_marked_and_the_rest_goes_on(self):
        watch = live.Message(Client(), "C", "1", "Drawing", ["Pictures"], every=60)
        watch.step(0)
        with mock.patch.object(filmkit.time, "sleep"), mock.patch.object(filmkit.log, "warning"):
            out = filmkit.gather(lambda i: 1 / i, [0, 1], watch, lambda i: f"{i} s  shot", "a model")
        self.assertEqual(out, {0: None, 1: 1.0})
        self.assertIn("did not work", text(watch.blocks()))
        watch.finish()


class Hear(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "p.jsonl"

    def said(self):
        rows = [json.loads(l) for l in self.path.read_text().splitlines()] if self.path.exists() else []
        return [r["micro"] for r in rows if r["event"] == "start"]

    def test_a_film_plan_shows_shot_by_shot_while_it_is_written(self):
        ear = hear.Ear(self.path, film=True)
        plan = json.dumps({"title": "T", "shots": [{"tell": 'Kabir says "hi" \u2013 twice.'}, {"tell": "Tara sips."}]}, indent=1)
        steps = list(delta("Write", {"file_path": "/x/out/1/film.json", "content": plan}))
        for e in steps[:len(steps) * 3 // 4]:
            ear.hear(e)
        self.assertEqual(self.said(), ['Shot 1: Kabir says "hi" \u2013 twice.'])
        for e in steps[len(steps) * 3 // 4:]:
            ear.hear(e)
        self.assertEqual(self.said()[1:], ["Shot 2: Tara sips."])

    def test_an_untagged_reply_shows_nothing_until_it_writes(self):
        ear = hear.Ear(self.path, quiet=True)
        for e in delta("Read", {"file_path": "/pack/x.md"}):
            ear.hear(e)
        self.assertEqual(self.said(), [])
        for e in delta("Write", {"file_path": "/x/work/x.md", "content": "Secret draft words"}):
            ear.hear(e)
        self.assertEqual(self.said(), ["Write it out"])
        self.assertNotIn("Secret", self.path.read_text())

    def fake(self, body):
        path = Path(self.dir.name) / "claude"
        path.write_text(f"#!{sys.executable}\nimport json,sys,time\n{body}\n")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return [str(path), "-p", "x", "--output-format", "json", "--more"]

    def test_the_result_comes_back_even_when_lines_follow_it(self):
        cmd = self.fake('assert "stream-json" in sys.argv and "--more" in sys.argv\nprint("warning, not json")\n'
                        'print(json.dumps({"a": 1, "type": "result", "result": "Done"}))\nprint(json.dumps({"type": "system"}))\nsys.exit(3)')
        proc = hear.run(cmd, hear.Ear(self.path), Path(self.dir.name), dict(os.environ), 20)
        self.assertEqual((json.loads(proc.stdout)["result"], proc.returncode), ("Done", 3))

    def test_a_run_that_takes_too_long_is_stopped(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            hear.run(self.fake("import subprocess; subprocess.Popen(['sleep', '30'])\ntime.sleep(30)"), hear.Ear(self.path), Path(self.dir.name), dict(os.environ), 1)


if __name__ == "__main__":
    unittest.main()
