#!/usr/bin/env python3
"""Build a sentence-length profile from a writer's own papers.

Usage:
  python3 -I calibrate_profile.py --out my_profile.json paper1.docx paper2.pdf paper3.md

Reads .md, .txt, .docx, and .pdf (PDF needs the `pdftotext` tool). Use 2 to 5
papers that the writer wrote alone, at least 1,500 words in total. The profile
is a small JSON file that variation_audit.py reads with --profile.
"""
import json
import re
import shutil
import statistics
import subprocess
import sys
import zipfile
from pathlib import Path

SENT_SPLIT = re.compile(r"(?<=[.!?])[\"')\]”]*\s+(?=[A-Z\"'(“])")
REF_HEADING = re.compile(r"\b(References|Works Cited|Bibliography)\b")


def read_text(path):
    p = Path(path)
    ext = p.suffix.lower()
    if ext in (".md", ".txt"):
        return p.read_text(encoding="utf-8", errors="ignore")
    if ext == ".docx":
        with zipfile.ZipFile(p) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
        paras = re.findall(r"<w:p[ >].*?</w:p>", xml, re.DOTALL)
        out = []
        for para in paras:
            text = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", para, re.DOTALL))
            out.append(text)
        return "\n".join(out)
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("PDF support needs pdftotext. Install poppler, or save the paper as .docx or .md.")
        r = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True)
        return r.stdout
    sys.exit(f"Unsupported file type: {p.name}")


def sentence_lengths(text):
    text = re.sub(r"\s+", " ", text)
    # Drop the reference list: it is not the writer's prose.
    m = REF_HEADING.search(text[len(text) // 2 :])
    if m:
        text = text[: len(text) // 2 + m.start()]
    sents = [s for s in SENT_SPLIT.split(text) if len(s.split()) > 3]
    return [len(s.split()) for s in sents]


def main(argv):
    out = "my_profile.json"
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        del argv[i : i + 2]
    files = argv
    if not files:
        sys.exit(__doc__)

    per_file, all_lens = [], []
    for f in files:
        lens = sentence_lengths(read_text(f))
        if len(lens) < 10:
            print(f"Skipping {f}: fewer than 10 sentences found")
            continue
        n = len(lens)
        stats = {
            "file": Path(f).name,
            "sentences": n,
            "mean": statistics.mean(lens),
            "long": sum(1 for x in lens if x >= 28) / n,
            "short": sum(1 for x in lens if x <= 8) / n,
        }
        per_file.append(stats)
        all_lens += lens
        print(f"{stats['file']}: {n} sentences, mean {stats['mean']:.1f}, "
              f"{stats['long']:.0%} long (28+), {stats['short']:.0%} short (8 or fewer)")

    if not per_file:
        sys.exit("No usable samples.")
    words = sum(all_lens)
    if words < 1500:
        print(f"Warning: only about {words} words of sentences found. A profile from this little text is unreliable.")

    ordered = sorted(all_lens)
    p95 = ordered[int(0.95 * (len(ordered) - 1))]
    profile = {
        "mean_min": round(min(s["mean"] for s in per_file) - 3, 1),
        "mean_max": round(max(s["mean"] for s in per_file) + 3, 1),
        "long_min": round(max(0.0, min(s["long"] for s in per_file) - 0.05), 2),
        "short_max": round(max(s["short"] for s in per_file) + 0.06, 2),
        "max_sentence": max(45, int(p95 * 1.5)),
        "built_from": [s["file"] for s in per_file],
    }
    Path(out).write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {out}")
    print(json.dumps({k: v for k, v in profile.items() if k != "built_from"}))


if __name__ == "__main__":
    main(sys.argv[1:])
