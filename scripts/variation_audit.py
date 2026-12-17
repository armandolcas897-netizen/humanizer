#!/usr/bin/env python3
"""Variation audit for long papers.

AI detectors score how predictable and how evenly paced a text is. This script
measures similar things so you can see where a draft is too uniform.

Usage:
  python3 -I variation_audit.py draft.md
  python3 -I variation_audit.py draft.md --profile my_profile.json

Reads .md, .txt, and .docx. Without --profile it only checks for very even
rhythm. With a profile (built by calibrate_profile.py from the writer's own
papers) it also checks sentence length against the writer's habits.
"""
import json
import re
import statistics
import sys
import zipfile
from collections import Counter
from pathlib import Path

SENT_SPLIT = re.compile(r"(?<=[.!?])[\"')\]”]*\s+(?=[A-Z\"'(“])")
STOCK_OPENERS = {
    "additionally", "moreover", "furthermore", "overall", "ultimately",
    "in conclusion", "however", "therefore", "thus", "consequently",
}
WRAP_UP = re.compile(
    r"\b(this (shows|highlights|demonstrates|illustrates|reveals|suggests)|"
    r"these (findings|results|examples)|in (short|summary|essence)|"
    r"ultimately|overall)\b",
    re.I,
)


def read_text(path):
    p = Path(path)
    if p.suffix.lower() == ".docx":
        with zipfile.ZipFile(p) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
        paras = re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL)
        return "\n\n".join("".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", x, re.DOTALL)) for x in paras)
    if p.suffix.lower() == ".pdf":
        sys.exit("Save the draft as .docx, .md, or .txt first. PDFs lose paragraph breaks.")
    return p.read_text(encoding="utf-8", errors="ignore")


def paragraphs(text):
    out = []
    for block in re.split(r"\n\s*\n", text):
        block = " ".join(block.split())
        if block and not block.startswith("#"):
            out.append(block)
    return out


def sentences(par):
    return [s.strip() for s in SENT_SPLIT.split(par) if s.strip()]


def wc(s):
    return len(re.findall(r"[A-Za-z0-9'’-]+", s))


def main(path, profile_path=None):
    profile = json.loads(Path(profile_path).read_text()) if profile_path else None
    pars = paragraphs(read_text(path))
    all_len, par_sent_counts = [], []
    openers, par_openers, closers, flags = Counter(), Counter(), [], []

    for i, p in enumerate(pars, 1):
        sents = sentences(p)
        lens = [wc(s) for s in sents]
        if not lens:
            continue
        all_len += lens
        par_sent_counts.append(len(sents))
        for s in sents:
            openers[s.split()[0].lower().strip(",")] += 1
        par_openers[" ".join(p.split()[:2]).lower().strip(",.")] += 1
        closers.append(sents[-1])
        if len(sents) >= 4 and statistics.pstdev(lens) < 4:
            flags.append(f"paragraph {i}: {len(sents)} sentences of about the same length")
        if p.split()[0].lower().strip(",") in STOCK_OPENERS:
            flags.append(f"paragraph {i}: opens with stock transition '{p.split()[0]}'")

    n = len(all_len)
    if n < 5:
        sys.exit("Not enough text to audit.")
    mean = statistics.mean(all_len)
    sd = statistics.pstdev(all_len)
    short = sum(1 for x in all_len if x <= 8) / n
    long_ = sum(1 for x in all_len if x >= 28) / n
    mid = sum(1 for x in all_len if 15 <= x <= 25) / n

    print(f"Paragraphs: {len(pars)}   Sentences: {n}   Words/sentence: mean {mean:.1f}, sd {sd:.1f}")
    print(f"Sentence length mix: short(<=8) {short:.0%}   long(>=28) {long_:.0%}   mid(15-25) {mid:.0%}")
    print(f"Sentences per paragraph: min {min(par_sent_counts)}, max {max(par_sent_counts)}, "
          f"sd {statistics.pstdev(par_sent_counts):.1f}")

    if profile:
        if not profile["mean_min"] <= mean <= profile["mean_max"]:
            flags.append(f"mean sentence length is {mean:.1f}; the writer's papers run "
                         f"{profile['mean_min']} to {profile['mean_max']}")
        if long_ < profile["long_min"]:
            flags.append(f"only {long_:.0%} of sentences are 28+ words; the writer's papers have at least {profile['long_min']:.0%}")
        if short > profile["short_max"]:
            flags.append(f"{short:.0%} of sentences are 8 words or fewer; the writer's papers have at most {profile['short_max']:.0%}")
        if max(all_len) > profile["max_sentence"]:
            flags.append(f"longest sentence is {max(all_len)} words; split anything past {profile['max_sentence']}")
    else:
        if sd < 6:
            flags.append(f"sentence-length sd is {sd:.1f}; the rhythm is very even")
        if mid > 0.6:
            flags.append(f"{mid:.0%} of sentences sit in the 15-25 word band")

    if statistics.pstdev(par_sent_counts) < 1.2:
        flags.append("paragraphs are nearly the same size; mix short and long paragraphs")
    for w, c in openers.most_common(5):
        if c / n > 0.12 and w:
            flags.append(f"{c / n:.0%} of sentences start with '{w}'")
    for w, c in par_openers.most_common(3):
        if c > 2:
            flags.append(f"{c} paragraphs start with '{w}'")
    wrap = sum(1 for c in closers if WRAP_UP.search(c))
    if closers and wrap / len(closers) > 0.3:
        flags.append(f"{wrap}/{len(closers)} paragraphs end with a wrap-up sentence; end some on a fact")

    print("\nFlags:" if flags else "\nNo uniformity flags.")
    for f in flags:
        print(" -", f)


if __name__ == "__main__":
    args = sys.argv[1:]
    prof = None
    if "--profile" in args:
        i = args.index("--profile")
        prof = args[i + 1] if i + 1 < len(args) else None
        del args[i : i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    main(args[0], prof)
