import contextlib, io, json, os, sys, tempfile, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reel

ITEMS = [
    {"id": "b", "type": "video", "day": "2026-01-02", "t": 20, "rel": "b.mp4"},
    {"id": "a", "type": "video", "day": "2026-01-02", "t": 10, "rel": "a.mp4"},
    {"id": "p", "type": "photo", "day": "2026-01-02", "t": 15, "rel": "p.jpg"},
    {"id": "x", "type": "video", "day": "2026-01-02", "t": 5, "rel": "hidden.mp4"},
    {"id": "y", "type": "video", "day": "2026-01-03", "t": 30, "rel": "next-day.mp4"},
]


class Rules(unittest.TestCase):
    def test_numbers_by_time_within_dates_without_archived(self):
        got = reel.number_items(ITEMS, "2026-01-02", "2026-01-02", {"hidden.mp4"})
        self.assertEqual({k: v["id"] for k, v in got.items()}, {"V0": "a", "V1": "b", "P0": "p"})

    def test_timeline(self):
        marks, length = reel.timeline([{"d": 2.5}, {"d": 1.5}])
        self.assertEqual(([t for t, _ in marks], length), ([0, 2.5], 4))

    def test_off_beat(self):
        self.assertEqual(reel.off_beat([{"shot": "V1", "d": 1.5}, {"shot": "V2", "d": 1.3}]), ["V2"])

    def test_reads_trip_js(self):
        self.assertEqual(reel.parse_trip_js('window.TRIP = {"items": []};'), {"items": []})

    def test_finds_audio_in_lyria_reply(self):
        reply = {"steps": [{"type": "model_output", "content": [{"type": "text", "text": "plan"}, {"type": "audio", "data": "QUJD"}]}]}
        self.assertEqual(reel.find_audio(reply), "QUJD")
        self.assertIsNone(reel.find_audio({"steps": []}))

    def test_moments(self):
        self.assertEqual(reel.moments({"type": "video", "dur": 9.0}), [0, 4])
        self.assertEqual(reel.moments({"type": "video", "dur": 1.0}), [0])
        self.assertEqual(reel.moments({"type": "photo"}), [0])

    def test_rank_wants_every_term(self):
        labels = {"V0": {"id": "a"}, "V1": {"id": "b"}}
        scores = {"a": {"0": {"smiling": .9, "night": .9}, "4": {"smiling": .8, "night": .1}}, "b": {"0": {"smiling": .2, "night": 0}}}
        best = reel.rank(scores, labels, ["smiling", "no-night"])[0]
        self.assertEqual((best[2], best[3]), ("V0", 4.0))

    def test_unscored_needs_every_question(self):
        labels = {"V0": {"id": "a", "type": "video", "dur": 8.0}, "P0": {"id": "p", "type": "photo"}}
        scores = {"a": {"0": {"x": .1, "y": .2}, "4": {"x": .3}}, "p": {"0": {"q-own": .9}}}
        todo = [(i["id"], start, missing) for i, start, missing in reel.unscored(scores, labels, ["x", "y"])]
        self.assertEqual(todo, [("a", 4.0, ["y"]), ("p", 0.0, ["x", "y"])])

    def test_cost(self):
        self.assertAlmostEqual(reel.cost(905), 0.181)
        self.assertEqual(reel.dollars(0), "nothing")
        self.assertEqual(reel.dollars(0.181), "about $0.18")


class Status(unittest.TestCase):
    """A whole fake trip in a temp folder: no footage, network or keys."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old_root, reel.ROOT = reel.ROOT, self.tmp
        folder = self.tmp / "trip-folder"
        (folder / "_tripmap").mkdir(parents=True)
        items = [{"id": "v1", "type": "video", "day": "2026-10-05", "t": 1, "dur": 12.0, "rel": "v1.mp4", "orig": "v1.mp4"},
                 {"id": "v2", "type": "video", "day": "2026-10-06", "t": 2, "dur": 4.0, "rel": "v2.mp4", "orig": "v2.mp4"},
                 {"id": "p1", "type": "photo", "day": "2026-10-06", "t": 3, "rel": "p1.jpg", "orig": "p1.jpg"},
                 {"id": "later", "type": "video", "day": "2026-10-20", "t": 4, "dur": 40.0, "rel": "l.mp4", "orig": "l.mp4"}]
        (folder / "_tripmap" / "trip.js").write_text("window.TRIP = " + json.dumps({"items": items}) + ";", encoding="utf8")
        self.dir = self.tmp / "trips" / "t" / "r"
        self.dir.mkdir(parents=True)
        (self.tmp / "trips" / "t" / "trip.json").write_text(json.dumps({"title": "T", "folder": str(folder)}), encoding="utf8")
        self.spec = {"title": "Koh Tao", "from": "2026-10-05", "to": "2026-10-06"}
        self.write_spec()
        all_answers = {q: .5 for q in reel.QUESTIONS}
        scores = {"v1": {"0": all_answers, "4": all_answers, "8": {"smiling": .5}}, "later": {"0": all_answers}}
        (self.tmp / "work" / "t").mkdir(parents=True)
        (self.tmp / "work" / "t" / "scores.json").write_text(json.dumps(scores), encoding="utf8")

    def tearDown(self):
        reel.ROOT = self.old_root

    def write_spec(self):
        (self.dir / "reel.json").write_text(json.dumps(self.spec), encoding="utf8")

    def status(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            reel.cmd_status(reel.Reel("t/r"), None)
        return out.getvalue()

    def test_new_reel_with_no_shots(self):
        got = self.status()
        self.assertIn("2026-10-05 to 2026-10-06", got)
        self.assertIn("2 videos", got)
        self.assertIn("1 photos", got)
        # v1 has 3 moments (one half-asked), v2 one, p1 one; `later` is outside the dates
        self.assertIn("Scored:   2 of 5 moments. Not scored: 3. To finish: under $0.01", got)
        self.assertIn("Shots:    none yet", got)
        self.assertIn("Version:  none saved yet", got)
        self.assertIn("Silent:   not built yet", got)

    def test_versions_and_a_stale_build(self):
        self.spec["shots"] = [{"shot": "V0", "id": "v1", "in": 0, "d": 2.0, "why": "opens"}]
        self.write_spec()
        (self.dir / "versions").mkdir()
        (self.dir / "versions" / "v1.json").write_text(json.dumps({"note": "first cut", "saved": "2027-01-02", "shots": self.spec["shots"]}), encoding="utf8")
        (self.dir / "out").mkdir()
        silent = self.dir / "out" / "r-silent.mp4"
        silent.write_bytes(b"")
        past = time.time() - 60
        os.utime(silent, (past, past))
        got = self.status()
        self.assertIn("Shots:    1, 2 seconds", got)
        self.assertIn('v1 of 1, 2027-01-02, "first cut". That\'s the current cut', got)
        self.assertIn("older than reel.json", got)
        os.utime(silent, None)
        self.assertIn("Silent:   up to date", self.status())

    def test_missing_reel_json_says_what_to_do(self):
        (self.dir / "reel.json").unlink()
        with self.assertRaises(SystemExit) as e:
            reel.Reel("t/r")
        self.assertIn("RUNBOOK.md", str(e.exception))


if __name__ == "__main__":
    unittest.main()
