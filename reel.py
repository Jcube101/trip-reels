"""trip-reels: turn a Wander trip folder into short vertical reels.

Every command is  python reel.py <command> <trip>/<reel> [...]   (trips and backup take no reel)

  Find a trip (free)
    trips                        folders under TRIPS_ROOT that Wander has built, and which are set up here

  Where it stands (free)
    status                       dates, footage, how much is scored and what the rest costs, shots, versions, build

  Look (free)
    sheets                       numbered frame sheets of every video and photo
    look V48 [60 120]            one video in detail: up to 84 frames, or just seconds 60 to 120
    close V18@128 V30@12         12 frames, 0.4 s apart, from each of those moments

  Search with Gemini Decision 2 (paid: cents; asks first)
    tag [--limit 10]             score every moment on the standard questions
    ask "Is the sea in view?"    score every moment on a new question, then show the best
      [--where group night]      ...only the moments that pass that search, for less
    find smiling street no-night search the scores already paid for (free)

  Edit (free)
    show                         the shots, numbered
    drop 12 | move 12 5          remove or reorder
    swap 12 V41@10.5 --why "..."   replace shot 12 (keeps its length unless you add --d)
    add 12 V41@10.5 --why "..."    insert as shot 12
    try V41@10.5 V44@20 [--d 2]  a small video of options, labelled, to watch
    preview                      fast, small, numbered cut of the whole reel
    save "calmer start"          keep this version | versions | restore 2

  Finish
    cut, build                   full quality from the originals: silent and natural sound
    cover, story                 cover image; STORY.md and storyboard
    compose, music               Lyria tracks (paid; asks first); one reel per track

  Keep (free)
    backup                       copy all of trips/ and every trip's scores to BACKUP_DIR in .env, and check the copies

The trip folder is only ever read. Everything written goes to trips/<trip>/<reel>/ and work/.
"""
import argparse, base64, datetime, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FPS = "24000/1001"          # 23.976, what most phones and action cameras record
W, H = 1080, 1920           # Instagram Reels
BEAT = 0.5                  # seconds; shot lengths are multiples of this, so 120 BPM music fits every cut
LYRIA = "lyria-4"
LYRIA_USD = 0.10            # per track, checked 1 Jan 2027
DECISION = "gemini-decision-2"
DECISION_USD = 0.10         # per million input tokens, output is free, checked 2 Jan 2027
TOKENS_EACH = 2000          # per moment, for the estimate. The first real run (905 moments, 2 Jan 2027) used about 1,980
MOMENT = 4.0                # seconds of video scored together, as three frames side by side

# The standard questions. Names are what `find` uses. Changing a question means paying to ask it again.
QUESTIONS = {
    "selfie": "Is this a selfie: one person close to the camera and looking towards it?",
    "smiling": "Is someone clearly smiling or laughing?",
    "group": "Are three or more people together as a group, aware of the camera?",
    "crowd": "Is there a crowd of strangers?",
    "nobody": "Is there nobody in view?",
    "night": "Was this filmed at night?",
    "indoors": "Was this filmed indoors?",
    "street": "Is this a street scene?",
    "landmark": "Is a temple, monument or other notable building in view?",
    "food": "Is food or drink a main subject?",
    "water": "Is the sea, a river, a pool or a beach in view?",
    "nature": "Are trees, hills, sea or sky the main subject?",
    "vehicle": "Is a vehicle a main subject, or is this filmed from a moving vehicle?",
    "animal": "Is an animal in view?",
    "nightclub": "Is this a nightclub, or a bar with people drinking and dancing?",
    "action": "Is something clearly happening or moving, apart from the camera?",
    "calm": "Is the scene calm and quiet?",
    "sharp": "Is it sharp, steady and well lit?",
    "opener": "Would this make a striking first shot for a travel video?",
}


# ---------- settings and trip data ----------

def load_env(path=ROOT / ".env"):
    """Read KEY=value lines from .env. Real environment variables win."""
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            key, eq, value = line.partition("=")
            if eq and value.strip() and not line.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip('"'))


def parse_trip_js(text):
    """Wander's trip.js is `window.TRIP = {...};`."""
    return json.JSONDecoder().raw_decode(text[text.index("{"):])[0]


def number_items(items, start, end, archived=()):
    """Videos become V0, V1... and photos P0, P1... in time order, within the reel's dates."""
    chosen = sorted((i for i in items if start <= i["day"] <= end and i["rel"] not in archived), key=lambda i: i["t"])
    labels = {}
    for kind, letter in (("video", "V"), ("photo", "P")):
        for n, item in enumerate(i for i in chosen if i["type"] == kind):
            labels[f"{letter}{n}"] = item
    return labels


def timeline(shots):
    """(start, shot) pairs, plus the total length."""
    out, t = [], 0.0
    for s in shots:
        out.append((t, s))
        t += s["d"]
    return out, t


def off_beat(shots):
    return [s["shot"] for s in shots if abs(s["d"] / BEAT - round(s["d"] / BEAT)) > 1e-6]


def trips_root():
    """TRIPS_ROOT from .env: the folder that holds every trip."""
    text = os.environ.get("TRIPS_ROOT") or sys.exit("Add TRIPS_ROOT to .env first: the folder that holds all your trips.")
    root = Path(text)
    if root.drive and not root.root:
        root = Path(text + "/")                 # "D:" alone means the current folder on D:, not the drive itself
    if not root.is_absolute():
        sys.exit(f"TRIPS_ROOT in .env is {text}. It has to be a full path.")
    return root


def trip_folder(folder):
    """Where a trip is: a full path, or a name under TRIPS_ROOT. Never looks anywhere else, and doesn't check it's there."""
    path = Path(folder)
    return path if path.is_absolute() else trips_root() / path


class Reel:
    def __init__(self, name):
        trip, _, reel = name.replace("\\", "/").strip("/").partition("/")
        self.name, self.slug = name, reel
        self.dir = ROOT / "trips" / trip / reel
        for f in (ROOT / "trips" / trip / "trip.json", self.dir / "reel.json"):
            if not f.exists():
                sys.exit(f"No {f.relative_to(ROOT).as_posix()} yet. See RUNBOOK.md: start a reel, or add a new trip.")
        self.trip = json.loads((ROOT / "trips" / trip / "trip.json").read_text(encoding="utf8"))
        self.spec = json.loads((self.dir / "reel.json").read_text(encoding="utf8"))
        self.shots = self.spec.get("shots", [])
        if not self.trip.get("folder"):
            sys.exit(f"trips/{trip}/trip.json has no `folder`: the trip folder's name under TRIPS_ROOT, or its full path.")
        self.src = trip_folder(self.trip["folder"])
        if not self.src.is_dir():
            sys.exit(f"Can't find the trip folder. Tried: {self.src}\nIs the drive connected, and is its letter still the same? "
                     f"If it moved, change TRIPS_ROOT in .env, or `folder` in trips/{trip}/trip.json.")
        self.bundle = self.src / "_tripmap"
        if not (self.bundle / "trip.js").exists():
            sys.exit(f"Can't find Wander's files in {self.bundle}. Run Wander on this trip first.")
        self.items = parse_trip_js((self.bundle / "trip.js").read_text(encoding="utf8"))["items"]
        fixes = self.src / "overrides.json"
        archived = set()
        if fixes.exists():
            fixes = json.loads(fixes.read_text(encoding="utf8")).get("overrides", {})
            archived = {k.replace("\\", "/") for k, v in fixes.items() if v and v.get("archived")}
        self.labels = number_items(self.items, self.spec["from"], self.spec["to"], archived)
        self.by_id = {i["id"]: i for i in self.items}
        self.names = {i["id"]: k for k, i in self.labels.items()}
        self.work = ROOT / "work" / trip / reel
        self.scores_file = ROOT / "work" / trip / "scores.json"     # shared by every reel of the trip
        self.out = self.dir / "out"
        self.tracks = self.dir / "music"
        for d in (self.work / "clips", self.work / "sheets", self.out, self.tracks):
            d.mkdir(parents=True, exist_ok=True)

    def item(self, shot):
        return self.by_id[shot["id"]]

    def spot(self, text):
        """V41@10.5 -> (label, item, seconds). P12 -> (label, item, None)."""
        label, _, at = text.partition("@")
        label = label.upper()
        if label not in self.labels:
            sys.exit(f"No {label} in this reel's dates.")
        item = self.labels[label]
        if item["type"] == "photo":
            return label, item, None
        at = float(at or 0)
        if not 0 <= at < item["dur"]:
            sys.exit(f"{label} is only {item['dur']} seconds long.")
        return label, item, at

    def number(self, text):
        n = int(text)
        if not 1 <= n <= len(self.shots):
            sys.exit(f"There are {len(self.shots)} shots. No shot {n}.")
        return n - 1

    def write(self):
        (self.dir / "reel.json").write_text(json.dumps(self.spec, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")

    def original(self, item):
        return str(self.src / item["rel"])


def ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])


# ---------- 1. look ----------

def tile(frame, label, w, h):
    import cv2
    fh, fw = frame.shape[:2]
    r = max(w / fw, h / fh)
    frame = cv2.resize(frame, (max(w, round(fw * r)), max(h, round(fh * r))), interpolation=cv2.INTER_AREA)
    y, x = (frame.shape[0] - h) // 2, (frame.shape[1] - w) // 2
    frame = frame[y:y + h, x:x + w].copy()
    cv2.rectangle(frame, (0, 0), (w, 15), (0, 0, 0), -1)
    cv2.putText(frame, label, (2, 12), 0, .4, (0, 255, 255), 1, cv2.LINE_AA)
    return frame


def write_grid(tiles, cols, path):
    import cv2, numpy as np
    h, w = tiles[0].shape[:2]
    grid = np.zeros((-(-len(tiles) // cols) * h, cols * w, 3), np.uint8)
    for n, t in enumerate(tiles):
        y, x = divmod(n, cols)
        grid[y * h:y * h + h, x * w:x * w + w] = t
    cv2.imencode(".jpg", grid, [1, 84])[1].tofile(str(path))


def grab(reel, item, seconds, label, w, h):
    """Frames from Wander's 720p copy, which is much faster than reading the original."""
    import cv2
    cap, tiles = cv2.VideoCapture(str(reel.bundle / item["media"])), []
    for t in seconds:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok:
            tiles.append(tile(frame, f"{label} {t:.1f}", w, h))
    return tiles


def cmd_sheets(reel, a):
    """One frame about every 5 seconds, up to 14 a video. Long videos are therefore seen thinly."""
    import cv2, numpy as np
    def video(pair):
        label, i = pair
        n = min(14, max(2, int(i["dur"] / 5)))
        return grab(reel, i, [i["dur"] * (k + .5) / n for k in range(n)], label, 112, 198)
    videos = [(k, i) for k, i in reel.labels.items() if k[0] == "V"]
    with ThreadPoolExecutor(4) as pool:
        frames = [t for tiles in pool.map(video, videos) for t in tiles]
    photos = [tile(cv2.imdecode(np.fromfile(str(reel.bundle / i["card"]), np.uint8), 1), k, 112, 198)
              for k, i in reel.labels.items() if k[0] == "P"]
    for kind, tiles in (("videos", frames), ("photos", photos)):
        for n in range(0, len(tiles), 98):
            write_grid(tiles[n:n + 98], 14, reel.work / "sheets" / f"{kind}-{n // 98}.jpg")
    index = {k: {"id": i["id"], "file": i["orig"], "day": i["day"], "seconds": i.get("dur")} for k, i in reel.labels.items()}
    (reel.work / "index.json").write_text(json.dumps(index, indent=1), encoding="utf8")
    print(f"{len(videos)} videos, {len(photos)} photos, {len(frames)} video frames -> {reel.work / 'sheets'}")


def cmd_close(reel, a):
    rows = []
    for spot in a.spots:
        label, item, at = reel.spot(spot)
        if at is None:
            sys.exit(f"{label} is a photo. See the photo sheets.")
        rows += [grab(reel, item, [at + .4 * k for k in range(12)], label, 126, 224)]
    import numpy as np
    for r in rows:
        r.extend(np.zeros((224, 126, 3), np.uint8) for _ in range(12 - len(r)))
    for n in range(0, len(rows), 7):
        write_grid([t for r in rows[n:n + 7] for t in r], 12, reel.work / "sheets" / f"close-{n // 7}.jpg")
    print(f"{len(rows)} close-ups -> {reel.work / 'sheets'}")


def cmd_look(reel, a):
    label, item, _ = reel.spot(a.spots[0])
    if item["type"] == "photo":
        sys.exit(f"{label} is a photo: {reel.bundle / item['media']}")
    start, end = (float(a.spots[1]), float(a.spots[2])) if len(a.spots) > 2 else (0, item["dur"])
    end = min(end, item["dur"])
    n = max(1, min(84, int((end - start) * 2)))
    out = reel.work / "sheets" / f"look-{label}.jpg"
    write_grid(grab(reel, item, [start + (end - start) * (k + .5) / n for k in range(n)], label, 126, 224), 12, out)
    print(f"{label} {start:g} to {end:g}s, a frame every {(end - start) / n:.1f}s -> {out}")


# ---------- search: Gemini Decision 2 ----------

def post(url, body, key, tries=5):
    """POST JSON. Waits and retries only when told to slow down; those replies aren't billed."""
    for n in range(tries):
        request = urllib.request.Request(url, json.dumps(body).encode(), {"x-goog-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as e:
            if e.code == 429 and n < tries - 1:
                time.sleep(5 * 2 ** n)
                continue
            raise RuntimeError(f"Google said {e.code}: {e.read().decode(errors='replace')[:400]}")


def cost(moment_count):
    """Estimated dollars to score this many moments."""
    return moment_count * TOKENS_EACH * DECISION_USD / 1e6


def dollars(usd):
    return "nothing" if usd == 0 else "under $0.01" if usd < .01 else f"about ${usd:.2f}"


def agree(what, usd, a):
    """Show the cost and get a yes. Returns the API key, or None."""
    key = os.environ.get("GEMINI_API_KEY") or sys.exit("Add GEMINI_API_KEY to .env first (paid tier).")
    print(f"{what}: {dollars(usd)}.", flush=True)
    if a.yes:
        return key
    try:
        if input("Go ahead? [y/N] ").strip().lower() == "y":
            return key
    except EOFError:
        print("\nCan't ask here. Once the user has agreed to this cost, run it again with --yes.")
    print("Nothing sent, nothing spent.")


def load_scores(reel):
    return json.loads(reel.scores_file.read_text(encoding="utf8")) if reel.scores_file.exists() else {}


def moments(item):
    """Start of each moment in a video. A photo is a single moment at 0."""
    return [0.0] if item["type"] == "photo" else [k * MOMENT for k in range(max(1, round(item["dur"] / MOMENT)))]


def pictures(reel, item):
    """{moment start: JPEG}. For video, three frames side by side."""
    import cv2, numpy as np
    w, h = 360, 640
    box = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
    if item["type"] == "photo":
        im = cv2.imdecode(np.fromfile(str(reel.bundle / item["card"]), np.uint8), 1)
        return {0.0: cv2.imencode(".jpg", im)[1].tobytes()}
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(reel.bundle / item["media"]), "-an", "-vf", f"fps=3/{MOMENT:g},{box}",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    frames = np.frombuffer(r.stdout[:len(r.stdout) // (w * h * 3) * (w * h * 3)], np.uint8).reshape(-1, h, w, 3)
    out = {}
    for k, start in enumerate(moments(item)):
        group = list(frames[k * 3:k * 3 + 3])
        if group:
            out[start] = cv2.imencode(".jpg", np.hstack(group), [1, 80])[1].tobytes()
    return out


def unscored(scores, labels, questions, only=None):
    """(item, moment start, questions not yet asked) for every moment in the reel's dates still missing an answer.

    `only`, if given, is a set of (item id, moment start) pairs to limit it to."""
    todo = []
    for item in labels.values():
        for start in moments(item):
            if only is not None and (item["id"], float(start)) not in only:
                continue
            missing = [q for q in questions if q not in scores.get(item["id"], {}).get(f"{start:g}", {})]
            if missing:
                todo.append((item, start, missing))
    return todo


def score(reel, questions, a, only=None, scores=None):
    """Ask only what hasn't been asked before. Saves as it goes, so a stopped run loses nothing.

    `only` is a set of (item id, moment start) pairs: ask about those moments and no others."""
    scores = load_scores(reel) if scores is None else scores
    todo = unscored(scores, reel.labels, questions, only)
    todo = todo[:a.limit] if a.limit else todo
    if not todo:
        return True
    key = agree(f"{len(todo)} moments, {len(questions)} question{'s' if len(questions) > 1 else ''}", cost(len(todo)), a)
    if not key:
        return False
    lock, used, done, failed = threading.Lock(), [0], [0], []
    wanted = {}
    for item, start, missing in todo:
        wanted.setdefault(item["id"], (item, {}))[1][start] = missing

    def save():
        part = reel.scores_file.with_suffix(".part")
        part.write_text(json.dumps(scores), encoding="utf8")
        os.replace(part, reel.scores_file)

    def one(job):
        item, starts = job
        images = pictures(reel, item)
        for start, missing in starts.items():
            if failed or start not in images:
                continue
            what = "A travel photo." if item["type"] == "photo" else "Three frames in order, left to right, from a few seconds of travel video."
            body = {"model": DECISION,
                    "input": [{"type": "text", "text": what},
                              {"type": "image", "mime_type": "image/jpeg", "data": base64.b64encode(images[start]).decode()}],
                    "questions": {q: {"type": "noul", "instructions": questions[q]} for q in missing}}
            try:
                reply = post("https://generativelanguage.googleapis.com/v1beta/decisions", body, key)
            except Exception as e:
                failed.append(str(e))
                return
            got = {q: round(v["noul"], 3) for q, v in (reply.get("answers") or {}).items()}
            with lock:
                scores.setdefault(item["id"], {}).setdefault(f"{start:g}", {}).update(got)
                used[0] += reply.get("usage", {}).get("total_input_tokens", 0)
                done[0] += 1
                if done[0] % 50 == 0:
                    save()
                    print(f"{done[0]} of {len(todo)}", flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, wanted.values()))
    save()
    print(f"Scored {done[0]} moments. Used {used[0]:,} tokens, ${used[0] * DECISION_USD / 1e6:.3f}.")
    if failed:
        sys.exit(f"Stopped early: {failed[0]}\nWhat was scored is saved. Running it again carries on from here.")
    return True


def rank(scores, labels, terms):
    """Best moments first. `no-night` wants a low score. A moment is only as good as its worst term."""
    out = []
    for label, item in labels.items():
        for start, got in scores.get(item["id"], {}).items():
            values = [1 - got.get(t[3:], 1) if t.startswith("no-") else got.get(t, 0) for t in terms]
            out.append((min(values), sum(values), label, float(start)))
    return sorted(out, key=lambda r: (-r[0], -r[1], r[2], r[3]))


def check_terms(scores, terms):
    """Stop, in plain words, if any search term hasn't been scored yet."""
    known = {q for item in scores.values() for got in item.values() for q in got}
    unknown = [t for t in terms if t.removeprefix("no-") not in known]
    if unknown or not terms:
        sys.exit(f"Not scored yet: {', '.join(unknown) or 'nothing asked for'}. Scored: {', '.join(sorted(known)) or 'nothing, run tag first'}")


def passing(scores, labels, terms):
    """{(item id, moment start)} for every moment that `find` with these terms would accept: every term at 50% or more."""
    return {(labels[label]["id"], start) for worst, _, label, start in rank(scores, labels, terms) if worst >= .5}


def show_best(reel, terms, count=24):
    scores = load_scores(reel)
    check_terms(scores, terms)
    best, per_clip = [], {}
    for r in rank(scores, reel.labels, terms):
        if r[0] >= .5 and per_clip.get(r[2], 0) < 2:        # at most two moments a clip, so one long video can't fill the list
            per_clip[r[2]] = per_clip.get(r[2], 0) + 1
            best.append(r)
    best = best[:count]
    if not best:
        return print("Nothing scored above 50%.")
    used = {s["id"] for s in reel.shots}
    tiles = []
    for worst, _, label, start in best:
        item = reel.labels[label]
        print(f"{label}@{start:g}  {worst:.0%}{'  (clip already in the reel)' if item['id'] in used else ''}")
        if item["type"] == "photo":
            import cv2, numpy as np
            tiles.append(tile(cv2.imdecode(np.fromfile(str(reel.bundle / item["card"]), np.uint8), 1), label, 168, 298))
        else:
            tiles += grab(reel, item, [min(start + MOMENT / 2, item["dur"] - .1)], label, 168, 298)
    out = reel.work / "sheets" / "find.jpg"
    write_grid(tiles, 8, out)
    print(f"-> {out}")


def cmd_tag(reel, a):
    if score(reel, QUESTIONS, a):
        print("Search with `find`. Names:", ", ".join(QUESTIONS))


def question_name(question):
    return "q-" + re.sub(r"[^a-z0-9]+", "-", question.lower()).strip("-")[:58]


def cmd_ask(reel, a):
    question = " ".join(a.spots).strip()
    if not question:
        sys.exit('Give a yes/no question, e.g. ask "Is the sea in view?"')
    name, where = question_name(question), [t.lower() for t in a.where or []]
    scores, only = load_scores(reel), None
    if where:
        check_terms(scores, where)
        only = passing(scores, reel.labels, where)
        every = sum(len(moments(i)) for i in reel.labels.values())
        print(f"{len(only)} of {every} moments pass `find {' '.join(where)}`. Asking only about those. "
              f"All of them would be {dollars(cost(every))}.")
        if not only:
            return print("Nothing to ask about. Try a looser search.")
    if score(reel, {name: question}, a, only, scores):
        show_best(reel, [name] + where)


def cmd_find(reel, a):
    show_best(reel, [t.lower() for t in a.spots])


# ---------- where it stands ----------

def set_up_here():
    """{trip folder: its name in trips/} for every trip.json that names a folder."""
    found = {}
    for f in sorted((ROOT / "trips").glob("*/trip.json")):
        folder = json.loads(f.read_text(encoding="utf8")).get("folder")
        if folder:
            found[trip_folder(folder).resolve()] = f.parent.name
    return found


def cmd_trips(a):
    """Folders directly under TRIPS_ROOT that Wander has built. Looks one level down and no further."""
    root = trips_root()
    if not root.is_dir():
        sys.exit(f"Can't find TRIPS_ROOT. Tried: {root}\nIs the drive connected, and is its letter still the same?")
    here = set_up_here()
    # os.path.isfile is False, not an error, for folders Windows won't let us read
    built = [name for name in sorted(os.listdir(root), key=str.lower) if os.path.isfile(root / name / "_tripmap" / "trip.js")]
    for name in built:
        trip = here.get((root / name).resolve())
        small = "" if os.path.isdir(root / name / "_tripmap" / "media") else "  (no 720p copies yet: needs Wander's full build)"
        print(f"{name}  ->  {f'set up as trips/{trip}' if trip else 'not set up here yet'}{small}")
    print(f"{len(built)} built by Wander in {root}" if built else f"Nothing in {root} has been built by Wander yet.")


def cmd_status(reel, a):
    """Everything free to know about a reel, including one with no shots yet. Sends nothing anywhere."""
    videos = [i for k, i in reel.labels.items() if k[0] == "V"]
    total = sum(len(moments(i)) for i in reel.labels.values())
    todo = len(unscored(load_scores(reel), reel.labels, QUESTIONS))
    print(f"{reel.spec.get('title', reel.slug)}: {reel.spec['from']} to {reel.spec['to']}")
    print(f"Footage:  {len(videos)} videos ({sum(i['dur'] for i in videos) / 60:.0f} minutes), {len(reel.labels) - len(videos)} photos")
    print(f"Scored:   {total - todo} of {total} moments. Not scored: {todo}. To finish: {dollars(cost(todo))}" +
          (" (run tag once the cost is agreed)" if todo else ""))
    _, length = timeline(reel.shots)
    print(f"Shots:    {len(reel.shots)}, {length:g} seconds" if reel.shots else "Shots:    none yet")
    files = version_files(reel)
    if files:
        v = json.loads(files[-1].read_text(encoding="utf8"))
        same = "the current cut" if v["shots"] == reel.shots else "the cut has changed since (save to keep it)"
        print(f"Version:  {files[-1].stem} of {len(files)}, {v['saved']}, \"{v['note']}\". That's {same}")
    else:
        print("Version:  none saved yet")
    print("Silent:  ", build_state(reel))


def picture(shots):
    """Only what changes the picture or the sound. Editing a `why` or a label doesn't make a build out of date."""
    return [{k: s[k] for k in PICTURE if k in s} for s in shots]


PICTURE = ("id", "in", "d", "brighten", "sound")


def build_record(reel):
    return reel.out / f"{reel.slug}-built.json"


def build_state(reel):
    """Whether the silent video was built from the shots in reel.json, judged by the shots `build` recorded."""
    silent, record = reel.out / f"{reel.slug}-silent.mp4", build_record(reel)
    if not silent.exists():
        return "not built yet"
    if not record.exists():
        return "built before builds recorded their shots, so it can't tell. Run build to check (no re-cut needed)"
    built = json.loads(record.read_text(encoding="utf8"))
    if picture(built["shots"]) == picture(reel.shots):
        return f"up to date with the shots in reel.json (built {built['built']})"
    return f"built {built['built']} from different shots. Run cut and build again"


# ---------- edit ----------

def cmd_show(reel, a):
    marks, length = timeline(reel.shots)
    for n, (t, s) in enumerate(marks, 1):
        at = f"@{s['in']:g}" if "in" in s else ""
        print(f"{n:>2}  {t:>5g}s  {s['d']:g}s  {reel.names.get(s['id'], s['shot'])}{at}  {s['why']}")
    print(f"{len(reel.shots)} shots, {length:g} seconds")


def make_shot(reel, text, d, why):
    label, item, at = reel.spot(text)
    s = {"shot": label, "id": item["id"]}
    if at is not None:
        if at + d > item["dur"]:
            sys.exit(f"{label} ends at {item['dur']}s, so {d:g}s from {at:g} doesn't fit.")
        s["in"] = at
    return {**s, "d": d, "why": why}


def cmd_drop(reel, a):
    gone = reel.shots.pop(reel.number(a.spots[0]))
    reel.write()
    print("Dropped", gone["shot"])
    cmd_show(reel, a)


def cmd_move(reel, a):
    here, there = reel.number(a.spots[0]), reel.number(a.spots[1])
    reel.shots.insert(there, reel.shots.pop(here))
    reel.write()
    cmd_show(reel, a)


def cmd_swap(reel, a):
    if not a.why:
        sys.exit("Say why, with --why. STORY.md needs it.")
    n = reel.number(a.spots[0])
    reel.shots[n] = make_shot(reel, a.spots[1], a.d or reel.shots[n]["d"], a.why)
    reel.write()
    cmd_show(reel, a)


def cmd_add(reel, a):
    if not a.why:
        sys.exit("Say why, with --why. STORY.md needs it.")
    n = int(a.spots[0])
    if not 1 <= n <= len(reel.shots) + 1:
        sys.exit(f"Shot number must be 1 to {len(reel.shots) + 1}.")
    reel.shots.insert(n - 1, make_shot(reel, a.spots[1], a.d or 1.5, a.why))
    reel.spec["shots"] = reel.shots
    reel.write()
    cmd_show(reel, a)


def quick(reel, shots, names, out):
    """A small, silent, labelled video from Wander's copies. For judging, not posting."""
    import cv2, numpy as np
    w, h = 540, 960
    inputs, graph = [], ""
    for n, s in enumerate(shots):
        item = reel.by_id[s["id"]]
        if item["type"] == "photo":
            inputs += ["-loop", 1, "-framerate", 24, "-t", s["d"], "-i", reel.bundle / item["media"]]
            fit = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2"
        else:
            inputs += ["-ss", s["in"], "-t", s["d"], "-i", reel.bundle / item["media"]]
            fit = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        graph += f"[{n}:v]{fit},fps=24,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1,trim=duration={s['d']},setpts=PTS-STARTPTS[c{n}];"
    for n, name in enumerate(names):
        badge = np.zeros((64, 24 + 22 * len(name), 4), np.uint8)
        badge[:] = (0, 0, 0, 190)
        cv2.putText(badge, name, (12, 44), 0, 1.1, (255, 255, 255, 255), 2, cv2.LINE_AA)
        png = reel.work / f"badge-{n}.png"
        cv2.imencode(".png", badge)[1].tofile(str(png))
        inputs += ["-i", png]
        graph += f"[c{n}][{len(shots) + n}:v]overlay=16:16[v{n}];"
    graph += "".join(f"[v{n}]" for n in range(len(shots))) + f"concat=n={len(shots)}:v=1[v]"
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[v]", "-c:v", "libx264", "-preset", "ultrafast", "-crf", 26,
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", out)
    print(f"{sum(s['d'] for s in shots):g} seconds -> {out}")


def cmd_preview(reel, a):
    if off_beat(reel.shots):
        print("Note: not a multiple of half a second:", ", ".join(off_beat(reel.shots)))
    quick(reel, reel.shots, [str(n) for n in range(1, len(reel.shots) + 1)], reel.out / f"{reel.slug}-preview.mp4")


def cmd_try(reel, a):
    shots = [make_shot(reel, t, a.d or 2.0, "") for t in a.spots]
    quick(reel, shots, [chr(65 + n) + " " + s["shot"] for n, s in enumerate(shots)], reel.out / f"{reel.slug}-options.mp4")


def version_files(reel):
    return sorted((reel.dir / "versions").glob("v*.json"), key=lambda p: int(p.stem[1:]))


def save_version(reel, note):
    files = version_files(reel)
    if files and json.loads(files[-1].read_text(encoding="utf8"))["shots"] == reel.shots:
        return files[-1].stem
    path = reel.dir / "versions" / f"v{int(files[-1].stem[1:]) + 1 if files else 1}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"note": note, "saved": datetime.date.today().isoformat(), "shots": reel.shots}, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf8", newline="\n")
    return path.stem


def cmd_save(reel, a):
    print("Saved as", save_version(reel, " ".join(a.spots) or "no note"))


def cmd_versions(reel, a):
    for f in version_files(reel):
        v = json.loads(f.read_text(encoding="utf8"))
        here = "  <- current" if v["shots"] == reel.shots else ""
        print(f"{f.stem}  {v['saved']}  {len(v['shots'])} shots, {timeline(v['shots'])[1]:g}s  {v['note']}{here}")


def cmd_restore(reel, a):
    path = reel.dir / "versions" / f"v{a.spots[0].lstrip('v')}.json"
    if not path.exists():
        sys.exit(f"No {path.stem}.")
    wanted = json.loads(path.read_text(encoding="utf8"))["shots"]
    print("Kept what you had as", save_version(reel, f"before going back to {path.stem}"))
    reel.spec["shots"] = reel.shots = wanted
    reel.write()
    cmd_show(reel, a)


# ---------- 2. cut and build ----------

def clip_path(reel, s):
    return reel.work / "clips" / f"{s['id']}_{s.get('in', 0)}_{s['d']}.mp4"


def cut_video(reel, s, out):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS}"
    if s.get("brighten"):
        vf += f",eq=gamma={s['brighten']}"
    af = f"loudnorm=I=-18:TP=-2,aresample=48000,afade=t=in:d=0.06,afade=t=out:st={s['d'] - .06:.2f}:d=0.06"
    ffmpeg("-ss", s["in"], "-t", s["d"], "-i", reel.original(reel.item(s)), "-map", "0:v:0", "-map", "0:a:0",
           "-vf", vf + ",format=yuv420p", "-af", af, "-ac", 2, "-c:v", "libx264", "-crf", 17, "-preset", "fast",
           "-c:a", "aac", "-b:a", "192k", out)


def cut_photo(reel, s, out):
    """The whole photo over a blurred copy of itself, with a slow zoom. `sound` borrows audio from a video."""
    from PIL import Image, ImageFilter, ImageOps
    im = ImageOps.exif_transpose(Image.open(reel.original(reel.item(s)))).convert("RGB")
    page = ImageOps.fit(im, (W, H)).filter(ImageFilter.GaussianBlur(40)).point(lambda v: int(v * .55))
    front = ImageOps.contain(im, (W, H), Image.LANCZOS)
    page.paste(front, ((W - front.width) // 2, (H - front.height) // 2))
    still = out.with_suffix(".png")
    page.save(still)
    if s.get("sound"):
        sound = ["-ss", s["sound"]["in"], "-t", s["d"], "-i", reel.original(reel.by_id[s["sound"]["id"]])]
    else:
        sound = ["-f", "lavfi", "-t", s["d"], "-i", "anullsrc=r=48000:cl=stereo"]
    zoom = f"scale={W * 2}:{H * 2},zoompan=z='1+0.0006*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p"
    ffmpeg("-loop", 1, "-framerate", FPS, "-t", s["d"], "-i", still, *sound, "-map", "0:v:0", "-map", "1:a:0", "-vf", zoom,
           "-af", "aresample=48000" + (",loudnorm=I=-18:TP=-2,aresample=48000" if s.get("sound") else ""), "-ac", 2,
           "-c:v", "libx264", "-crf", 17, "-preset", "fast", "-c:a", "aac", "-b:a", "192k", out)


def cmd_cut(reel, a):
    """Skips shots already cut, so it is safe to stop and re-run."""
    def one(s):
        final = clip_path(reel, s)
        if final.exists():
            return
        part = final.with_name("part-" + final.name)
        (cut_photo if reel.item(s)["type"] == "photo" else cut_video)(reel, s, part)
        os.replace(part, final)
        print("cut", s["shot"], flush=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, reel.shots))


def cmd_build(reel, a):
    missing = [s["shot"] for s in reel.shots if not clip_path(reel, s).exists()]
    if missing:
        sys.exit(f"Run `cut` first. Missing: {', '.join(missing)}")
    if off_beat(reel.shots):
        print("Warning: not a multiple of half a second, so music won't line up:", ", ".join(off_beat(reel.shots)))
    _, length = timeline(reel.shots)
    inputs, graph = [], ""
    for n, s in enumerate(reel.shots):
        inputs += ["-i", clip_path(reel, s)]
        graph += (f"[{n}:v]trim=duration={s['d']},setpts=PTS-STARTPTS,setsar=1[v{n}];"
                  f"[{n}:a]apad,atrim=duration={s['d']},asetpts=PTS-STARTPTS[a{n}];")
    graph += "".join(f"[v{n}][a{n}]" for n in range(len(reel.shots))) + f"concat=n={len(reel.shots)}:v=1:a=1[v][j];"
    graph += f"[j]alimiter=limit=0.8,afade=t=out:st={length - 1.5}:d=1.5[a]"
    natural, silent = reel.out / f"{reel.slug}-natural.mp4", reel.out / f"{reel.slug}-silent.mp4"
    ffmpeg(*inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-r", FPS, "-c:v", "libx264", "-crf", 19,
           "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", natural)
    ffmpeg("-i", natural, "-map", "0:v", "-c", "copy", "-movflags", "+faststart", silent)
    record_build(reel)
    print(f"{length:g} seconds -> {silent.name}, {natural.name}")


def record_build(reel):
    """Keep the shots this build used, so `status` can compare shots rather than file times."""
    build_record(reel).write_text(json.dumps({"built": datetime.datetime.now().isoformat(timespec="seconds"), "shots": reel.shots},
                                             indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")


def cmd_cover(reel, a):
    c = reel.spec["cover"]
    out = reel.out / f"{reel.slug}-cover.jpg"
    ffmpeg("-ss", c["in"], "-i", reel.original(reel.by_id[c["id"]]), "-frames:v", 1, "-vf",
           f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}", "-q:v", 2, out)
    print(out.name)


# ---------- 3. music ----------

def find_audio(reply):
    """The last audio block in a Gemini Interactions reply."""
    blocks = [b for step in reply.get("steps") or [] if step.get("type") == "model_output" for b in step.get("content") or []]
    audio = [b["data"] for b in blocks if b.get("type") == "audio" and b.get("data")]
    return audio[-1] if audio else (reply.get("output_audio") or {}).get("data")


def cmd_compose(reel, a):
    """One Lyria track per entry in reel.json `music`. Never regenerates a track that exists."""
    todo = {k: p for k, p in reel.spec.get("music", {}).items() if not list(reel.tracks.glob(k + ".*"))}
    if not todo:
        return print("Every track already exists.")
    key = agree(f"{len(todo)} Lyria tracks ({', '.join(todo)})", len(todo) * LYRIA_USD, a)
    if not key:
        return
    for name, prompt in todo.items():
        data = find_audio(post("https://generativelanguage.googleapis.com/v1beta/interactions", {"model": LYRIA, "input": prompt}, key))
        if not data:
            sys.exit(f"Lyria replied without audio for {name}. Stopping before spending more.")
        audio = base64.b64decode(data)
        path = reel.tracks / (name + (".wav" if audio[:4] == b"RIFF" else ".mp3"))
        path.write_bytes(audio)
        path.with_suffix(".txt").write_text(prompt + "\n", encoding="utf8")
        print("made", path.name)


def cmd_music(reel, a):
    """Puts each track under the silent reel: trimmed to length, levelled, faded out.

    `music_start` in reel.json skips seconds at the start of a track, e.g. {"laid-back": 1.25}, to line up the beat."""
    _, length = timeline(reel.shots)
    tracks = [t for t in sorted(reel.tracks.iterdir()) if t.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg", ".flac")]
    if not tracks:
        sys.exit(f"No tracks yet. Run `compose`, or drop any audio file into {reel.tracks}")
    for t in tracks:
        out = reel.out / f"{reel.slug}-{t.stem}.mp4"
        af = f"apad,atrim=duration={length},loudnorm=I=-14:TP=-1.5,aresample=48000,afade=t=out:st={length - 1.5}:d=1.5"
        start = reel.spec.get("music_start", {}).get(t.stem, 0)
        ffmpeg("-i", reel.out / f"{reel.slug}-silent.mp4", "-ss", start, "-i", t, "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-af", af,
               "-ac", 2, "-c:a", "aac", "-b:a", "192k", "-t", length, "-movflags", "+faststart", out)
        print(out.name)


# ---------- 4. explain ----------

def cmd_story(reel, a):
    """STORY.md (committed) and a numbered storyboard picture (not committed)."""
    import cv2
    spec, (marks, length) = reel.spec, timeline(reel.shots)
    videos = [i for k, i in reel.labels.items() if k[0] == "V"]
    md = [f"# How \"{spec['title']}\" was made", "", "_Written by `reel.py story` from `reel.json`. Edit that file, not this one._", "",
          spec["story"], "", "## In numbers", "",
          f"- **Looked through:** {len(videos)} videos ({sum(i['dur'] for i in videos) / 60:.0f} minutes) and {len(reel.labels) - len(videos)} photos, {spec['from']} to {spec['to']}",
          *[f"- {x}" for x in spec.get("process", [])],
          f"- **Used:** {len(reel.shots)} shots, {length:g} seconds", "", "## Shot by shot", "",
          "| # | In the reel | From | At | Why it's here |", "|---|---|---|---|---|"]
    tiles = []
    for n, (t, s) in enumerate(marks, 1):
        i = reel.item(s)
        at = f"{int(s['in'] // 60)}:{s['in'] % 60:04.1f}" if "in" in s else "photo"
        md.append(f"| {n} | {t:g} to {t + s['d']:g}s | `{i['orig']}` ({s['shot']}) | {at} | {s['why']} |")
        cap = cv2.VideoCapture(str(clip_path(reel, s)))
        cap.set(cv2.CAP_PROP_POS_MSEC, s["d"] * 500)
        ok, frame = cap.read()
        if ok:
            tiles.append(tile(frame, f"{n}. {t:g}s  {s['shot']}", 216, 384))
    for title, key in (("What I left out, and why", "left_out"), ("What I could have missed", "blind_spots")):
        if spec.get(key):
            md += ["", f"## {title}", "", *[f"- {x}" for x in spec[key]]]
    md += ["", "## Change it", "", "Each shot is one entry in `reel.json`: `in` is where it starts in the original, `d` is how long it lasts. "
           "Reorder, trim or delete entries, then run `cut`, `build`, `music` and `story` again.", ""]
    (reel.dir / "STORY.md").write_text("\n".join(md), encoding="utf8", newline="\n")
    write_grid(tiles, 5, reel.out / f"{reel.slug}-storyboard.jpg")
    print("STORY.md and storyboard written")


# Commands that only read and write JSON, so they need neither FFmpeg nor the image libraries.
NO_SETUP = {"status", "show", "versions", "save", "restore", "drop", "move", "swap", "add", "trips", "backup"}


# ---------- 5. keep ----------

def backup_files(root):
    """(file, path relative to root) for everything worth keeping: all of trips/, and each trip's scores, which cost money."""
    files = [f for f in (root / "trips").rglob("*") if f.is_file()] + list((root / "work").glob("*/scores.json"))
    return [(f, f.relative_to(root)) for f in sorted(files)]


def inside(path, folder):
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def backup(root, dest, trip_folders=()):
    """Copy what's new or changed to dest, then check every copy byte for byte. Never deletes anything, here or there.

    Returns (copied, unchanged). Refuses a destination inside this repo or inside a trip folder, which is read-only."""
    dest = Path(dest)
    if inside(dest, root):
        sys.exit(f"{dest} is inside this repo. Choose a folder outside it.")
    for folder in trip_folders:
        if inside(dest, folder):
            sys.exit(f"{dest} is inside the trip folder {folder}, which is only ever read. Choose a folder outside it.")
    copied = unchanged = 0
    for src, rel in backup_files(root):
        target = dest / rel
        want = sha256(src)
        if target.exists() and target.stat().st_size == src.stat().st_size and sha256(target) == want:
            unchanged += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        shutil.copy2(src, part)
        if sha256(part) != want:
            part.unlink()
            sys.exit(f"The copy of {rel.as_posix()} didn't match. Nothing of it was kept. Check the drive and run backup again.")
        os.replace(part, target)
        copied += 1
    return copied, unchanged


def cmd_backup(a):
    dest = os.environ.get("BACKUP_DIR") or sys.exit("Add BACKUP_DIR to .env first: a folder outside this repo and outside your trip folders, "
                                                    "ideally on another drive.")
    if not Path(dest).anchor or not Path(Path(dest).anchor).exists():
        sys.exit(f"Can't reach {dest}. Is the drive connected?")
    copied, unchanged = backup(ROOT, dest, set_up_here())
    print(f"Backed up to {dest}: {copied} copied, {unchanged} already there. Every copy checked byte for byte. "
          "Nothing is ever deleted from the backup.")


def check_setup():
    """Say what's missing in plain words, before any work or cost."""
    missing = [m for m in ("cv2", "numpy", "PIL") if importlib.util.find_spec(m) is None]
    if missing:
        sys.exit("Some Python libraries aren't installed yet. Run this once, then try again:\n"
                 "    python -m pip install -r requirements.txt")
    if not shutil.which("ffmpeg"):
        sys.exit("FFmpeg isn't on the PATH. Install it, open a new terminal and try again.")


def main():
    load_env()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=[k[4:] for k in globals() if k.startswith("cmd_")], metavar="command")
    p.add_argument("reel", nargs="?", help="<trip>/<reel>, as in the trips folder")
    p.add_argument("spots", nargs="*", help="see above")
    p.add_argument("--d", type=float, help="shot length in seconds")
    p.add_argument("--why", help="the reason for a shot")
    p.add_argument("--limit", type=int, help="tag, ask: only the first N moments")
    p.add_argument("--where", nargs="+", metavar="TERM", help="ask: only moments that pass this search, as in find")
    p.add_argument("--yes", action="store_true", help="paid commands: the user has already agreed to this cost")
    a = p.parse_args()
    if a.command in ("trips", "backup"):
        return globals()["cmd_" + a.command](a)
    if not a.reel:
        p.error(f"{a.command} needs a <trip>/<reel>, such as lisbon-2025/alfama")
    need = {"look": 1, "close": 1, "ask": 1, "find": 1, "drop": 1, "move": 2, "swap": 2, "add": 2, "try": 1, "restore": 1}.get(a.command, 0)
    if len(a.spots) < need:
        p.error(f"{a.command} needs more. See python reel.py --help")
    if a.command not in NO_SETUP:
        check_setup()
    globals()["cmd_" + a.command](Reel(a.reel), a)


if __name__ == "__main__":
    main()
