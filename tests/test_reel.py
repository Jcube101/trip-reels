import contextlib, io, json, os, sys, tempfile, types, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reel

ITEMS = [
    {"id": "b", "type": "video", "day": "2025-05-02", "t": 20, "rel": "b.mp4"},
    {"id": "a", "type": "video", "day": "2025-05-02", "t": 10, "rel": "a.mp4"},
    {"id": "p", "type": "photo", "day": "2025-05-02", "t": 15, "rel": "p.jpg"},
    {"id": "x", "type": "video", "day": "2025-05-02", "t": 5, "rel": "hidden.mp4"},
    {"id": "y", "type": "video", "day": "2025-05-03", "t": 30, "rel": "next-day.mp4"},
]


class Rules(unittest.TestCase):
    def test_numbers_by_time_within_dates_without_archived(self):
        got = reel.number_items(ITEMS, "2025-05-02", "2025-05-02", {"hidden.mp4"})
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
        self.assertAlmostEqual(reel.cost(1000), 0.2)
        self.assertEqual(reel.dollars(0), "nothing")
        self.assertEqual(reel.dollars(0.2), "about $0.20")

    def test_unscored_can_be_limited_to_some_moments(self):
        labels = {"V0": {"id": "a", "type": "video", "dur": 8.0}, "P0": {"id": "p", "type": "photo"}}
        todo = reel.unscored({}, labels, ["x"], only={("a", 4.0)})
        self.assertEqual([(i["id"], start) for i, start, _ in todo], [("a", 4.0)])

    def test_passing_is_what_find_would_accept(self):
        labels = {"V0": {"id": "a"}, "V1": {"id": "b"}}
        scores = {"a": {"0": {"group": .9, "night": .8}, "4": {"group": .9, "night": .2}}, "b": {"0": {"group": .5, "night": .5}}}
        self.assertEqual(reel.passing(scores, labels, ["group", "night"]), {("a", 0.0), ("b", 0.0)})
        self.assertEqual(reel.passing(scores, labels, ["group", "no-night"]), {("a", 4.0), ("b", 0.0)})

    def test_unknown_search_term_stops(self):
        with self.assertRaises(SystemExit) as e:
            reel.check_terms({"a": {"0": {"group": .9}}}, ["group", "dancing"])
        self.assertIn("Not scored yet: dancing", str(e.exception))

    def test_picture_ignores_reasons_and_labels(self):
        a = [{"shot": "V1", "id": "x", "in": 2, "d": 1.5, "why": "opens"}]
        b = [{"shot": "V7", "id": "x", "in": 2, "d": 1.5, "why": "a better reason"}]
        self.assertEqual(reel.picture(a), reel.picture(b))
        self.assertNotEqual(reel.picture(a), reel.picture([{**a[0], "d": 2.0}]))
        self.assertNotEqual(reel.picture(a), reel.picture([{**a[0], "brighten": 1.2}]))


class Status(unittest.TestCase):
    """A whole fake trip in a temp folder: no footage, network or keys."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old_root, reel.ROOT = reel.ROOT, self.tmp
        folder = self.tmp / "trip-folder"
        (folder / "_tripmap").mkdir(parents=True)
        items = [{"id": "v1", "type": "video", "day": "2025-05-10", "t": 1, "dur": 12.0, "rel": "v1.mp4", "orig": "v1.mp4"},
                 {"id": "v2", "type": "video", "day": "2025-05-11", "t": 2, "dur": 4.0, "rel": "v2.mp4", "orig": "v2.mp4"},
                 {"id": "p1", "type": "photo", "day": "2025-05-11", "t": 3, "rel": "p1.jpg", "orig": "p1.jpg"},
                 {"id": "later", "type": "video", "day": "2025-05-20", "t": 4, "dur": 40.0, "rel": "l.mp4", "orig": "l.mp4"}]
        (folder / "_tripmap" / "trip.js").write_text("window.TRIP = " + json.dumps({"items": items}) + ";", encoding="utf8")
        self.dir = self.tmp / "trips" / "t" / "r"
        self.dir.mkdir(parents=True)
        (self.tmp / "trips" / "t" / "trip.json").write_text(json.dumps({"title": "T", "folder": str(folder)}), encoding="utf8")
        self.spec = {"title": "Alfama", "from": "2025-05-10", "to": "2025-05-11"}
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
        self.assertIn("2025-05-10 to 2025-05-11", got)
        self.assertIn("2 videos", got)
        self.assertIn("1 photos", got)
        # v1 has 3 moments (one half-asked), v2 one, p1 one; `later` is outside the dates
        self.assertIn("Scored:   2 of 5 moments. Not scored: 3. To finish: under $0.01", got)
        self.assertIn("Shots:    none yet", got)
        self.assertIn("Version:  none saved yet", got)
        self.assertIn("Silent:   not built yet", got)

    def test_versions_and_the_build_record(self):
        self.spec["shots"] = [{"shot": "V0", "id": "v1", "in": 0, "d": 2.0, "why": "opens"}]
        self.write_spec()
        (self.dir / "versions").mkdir()
        (self.dir / "versions" / "v1.json").write_text(json.dumps({"note": "first cut", "saved": "2025-06-01", "shots": self.spec["shots"]}), encoding="utf8")
        (self.dir / "out").mkdir()
        (self.dir / "out" / "r-silent.mp4").write_bytes(b"")
        got = self.status()
        self.assertIn("Shots:    1, 2 seconds", got)
        self.assertIn('v1 of 1, 2025-06-01, "first cut". That\'s the current cut', got)
        self.assertIn("Silent:   built before builds recorded their shots", got)

        reel.record_build(reel.Reel("t/r"))
        self.assertIn("Silent:   up to date with the shots", self.status())

        self.spec["shots"][0]["why"] = "a better reason"      # words only: the picture is the same
        self.write_spec()
        self.assertIn("Silent:   up to date with the shots", self.status())

        self.spec["shots"][0]["d"] = 2.5
        self.write_spec()
        self.assertIn("from different shots. Run cut and build again", self.status())

    def test_ask_where_asks_only_moments_that_pass(self):
        scores = json.loads((self.tmp / "work" / "t" / "scores.json").read_text(encoding="utf8"))
        scores["v1"]["4"]["group"] = .9
        scores["v1"]["4"]["night"] = .9
        scores["v1"]["0"]["group"] = .2                           # the other moment fails the search
        (self.tmp / "work" / "t" / "scores.json").write_text(json.dumps(scores), encoding="utf8")
        asked = {}

        def fake_score(r, questions, a, only=None, scores=None):
            asked["only"] = only
            return False                                           # as if the user said no: nothing is sent
        real, reel.score = reel.score, fake_score
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                reel.cmd_ask(reel.Reel("t/r"), types.SimpleNamespace(spots=["Is someone dancing?"], where=["group", "night"], yes=False, limit=None))
        finally:
            reel.score = real
        self.assertEqual(asked["only"], {("v1", 4.0)})
        self.assertIn("1 of 5 moments pass `find group night`", out.getvalue())

    def test_status_needs_no_image_libraries(self):
        self.assertIn("status", reel.NO_SETUP)

    def test_missing_reel_json_says_what_to_do(self):
        (self.dir / "reel.json").unlink()
        with self.assertRaises(SystemExit) as e:
            reel.Reel("t/r")
        self.assertIn("RUNBOOK.md", str(e.exception))


class TripFolders(unittest.TestCase):
    """`folder` is a name under TRIPS_ROOT or a full path, and a missing one never becomes another trip."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.all = self.tmp / "all trips"
        for name in ("Lisbon 2025", "Porto 2026"):
            (self.all / name / "_tripmap" / "media").mkdir(parents=True)
            (self.all / name / "_tripmap" / "trip.js").write_text('window.TRIP = {"items": []};', encoding="utf8")
        (self.all / "Not built").mkdir()
        (self.all / "Box" / "Too deep" / "_tripmap").mkdir(parents=True)
        (self.all / "Box" / "Too deep" / "_tripmap" / "trip.js").write_text("{}", encoding="utf8")
        for p in (mock.patch.object(reel, "ROOT", self.tmp / "repo"), mock.patch.dict(os.environ, {"TRIPS_ROOT": str(self.all)})):
            p.start()
            self.addCleanup(p.stop)

    def set_up(self, folder, trip="t"):
        (self.tmp / "repo" / "trips" / trip / "r").mkdir(parents=True, exist_ok=True)
        (self.tmp / "repo" / "trips" / trip / "trip.json").write_text(json.dumps({"title": "T", "folder": folder}), encoding="utf8")
        (self.tmp / "repo" / "trips" / trip / "r" / "reel.json").write_text('{"from": "2025-05-10", "to": "2025-05-11"}', encoding="utf8")

    def stops(self, call, *args):
        with self.assertRaises(SystemExit) as e:
            call(*args)
        return str(e.exception)

    def trips(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            reel.cmd_trips(None)
        return out.getvalue()

    def test_a_name_or_a_full_path(self):
        self.set_up("Lisbon 2025")
        self.assertEqual(reel.Reel("t/r").src, self.all / "Lisbon 2025")
        self.set_up(str(self.all / "Porto 2026"))
        with mock.patch.dict(os.environ):
            del os.environ["TRIPS_ROOT"]                            # a full path doesn't need it
            self.assertEqual(reel.Reel("t/r").src, self.all / "Porto 2026")

    def test_a_missing_folder_stops_and_never_uses_another(self):
        self.set_up("Madrid 2024")
        with mock.patch.dict(os.environ, {"TRIP_DIR": str(self.all / "Porto 2026")}):      # the old setting
            said = self.stops(reel.Reel, "t/r")
        self.assertIn(str(self.all / "Madrid 2024"), said)
        self.assertIn("letter", said)

    def test_a_folder_without_wander_says_so(self):
        self.set_up("Not built")
        self.assertIn("Run Wander", self.stops(reel.Reel, "t/r"))

    def test_a_name_needs_trips_root(self):
        self.set_up("Lisbon 2025")
        with mock.patch.dict(os.environ):
            del os.environ["TRIPS_ROOT"]
            self.assertIn("Add TRIPS_ROOT", self.stops(reel.Reel, "t/r"))
        with mock.patch.dict(os.environ, {"TRIPS_ROOT": "somewhere"}):
            self.assertIn("full path", self.stops(reel.Reel, "t/r"))

    @unittest.skipUnless(os.name == "nt", "drive letters are a Windows thing")
    def test_a_bare_drive_letter_means_the_whole_drive(self):
        with mock.patch.dict(os.environ, {"TRIPS_ROOT": "Q:"}):
            self.assertEqual(reel.trip_folder("Lisbon 2025"), Path("Q:/Lisbon 2025"))

    def test_trips_lists_what_wander_built_one_level_down(self):
        self.set_up("Lisbon 2025", "lisbon-2025")
        got = self.trips()
        self.assertIn("Lisbon 2025  ->  set up as trips/lisbon-2025\n", got)
        self.assertIn("Porto 2026  ->  not set up here yet\n", got)
        self.assertIn("2 built by Wander", got)
        self.assertNotIn("Too deep", got)
        self.assertNotIn("Not built", got)

    def test_trips_matches_full_paths_and_flags_missing_copies(self):
        self.set_up(str(self.all / "Porto 2026"), "porto")
        (self.all / "Porto 2026" / "_tripmap" / "media").rmdir()
        self.assertIn("Porto 2026  ->  set up as trips/porto  (no 720p copies yet", self.trips())

    def test_trips_says_which_root_it_tried(self):
        with mock.patch.dict(os.environ, {"TRIPS_ROOT": str(self.tmp / "gone")}):
            self.assertIn(str(self.tmp / "gone"), self.stops(reel.cmd_trips, None))

    def test_backup_still_refuses_a_trip_folder_given_by_name(self):
        self.set_up("Lisbon 2025")
        inside = self.all / "Lisbon 2025" / "backup"
        with mock.patch.dict(os.environ, {"BACKUP_DIR": str(inside)}):
            self.assertIn("only ever read", self.stops(reel.cmd_backup, None))
        self.assertFalse(inside.exists())


class Backup(unittest.TestCase):
    """Copies trips/ and the scores, checks them, skips what's already there, and never writes inside the repo or a trip folder."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root, self.dest = self.tmp / "repo", self.tmp / "backup"
        for path, text in {"trips/t/trip.json": "{}", "trips/t/r/reel.json": "{}", "trips/preferences.md": "- silent",
                           "work/t/scores.json": "{}", "work/t/r/clips/x.mp4": "clip", "reel.py": "code"}.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf8")

    def test_copies_checks_and_skips(self):
        self.assertEqual(reel.backup(self.root, self.dest), (4, 0))
        got = sorted(p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*") if p.is_file())
        self.assertEqual(got, ["trips/preferences.md", "trips/t/r/reel.json", "trips/t/trip.json", "work/t/scores.json"])
        self.assertEqual(reel.backup(self.root, self.dest), (0, 4))
        (self.root / "trips/t/r/reel.json").write_text('{"shots": []}', encoding="utf8")
        (self.root / "trips/preferences.md").unlink()                # gone here, kept in the backup
        self.assertEqual(reel.backup(self.root, self.dest), (1, 2))
        self.assertEqual((self.dest / "trips/t/r/reel.json").read_text(encoding="utf8"), '{"shots": []}')
        self.assertTrue((self.dest / "trips/preferences.md").exists())

    def test_refuses_inside_the_repo_or_a_trip_folder(self):
        with self.assertRaises(SystemExit):
            reel.backup(self.root, self.root / "backup")
        footage = self.tmp / "footage"
        with self.assertRaises(SystemExit) as e:
            reel.backup(self.root, footage / "backup", [str(footage)])
        self.assertIn("only ever read", str(e.exception))
        self.assertFalse((footage / "backup").exists())


class Polish(unittest.TestCase):
    """Optional fixes for single shots. FFmpeg and FilmCraft are stand-ins: neither is needed here."""
    MASK = {"mask": [540, 800, 300, 420]}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        folder = self.tmp / "trip-folder"
        (folder / "_tripmap").mkdir(parents=True)
        items = [{"id": "v1", "type": "video", "day": "2025-05-10", "t": 1, "dur": 12.0, "rel": "v1.mp4", "orig": "v1.mp4"},
                 {"id": "v2", "type": "video", "day": "2025-05-10", "t": 2, "dur": 4.0, "rel": "v2.mp4", "orig": "v2.mp4"},
                 {"id": "p1", "type": "photo", "day": "2025-05-10", "t": 3, "rel": "p1.jpg", "orig": "p1.jpg"}]
        (folder / "_tripmap" / "trip.js").write_text("window.TRIP = " + json.dumps({"items": items}) + ";", encoding="utf8")
        self.dir = self.tmp / "trips" / "t" / "r"
        self.dir.mkdir(parents=True)
        (self.tmp / "trips" / "t" / "trip.json").write_text(json.dumps({"title": "T", "folder": str(folder)}), encoding="utf8")
        self.shots = [{"shot": "V0", "id": "v1", "in": 2.0, "d": 2.0, "why": "opens"}, {"shot": "V1", "id": "v2", "in": 1.0, "d": 1.5, "why": "ends"}]
        self.ran = []
        for p in (mock.patch.object(reel, "ROOT", self.tmp), mock.patch.object(reel, "ffmpeg", self.ffmpeg), mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("POLISH_APP", None)

    def ffmpeg(self, *args):
        self.ran.append([str(a) for a in args])
        Path(args[-1]).write_bytes(b"made")

    def reel(self, **polish):
        """The reel, with `first` as the first shot's polish."""
        if polish:
            self.shots[0]["polish"] = polish
        (self.dir / "reel.json").write_text(json.dumps({"title": "R", "from": "2025-05-10", "to": "2025-05-10", "shots": self.shots}), encoding="utf8")
        return reel.Reel("t/r")

    def saved(self):
        return json.loads((self.dir / "reel.json").read_text(encoding="utf8"))["shots"]

    def say(self, call, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            call(*args)
        return out.getvalue()

    def stops(self, call, *args):
        with self.assertRaises(SystemExit) as e:
            self.say(call, *args)
        return str(e.exception)

    def working_app(self):
        """An app that does everything it's asked."""
        def make(reel_, s, out):
            reel.check_polish(reel_, s)
            out.write_bytes(b"polished")

        def clean(reel_, s):
            if reel.settings(s).get("noise"):
                reel.sound_path(reel_, s).write_bytes(b"clean")
        for name, fake in (("polish_video", make), ("make_sound", clean), ("compare", lambda *a: "compared.mp4"), ("mask_check", lambda *a: "check.jpg"),
                           ("mask_grid", lambda *a: "grid.jpg")):
            p = mock.patch.object(reel, name, fake)
            p.start()
            self.addCleanup(p.stop)

    def args(self, *spots, set=None, trial=False):
        return types.SimpleNamespace(spots=[str(s) for s in spots], set=set, trial=trial, why="because", d=None)

    def test_clip_names(self):
        r, s = self.reel(), self.shots[0]
        name = lambda **polish: reel.clip_path(r, {**s, "polish": polish}).name
        self.assertEqual(reel.clip_path(r, s).name, "v1_2.0_2.0.mp4")               # as it always was
        self.assertEqual(name(noise=reel.NOISE), "v1_2.0_2.0.mp4")                  # sound only: the same picture
        graded = name(grade=self.MASK)
        self.assertEqual(len({name(), name(slow=.5), graded, name(slow=.5, grade=self.MASK), name(grade={**self.MASK, "exposure": .5})}), 5)
        self.assertEqual(graded, name(grade={**reel.GRADE, **self.MASK}))           # the usual settings, written out or not
        bright = {**s, "brighten": 1.2}
        self.assertEqual(graded, reel.clip_path(r, {**bright, "polish": {"grade": self.MASK}}).name)    # grade replaces brighten
        self.assertNotEqual(name(slow=.5), reel.clip_path(r, {**bright, "polish": {"slow": .5}}).name)

    def test_brighten_is_in_the_name_only_when_set(self):
        r, s = self.reel(), self.shots[0]
        name = lambda **extra: reel.clip_path(r, {**s, **extra}).name
        self.assertEqual(name(brighten=1.2), "v1_2.0_2.0_b1.2.mp4")
        self.assertEqual({name(), name(brighten=None), name(brighten=0)}, {"v1_2.0_2.0.mp4"})
        self.say(reel.cmd_cut, r, None)
        self.shots[0]["brighten"] = 1.3
        self.assertEqual(self.say(reel.cmd_cut, self.reel(), None), "cut V0\n")     # that shot, and no other

    def test_slow_shots_keep_normal_speed_sound(self):
        r, s = self.reel(), {**self.shots[1], "polish": {"slow": .5}}               # V1 is 4 seconds long
        def cut(**extra):
            self.ran.clear()
            with mock.patch.object(reel, "slow", lambda home, clip, seconds: clip):
                reel.polish_video(r, {**s, **extra}, self.tmp / "out.mp4")
            return self.ran[-1]
        fits = cut()
        self.assertEqual(fits[fits.index("-ss"):fits.index("-ss") + 4], ["-ss", "1.0", "-t", "1.5"])     # all of `d`, not half
        self.assertEqual(fits[fits.index("-af") + 1], reel.level(1.5))
        self.assertNotIn("atempo", " ".join(fits))
        short = cut(**{"in": 3.0})                                                  # 1 second of sound left for 1.5 on screen
        self.assertIn("afade=t=out:st=0.70:d=0.25", short[short.index("-af") + 1])

    def test_sound_names(self):
        r, s = self.reel(), self.shots[0]
        name = lambda **polish: reel.sound_path(r, {**s, "polish": polish}).name
        self.assertEqual(len({name(), name(noise={}), name(noise={"denoise": 50})}), 3)
        self.assertEqual(name(noise={}), name(noise={}, slow=.5))                   # slow shots keep normal-speed sound
        self.assertEqual(name(noise={}), name(noise={}, grade=self.MASK))

    def test_slow_uses_half_the_footage(self):
        s = self.shots[0]
        self.assertEqual((reel.footage(s), reel.footage({**s, "polish": {"slow": .5}})), (2.0, 1.0))
        self.assertEqual(reel.timeline([{**s, "polish": {"slow": .5}}])[1], 2.0)    # `d` is still the length on screen

    def test_what_it_refuses(self):
        r, s = self.reel(), self.shots[1]
        ok = {"slow": .5, "noise": {}, "grade": self.MASK}
        reel.check_polish(r, {**s, "polish": ok})
        photo = {"shot": "P0", "id": "p1", "d": 1.5}
        for shot, polish, words in ((s, {"slow": .25}, "half speed only"), (s, {"stabilise": True}, "no polish called"), (s, "slow", "half speed only"),
                                    (s, {"grade": {}}, "mask"), (s, {"grade": {"mask": [1, 2, 0, 4]}}, "four numbers"), (s, {"noise": True}, "numbers"),
                                    (s, {"noise": {"denoise": "lots"}}, "numbers"), ({**s, "in": 3.5}, {"slow": .5}, "too short"), (photo, {"slow": .5}, "photo")):
            with self.subTest(polish=polish), self.assertRaises(RuntimeError) as e:
                reel.check_polish(r, {**shot, "polish": polish})
            self.assertIn(words, str(e.exception))

    def test_without_the_app_cut_says_so_and_uses_the_plain_cut(self):
        for path, words in ((None, "add POLISH_APP to .env"), (str(self.tmp / "gone.exe"), "Tried: " + str(self.tmp / "gone.exe"))):
            if path:
                os.environ["POLISH_APP"] = path
            r = self.reel(slow=.5, noise={})
            said = self.say(reel.cmd_cut, r, None)                                  # the second time round it tries again, and says so again
            self.assertIn("Using the plain cut of V0, without half speed", said)
            self.assertIn("without noise removal", said)
            self.assertIn(words, said)
            self.assertEqual(sorted(f.name for f in (r.work / "clips").iterdir()), ["v1_2.0_2.0.mp4", "v2_1.0_1.5.mp4"])
        self.assertIn("shot 1 (V0) is in without half speed and noise removal", self.say(reel.cmd_build, r, None))
        self.assertIn("with the plain cut for shot 1 (V0)", reel.build_state(r))
        self.assertEqual(list(r.work.glob("polish-*")), [])                         # nothing temporary left behind

    def test_every_slip_by_hand_still_gives_a_reel(self):
        for polish in ("slow", {"wobble": 1}, {"noise": 3}, {"slow": 9, "grade": 7, "noise": "x"}):
            with self.subTest(polish=polish):
                self.shots[0]["polish"] = polish
                r = self.reel()
                self.assertIn("Using", self.say(reel.cmd_cut, r, None))
                self.say(reel.cmd_build, r, None)
                self.say(reel.cmd_status, r, None)
                self.say(reel.cmd_show, r, None)

    def test_a_failed_plain_cut_is_still_an_error(self):
        with mock.patch.object(reel, "cut_video", side_effect=RuntimeError("no such file")), self.assertRaises(RuntimeError):
            self.say(reel.cmd_cut, self.reel(), None)

    def test_a_result_that_is_too_short_is_a_failure(self):
        os.environ["POLISH_APP"] = sys.executable
        r = self.reel(slow=.5)                                                      # 2 seconds on screen: 48 frames
        for frames, words in ((20, "result was too short"), (48, "cut V0 with half speed")):
            with mock.patch.multiple(reel.PolishApp, __enter__=lambda app: app, __exit__=lambda *a: None, place=lambda *a: [1],
                                     run=lambda *a, **k: {}, export=lambda *a, **k: frames):
                self.assertIn(words, self.say(reel.cmd_cut, r, None))
            self.assertEqual(reel.clip_path(r, r.shots[0]).exists(), frames == 48)

    def test_finished_clips_are_kept(self):
        self.working_app()
        r = self.reel(slow=.5)
        self.assertIn("cut V0 with half speed", self.say(reel.cmd_cut, r, None))
        self.assertEqual(self.say(reel.cmd_cut, r, None), "")

    def test_a_reel_without_polish_builds_as_it_always_did(self):
        r = self.reel()
        self.say(reel.cmd_cut, r, None)
        self.ran.clear()
        self.say(reel.cmd_build, r, None)
        clips, out = r.work / "clips", r.out
        self.assertEqual(self.ran, [
            ["-i", str(clips / "v1_2.0_2.0.mp4"), "-i", str(clips / "v2_1.0_1.5.mp4"), "-filter_complex",
             "[0:v]trim=duration=2.0,setpts=PTS-STARTPTS,setsar=1[v0];[0:a]apad,atrim=duration=2.0,asetpts=PTS-STARTPTS[a0];"
             "[1:v]trim=duration=1.5,setpts=PTS-STARTPTS,setsar=1[v1];[1:a]apad,atrim=duration=1.5,asetpts=PTS-STARTPTS[a1];"
             "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][j];[j]alimiter=limit=0.8,afade=t=out:st=2.0:d=1.5[a]",
             "-map", "[v]", "-map", "[a]", "-r", "24000/1001", "-c:v", "libx264", "-crf", "19", "-preset", "fast", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out / "r-natural.mp4")],
            ["-i", str(out / "r-natural.mp4"), "-map", "0:v", "-c", "copy", "-movflags", "+faststart", str(out / "r-silent.mp4")]])
        self.assertNotIn("Natural:", self.say(reel.cmd_status, r, None))

    def test_noise_removal_leaves_the_silent_version_alone(self):
        self.working_app()
        r = self.reel()
        self.say(reel.cmd_cut, r, None)
        self.say(reel.cmd_build, r, None)
        r = self.reel(noise=reel.NOISE)
        said = self.say(reel.cmd_status, r, None)
        self.assertIn("Silent:   up to date", said)
        self.assertIn("Natural:  noise removal isn't up to date on shot 1 (V0)", said)
        self.ran.clear()
        self.assertEqual(self.say(reel.cmd_cut, r, None), "")                       # no picture to cut again
        self.assertIn("Only the sound changed", self.say(reel.cmd_build, r, None))
        self.assertEqual([a[-1] for a in self.ran], [str(r.out / "r-natural.mp4")])  # the silent file isn't written
        self.assertIn(str(reel.sound_path(r, r.shots[0])), self.ran[0])
        self.assertIn("Natural:  up to date", self.say(reel.cmd_status, r, None))

    def test_slow_and_grade_make_a_build_out_of_date(self):
        self.working_app()
        for polish in ({"slow": .5}, {"grade": self.MASK}):
            self.shots[0].pop("polish", None)
            r = self.reel()
            self.say(reel.cmd_cut, r, None)
            self.say(reel.cmd_build, r, None)
            r = self.reel(**polish)
            self.assertIn("before the polish changed on shot 1 (V0)", reel.build_state(r))
            self.say(reel.cmd_cut, r, None)
            self.say(reel.cmd_build, r, None)
            self.assertIn("up to date", reel.build_state(r))

    def test_versions_notice_polish(self):
        reel.save_version(self.reel(), "before")
        r = self.reel(noise=reel.NOISE)
        self.assertIn("the cut has changed since", self.say(reel.cmd_status, r, None))
        self.assertEqual(reel.save_version(r, "after"), "v2")
        self.say(reel.cmd_restore, r, self.args(1))
        self.assertNotIn("polish", self.saved()[0])

    def test_set_try_and_clear(self):
        self.working_app()
        said = self.say(reel.cmd_polish, self.reel(), self.args(1, "slow", trial=True))
        self.assertIn("uses 1s of footage, 2 to 3s", said)
        self.assertNotIn("polish", self.saved()[0])
        self.say(reel.cmd_polish, self.reel(), self.args(1, "slow"))
        self.shots = self.saved()
        self.say(reel.cmd_polish, self.reel(), self.args(1, "noise", set=["denoise=60"]))
        self.shots = self.saved()
        self.assertEqual(self.shots[0]["polish"], {"slow": .5, "noise": {"highpass": 150, "denoise": 60}})      # every setting is stored
        self.say(reel.cmd_polish, self.reel(), self.args(1, "slow", "off"))
        self.assertEqual(list(self.saved()[0]["polish"]), ["noise"])
        self.say(reel.cmd_polish, self.reel(), self.args(1, "off"))
        self.assertNotIn("polish", self.saved()[0])

    def test_grade_wants_an_oval_first(self):
        self.working_app()
        self.assertIn("grid.jpg", self.say(reel.cmd_polish, self.reel(), self.args(1, "grade")))
        self.assertNotIn("polish", self.saved()[0])
        self.assertIn("check.jpg", self.say(reel.cmd_polish, self.reel(), self.args(1, "grade", 540, 800, 300, 420, set=["highlights=-5"])))
        self.shots = self.saved()
        self.assertEqual(self.shots[0]["polish"]["grade"], {**reel.GRADE, **self.MASK, "highlights": -5})
        self.say(reel.cmd_polish, self.reel(), self.args(1, "grade", set=["exposure=0.5"]))                     # keeps the oval
        self.assertEqual(self.saved()[0]["polish"]["grade"], {**reel.GRADE, **self.MASK, "highlights": -5, "exposure": .5})

    def test_polish_that_cannot_be_made_changes_nothing(self):
        r = self.reel()
        self.assertIn("is unchanged. FilmCraft isn't set up", self.stops(reel.cmd_polish, r, self.args(1, "slow")))
        self.assertIn("no polish called stabilise", self.stops(reel.cmd_polish, r, self.args(1, "stabilise")))
        self.assertIn("is unchanged", self.stops(reel.cmd_polish, r, self.args(1, "noise", set=["loud=3"])))
        self.assertIn("numbers", self.stops(reel.cmd_polish, r, self.args(1, "noise", set=["denoise"])))
        self.assertEqual(self.saved(), self.shots)

    def test_swapping_a_shot_drops_its_polish(self):
        r = self.reel(grade=self.MASK)                                              # the oval was placed on the old shot's face
        self.assertIn("polish went with it", self.say(reel.cmd_swap, r, self.args(1, "V1@0")))
        self.assertNotIn("polish", self.saved()[0])

    def app_that(self, does):
        """Start a real process that talks like the app, in Python."""
        script = self.tmp / "app.py"
        script.write_text("import json, sys, time\nfor line in sys.stdin:\n    m = json.loads(line)\n    if 'id' not in m: continue\n" + does, encoding="utf8")
        os.environ["POLISH_APP"] = sys.executable
        real = reel.subprocess.Popen
        p = mock.patch.object(reel.subprocess, "Popen", lambda args, **how: real([sys.executable, str(script)], **how))
        p.start()
        self.addCleanup(p.stop)

    def test_the_app_never_sees_api_keys(self):
        os.environ["GEMINI_API_KEY"] = "made-up"
        self.app_that("    import os\n    print(json.dumps({'id': m['id'], 'error': {'message': 'keys: ' + str('GEMINI_API_KEY' in os.environ)}}), flush=True)\n")
        with self.assertRaises(RuntimeError) as e, reel.PolishApp(self.tmp):
            pass
        self.assertIn("keys: False", str(e.exception))

    def test_an_app_that_hangs_refuses_or_quits(self):
        answer = "    print(json.dumps({'id': m['id'], 'result': {'isError': m['method'] == 'tools/call', 'content': [{'text': 'no such command'}]}}), flush=True)\n"
        for does, limit, words in (("    time.sleep(60)\n", .5, "was stuck"), (answer, 60, "no such command"), ("    sys.exit()\n", 60, "stopped unexpectedly")):
            self.app_that(does)
            with self.subTest(words), mock.patch.object(reel, "POLISH_LIMIT", limit), self.assertRaises(RuntimeError) as e:
                with reel.PolishApp(self.tmp):
                    pass
            self.assertIn(words, str(e.exception))
            self.assertFalse(reel.PolishApp.one_at_a_time.locked())


class Examples(unittest.TestCase):
    """examples/ is what strangers copy, so it has to follow the rules reel.py and SPEC.md set."""
    base = Path(__file__).resolve().parents[1] / "examples" / "lisbon-2025"

    def test_trip(self):
        trip = json.loads((self.base / "trip.json").read_text(encoding="utf8"))
        self.assertEqual(set(trip), {"title", "folder"})

    def test_reel(self):
        spec = json.loads((self.base / "alfama" / "reel.json").read_text(encoding="utf8"))
        for key in ("title", "from", "to", "story", "shots", "cover"):
            self.assertIn(key, spec)
        self.assertEqual(reel.off_beat(spec["shots"]), [])
        self.assertTrue(all(s["why"] and s["id"] for s in spec["shots"]))
        self.assertTrue(set(spec.get("music_start", {})) <= set(spec.get("music", {})))
        for s in spec["shots"]:
            self.assertLessEqual(set(reel.settings(s)), set(reel.POLISH))
        self.assertEqual(reel.picture(spec["shots"])[2], {"id": "d4e5f6071829", "in": 12.5, "d": 2.0, "brighten": 1.2})


if __name__ == "__main__":
    unittest.main()
