#!/usr/bin/env python3
"""The quick half of the copy check: things a computer can count.

  copy_check.py DRAFT [--rules my-rules.txt] [--phone 3]

Plain Python 3.9+, nothing to install, nothing leaves the computer.
FIX = change it. LOOK = decide. It never judges if the copy is good. That's the reader's job.

my-rules.txt, one rule per line:   never: cheap      (a word or phrase you don't use)
                                   ok: unlock        (a flagged word that is fine for you)
"""
import argparse
import re
import sys
from pathlib import Path

# Words and moves that make copy sound machine-written when they pile up.
STIFF = ("delve", "tapestry", "testament to", "game-changer", "game changer", "ever-evolving", "ever-changing",
         "fast-paced world", "in today's world", "digital landscape", "seamless", "seamlessly", "effortlessly",
         "unlock", "unleash", "elevate your", "supercharge", "skyrocket", "harness the power", "cutting-edge",
         "look no further", "embark on", "robust", "holistic", "leverage", "utilize", "synergy", "transformative",
         "dive in", "deep dive", "at the end of the day", "it's important to note", "whether you're a", "crucial",
         "pivotal", "foster", "navigate the", "empower", "revolutionize", "the best part?", "here's the thing")
MOVES = (
    (r"\b(?:it|this|that)(?:'s| is)(?: not|n't) (?:just |only |about )?[^.!?\n]{2,60}[.,;] ?(?:it|this|that)(?:'s| is)\b",
     '"It\'s not this, it\'s that" setup. Say what it is.'),
    (r"\bnot (?:just|only) [^.!?\n]{2,60}\bbut\b", '"Not just this, but that" setup. Say what it is.'),
    (r"(?:^|(?<=[.!?] ))No [\w' -]{2,30}\. No [\w' -]{2,30}\.", '"No this. No that." list. One plain sentence is stronger.'),
    (r"(?:^|(?<=[.!?] ))(?:The result|The truth|The secret|The catch|Spoiler)[?:]", "Drum-roll opener. Go straight to the point."),
)
HOLES = r"\[[^\]\n]{1,40}\](?!\()|\{\{[^}\n]*\}\}|\bX{2,}\b|\bTBD\b|\bTODO\b|lorem ipsum|\bINSERT\b"


def paragraphs(text):
    """(line number, paragraph)"""
    out, start, buf = [], 0, []
    for n, line in enumerate(text.split("\n") + [""], 1):
        if line.strip():
            start = start or n
            buf.append(line.strip())
        elif buf:
            out.append((start, " ".join(buf)))
            start, buf = 0, []
    return out


def check(text, never=(), ok=(), limit=3):
    text = text.replace("’", "'").replace("“", '"').replace("”", '"')
    found = []
    line = lambda at: text.count("\n", 0, at) + 1
    for m in re.finditer(HOLES, text, re.I):
        found.append(("FIX", line(m.start()), f'unfinished: "{m[0]}"'))
    for w in never:
        for m in re.finditer(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I):
            found.append(("FIX", line(m.start()), f'on your never list: "{m[0]}"'))
    for m in re.finditer(r"\b(\w+) \1\b", text, re.I):
        if m[1].lower() not in ("had", "that", "so", "very", "really", "no", "yes"):
            found.append(("FIX", line(m.start()), f'repeated word: "{m[0]}"'))
    hits = [(m.start(), w) for w in STIFF if w not in ok
            for m in re.finditer(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I)]
    for at, w in hits:
        found.append(("LOOK", line(at), f'sounds machine-written: "{w}"'))
    for pattern, why in MOVES:
        for m in re.finditer(pattern, text, re.I | re.M):
            found.append(("LOOK", line(m.start()), f'{why} "{m[0].strip()[:70]}"'))
    dashes = text.count("\u2014")
    if dashes > 2:
        found.append(("LOOK", line(text.index("\u2014")), f"{dashes} long dashes. A lot of them reads as AI to many people."))
    for n, p in paragraphs(text):
        if re.match(r"[#>|\-*\d]", p):
            continue
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", p) if s]
        if len(sentences) > limit:
            found.append(("LOOK", n, f"{len(sentences)} sentences in one block. Hard to scan on a phone. Break it up, don't cut it."))
        for s in sentences:
            if len(s.split()) > 32:
                found.append(("LOOK", n, f'{len(s.split())} words in one sentence: "{s[:60]}..."'))
    you, me = len(re.findall(r"\byou(?:r|rs|'\w+)?\b", text, re.I)), len(re.findall(r"\b(?:I|we|our|my)(?:'\w+)?\b", text))
    if me > you * 1.5 and me > 4:
        found.append(("LOOK", 1, f'"I/we/our" {me} times, "you/your" {you} times. Fine for a story. For selling, turn it toward the reader.'))
    found.sort(key=lambda x: (x[0] != "FIX", x[1]))
    return found


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("draft")
    p.add_argument("--rules")
    p.add_argument("--phone", type=int, default=3, help="most sentences in one block")
    a = p.parse_args()
    never, ok = [], []
    if a.rules:
        for row in Path(a.rules).read_text(encoding="utf-8").splitlines():
            kind, _, word = row.partition(":")
            if word.strip() and kind.strip().lower() in ("never", "ok"):
                (never if kind.strip().lower() == "never" else ok).append(word.strip().lower())
    text = Path(a.draft).read_text(encoding="utf-8-sig")
    if not text.strip():
        sys.exit("STOPPED: the draft is empty.")
    found = check(text, never, ok, a.phone)
    for kind, n, why in found:
        print(f"{kind}  line {n}: {why}")
    fixes = sum(f[0] == "FIX" for f in found)
    print(f"\n{fixes} to fix, {len(found) - fixes} to look at. Now do the reader's half.")
    sys.exit(1 if fixes else 0)


if __name__ == "__main__":
    main()
