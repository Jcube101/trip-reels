"""trip-reels: turn a Wander trip folder into short vertical reels.

    python reel.py sheets thailand-2026/bangkok            numbered frame sheets of every video and photo
    python reel.py close  thailand-2026/bangkok V18@128    close-up strips: 12 frames from that second on
    python reel.py cut    thailand-2026/bangkok            cut the chosen shots from the originals
    python reel.py build  thailand-2026/bangkok            join them: a silent reel and a natural-sound reel
    python reel.py cover  thailand-2026/bangkok            cover image
    python reel.py compose thailand-2026/bangkok           make the music with Lyria (paid; asks first)
    python reel.py music  thailand-2026/bangkok            one finished reel per track in the music folder
    python reel.py story  thailand-2026/bangkok            STORY.md: how the reel was made, shot by shot

The trip folder is only ever read. Everything written goes to trips/<trip>/<reel>/ and work/.
"""
import argparse, base64, json, os, subprocess, sys, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FPS = "24000/1001"          # what the DJI Pocket 4P records
W, H = 1080, 1920           # Instagram Reels
BEAT = 0.5                  # seconds; shot lengths are multiples of this, so 120 BPM music fits every cut
LYRIA = "lyria-4"
LYRIA_USD = 0.10            # per track, checked 1 Jan 2027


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


class Reel:
    def __init__(self, name):
        trip, _, reel = name.replace("\\", "/").strip("/").partition("/")
        self.name, self.slug = name, reel
        self.dir = ROOT / "trips" / trip / reel
        self.trip = json.loads((ROOT / "trips" / trip / "trip.json").read_text(encoding="utf8"))
        self.spec = json.loads((self.dir / "reel.json").read_text(encoding="utf8"))
        self.shots = self.spec.get("shots", [])
        self.src = Path(os.environ.get("TRIP_DIR") or self.trip["folder"])
        self.bundle = self.src / "_tripmap"
        if not (self.bundle / "trip.js").exists():
            sys.exit(f"Can't find Wander's files in {self.bundle}. Is the drive connected? Has Wander been run on this trip?")
        self.items = parse_trip_js((self.bundle / "trip.js").read_text(encoding="utf8"))["items"]
        fixes = self.src / "overrides.json"
        archived = set()
        if fixes.exists():
            fixes = json.loads(fixes.read_text(encoding="utf8")).get("overrides", {})
            archived = {k.replace("\\", "/") for k, v in fixes.items() if v and v.get("archived")}
        self.labels = number_items(self.items, self.spec["from"], self.spec["to"], archived)
        self.by_id = {i["id"]: i for i in self.items}
        self.work = ROOT / "work" / trip / reel
        self.out = self.dir / "out"
        self.tracks = self.dir / "music"
        for d in (self.work / "clips", self.work / "sheets", self.out, self.tracks):
            d.mkdir(parents=True, exist_ok=True)

    def item(self, shot):
        return self.by_id[shot["id"]]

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
        label, _, t = spot.partition("@")
        rows += [grab(reel, reel.labels[label], [float(t) + .4 * k for k in range(12)], label, 126, 224)]
    import numpy as np
    for r in rows:
        r.extend(np.zeros((224, 126, 3), np.uint8) for _ in range(12 - len(r)))
    for n in range(0, len(rows), 7):
        write_grid([t for r in rows[n:n + 7] for t in r], 12, reel.work / "sheets" / f"close-{n // 7}.jpg")
    print(f"{len(rows)} close-ups -> {reel.work / 'sheets'}")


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
    print(f"{length:g} seconds -> {silent.name}, {natural.name}")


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
    key = os.environ.get("GEMINI_API_KEY") or sys.exit("Add GEMINI_API_KEY to .env first (paid tier).")
    print(f"{len(todo)} tracks ({', '.join(todo)}), about ${len(todo) * LYRIA_USD:.2f}.")
    if not a.yes and input("Make them? [y/N] ").strip().lower() != "y":
        return print("Nothing made, nothing spent.")
    for name, prompt in todo.items():
        request = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/interactions",
                                         json.dumps({"model": LYRIA, "input": prompt}).encode(),
                                         {"x-goog-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                data = find_audio(json.load(reply))
        except urllib.error.HTTPError as e:
            sys.exit(f"Lyria said {e.code} for {name}: {e.read().decode(errors='replace')[:500]}")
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


def main():
    load_env()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["sheets", "close", "cut", "build", "cover", "compose", "music", "story"])
    p.add_argument("reel", help="<trip>/<reel>, as in the trips folder")
    p.add_argument("spots", nargs="*", help="close only: V18@128 means video V18 from second 128")
    p.add_argument("--yes", action="store_true", help="compose only: skip the cost question")
    a = p.parse_args()
    globals()["cmd_" + a.command](Reel(a.reel), a)


if __name__ == "__main__":
    main()
