"""Keeps private things out of this public repo.

- Nothing under trips/, no media and no .env is ever tracked.
- If trips/private-words.txt exists (it is gitignored), no tracked file contains any word on it.
  One word or phrase per line, matched as whole words. Smart case: an entry with a capital letter is
  case-sensitive, an all-lowercase one matches any case. Lines starting with # are comments.
  Without the list (as on GitHub's runners) that test is skipped.
"""
import re, shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORDS = ROOT / "trips" / "private-words.txt"
MEDIA = {".mp4", ".mov", ".jpg", ".jpeg", ".png", ".heic", ".mp3", ".wav", ".m4a"}


def tracked():
    if not shutil.which("git"):
        raise unittest.SkipTest("git isn't installed")
    r = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True)
    if r.returncode:
        raise unittest.SkipTest("not a git checkout")
    return [p for p in r.stdout.decode("utf8").split("\0") if p]


def pattern(entry):
    """A regex for one list entry: whole words, smart case, any run of spaces."""
    body = r"\s+".join(re.escape(part) for part in entry.split())
    left = r"(?<!\w)" if re.match(r"\w", entry) else ""
    right = r"(?!\w)" if re.search(r"\w$", entry) else ""
    return re.compile(left + body + right, 0 if entry != entry.lower() else re.IGNORECASE)


def load_words(text):
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


class Tracked(unittest.TestCase):
    def test_no_private_data_is_tracked(self):
        bad = [p for p in tracked() if p.startswith("trips/") or p.startswith("work/") or Path(p).suffix.lower() in MEDIA
               or Path(p).name == ".env"]
        self.assertEqual(bad, [], "These must stay out of git")

    def test_no_private_words(self):
        if not WORDS.exists():
            self.skipTest("no trips/private-words.txt")
        checks = [(w, pattern(w)) for w in load_words(WORDS.read_text(encoding="utf8"))]
        hits = []
        for path in tracked():
            data = (ROOT / path).read_bytes() if (ROOT / path).is_file() else b""
            if b"\0" in data[:4096]:
                continue                                   # binary
            for n, line in enumerate(data.decode("utf8", errors="replace").splitlines(), 1):
                hits += [f"{path}:{n}: {w!r}" for w, rx in checks if rx.search(line)]
        self.assertEqual(hits, [], "Private words in tracked files")


class Matching(unittest.TestCase):
    def test_smart_case_whole_words(self):
        self.assertTrue(pattern("Sam").search("Ask Sam first"))
        self.assertFalse(pattern("Sam").search("sam, a sample, the same"))
        self.assertTrue(pattern("sintra road").search("Sintra  Road reel"))
        self.assertFalse(pattern("sin").search("a single"))
        self.assertTrue(pattern("C:\\Users\\").search("cd C:\\Users\\someone"))

    def test_comments_and_blanks_are_ignored(self):
        self.assertEqual(load_words("# me\n\nSam\n  # x\nsintra road\n"), ["Sam", "sintra road"])


if __name__ == "__main__":
    unittest.main()
