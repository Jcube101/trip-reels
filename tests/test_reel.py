import sys, unittest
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


if __name__ == "__main__":
    unittest.main()
