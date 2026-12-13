#!/usr/bin/env python3
"""Monitor the Colab run from outside Colab.

Reads MyDrive/nepali_project/results through the Google Drive for desktop mount,
reports progress and flags anything that looks wrong. Read-only: never writes.

    python3 watch_run.py             # report on the live Drive mount
    python3 watch_run.py <some_dir>  # report on a downloaded results folder instead
"""
import csv, glob, os, sys
from collections import Counter, defaultdict
from datetime import datetime

DRIVE_GLOB = os.path.expanduser(
    "~/Library/CloudStorage/GoogleDrive-*/My Drive/nepali_project")
FALLBACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
STALE_MINUTES = 25          # no heartbeat for this long => the session probably died


def results_dir():
    """Prefer the live Drive mount; results/ appears there on the notebook's first run."""
    if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
        return sys.argv[1]
    hits = sorted(glob.glob(DRIVE_GLOB))
    if hits:
        return os.path.join(hits[0], "results")
    return FALLBACK

# What a finished run should contain: tag -> (models, forms, questions per form)
EXPECTED_FORMS = {
    "test": ["english", "devanagari", "romanized_belebele", "romanized_noisy"],
    "human_test": ["english", "devanagari", "romanized_belebele", "natural_romanized",
                   "natural_no_gloss", "natural_to_devanagari"],
}


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def check_form(rows):
    """Return a list of warnings for one (model, form) group."""
    warn = []
    n = len(rows)
    preds = [r.get("pred", "") for r in rows]
    if any(p == "" or p is None for p in preds):
        warn.append("missing predictions")
    acc = sum(int(r.get("is_correct") or 0) for r in rows) / max(n, 1)
    letters = Counter(preds)
    top_share = max(letters.values()) / max(n, 1)
    if top_share > 0.70:
        lab = "ABCD"[int(max(letters, key=letters.get))] if max(letters, key=letters.get).isdigit() else "?"
        warn.append(f"degenerate: {top_share:.0%} of answers are option {lab}")
    if n >= 50 and acc < 0.28:
        warn.append(f"at/below chance ({acc:.1%})")
    return acc, n, warn


def report():
    LOCAL = results_dir()
    print(f"watching: {LOCAL}\n")
    if not os.path.isdir(LOCAL):
        print("results/ does not exist yet — the notebook creates it on its first run.")
        return

    hb = os.path.join(LOCAL, "heartbeat.txt")
    if os.path.exists(hb):
        lines = [l.strip() for l in open(hb) if l.strip()]
        print(f"HEARTBEAT ({len(lines)} checkpoints)")
        for l in lines[-5:]:
            print("  ", l)
        # Colab writes UTC timestamps; this Mac may be in another timezone, so measure
        # freshness from the file's mtime (local clock on both ends) instead.
        mins = (datetime.now().timestamp() - os.path.getmtime(hb)) / 60
        flag = "  <-- STALE, session may be dead" if mins > STALE_MINUTES else ""
        print(f"   last written {mins:.0f} min ago{flag}")
    else:
        print("HEARTBEAT: none yet (run hasn't saved a form)")
    print()

    for fname in sorted(os.listdir(LOCAL)):
        if not fname.endswith("_raw.csv"):
            continue
        tag = fname[:-8]
        rows = read_csv(os.path.join(LOCAL, fname))
        if not rows:
            continue
        groups = defaultdict(list)
        for r in rows:
            groups[(r["model"], r["form"])].append(r)
        print(f"{fname}  ({len(rows)} rows, {len(groups)} model/form groups)")
        models = sorted({m for m, _ in groups})
        expected = EXPECTED_FORMS.get(tag)
        for m in models:
            done = sorted(f for mm, f in groups if mm == m)
            print(f"   {m}")
            for f in done:
                acc, n, warn = check_form(groups[(m, f)])
                dt = groups[(m, f)][0].get("dtype", "?")
                msg = f"      {f:<24} n={n:<5} acc={acc:6.1%}  [{dt}]"
                if warn:
                    msg += "   !! " + "; ".join(warn)
                print(msg)
            if expected:
                missing = [f for f in expected if f not in done]
                if missing:
                    print(f"      pending: {', '.join(missing)}")
        print()

    for extra, label in [("split.json", "dev/test split"),
                         ("frozen_templates.json", "frozen templates"),
                         ("natural_to_devanagari_greedy.json", "transliteration cache")]:
        p = os.path.join(LOCAL, extra)
        if os.path.exists(p):
            size = os.path.getsize(p)
            print(f"{label}: present ({size:,} bytes)")


if __name__ == "__main__":
    report()
