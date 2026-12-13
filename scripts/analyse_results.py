#!/usr/bin/env python3
"""Read the finished run from Drive and report the findings.

Reads only; writes nothing to Drive. Uses the stdlib so it runs without pandas.

    python3 analyse_results.py
"""
import csv, glob, json, os, random, re, sys
from collections import defaultdict

def _results_dir():
    """A directory given on the command line wins; then ./results; then a Drive mount."""
    if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
        return sys.argv[1]
    if os.path.isdir("results"):
        return "results"
    mounted = sorted(glob.glob(os.path.expanduser(
        "~/Library/CloudStorage/GoogleDrive-*/My Drive/nepali_project/results")))
    return mounted[0] if mounted else "results"


D = _results_dir()
FORM_ORDER = ["english", "devanagari", "romanized_belebele", "romanized_noisy",
              "natural_romanized", "natural_no_gloss", "natural_to_devanagari"]


def load(fname):
    p = os.path.join(D, fname)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def acc_table(rows, label):
    by = defaultdict(list)
    for r in rows:
        by[(r["model"], r["form"])].append(int(r["is_correct"]))
    models = sorted({m for m, _ in by})
    forms = [f for f in FORM_ORDER if any(ff == f for _, ff in by)]
    print(f"\n=== {label} ===")
    print(f"{'model':<24}" + "".join(f"{f[:17]:>19}" for f in forms))
    for m in models:
        line = f"{m:<24}"
        for f in forms:
            v = by.get((m, f))
            line += f"{100*sum(v)/len(v):>18.1f} " if v else f"{'-':>19}"
        print(line)
    return by


def paired(rows, model, fa, fb, n_boot=2000, seed=0):
    """accuracy(fa) - accuracy(fb) on shared questions, with a 95% paired-bootstrap CI."""
    a = {r["qid"]: int(r["is_correct"]) for r in rows if r["model"] == model and r["form"] == fa}
    b = {r["qid"]: int(r["is_correct"]) for r in rows if r["model"] == model and r["form"] == fb}
    shared = sorted(set(a) & set(b))
    if not shared:
        return None
    d = [a[q] - b[q] for q in shared]
    mean = sum(d) / len(d)
    rng = random.Random(seed)
    boots = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n_boot))
    lo, hi = boots[int(.025 * n_boot)], boots[int(.975 * n_boot)]
    return mean * 100, lo * 100, hi * 100, len(shared)


def comparisons(rows, label, pairs):
    print(f"\n=== {label} (paired, 95% bootstrap CI) ===")
    models = sorted({r["model"] for r in rows})
    for fa, fb, desc in pairs:
        print(f"\n  {desc}:  {fa} - {fb}")
        for m in models:
            res = paired(rows, m, fa, fb)
            if not res:
                continue
            d, lo, hi, n = res
            sig = "*" if (lo > 0 or hi < 0) else " "
            print(f"    {m:<24} {d:+6.1f} pts  [{lo:+6.1f}, {hi:+6.1f}]  n={n} {sig}")


def letter_bias(rows):
    print("\n=== answer-letter distribution (degenerate if one letter dominates) ===")
    by = defaultdict(lambda: defaultdict(int))
    for r in rows:
        by[(r["model"], r["form"])][r["pred"]] += 1
    for (m, f), c in sorted(by.items()):
        tot = sum(c.values())
        shares = [100 * c.get(str(i), 0) / tot for i in range(4)]
        flag = "  <-- skewed" if max(shares) > 50 else ""
        print(f"  {m:<24} {f:<22} " + " ".join(f"{s:4.0f}%" for s in shares) + flag)


def token_cost(rows):
    print("\n=== token cost relative to English (same questions) ===")
    tok = defaultdict(list)
    for r in rows:
        tok[(r["model"], r["form"])].append(int(r["content_tokens"]))
    models = sorted({m for m, _ in tok})
    forms = [f for f in FORM_ORDER if any(ff == f for _, ff in tok)]
    print(f"{'model':<24}" + "".join(f"{f[:17]:>19}" for f in forms))
    for m in models:
        base = tok.get((m, "english"))
        if not base:
            continue
        b = sum(base) / len(base)
        line = f"{m:<24}"
        for f in forms:
            v = tok.get((m, f))
            line += f"{(sum(v)/len(v))/b:>18.2f} " if v else f"{'-':>19}"
        print(line)


def translit_quality():
    p = os.path.join(D, "natural_to_devanagari_greedy.json")
    if not os.path.exists(p):
        return
    t = json.load(open(p, encoding="utf-8"))
    def share(s):
        L = [c for c in s if c.isalpha()]
        return sum("ऀ" <= c <= "ॿ" for c in L) / max(len(L), 1)
    sh = sorted(share(v["passage"]) for v in t.values())
    bad = [q for q, v in t.items() if share(v["passage"]) < 0.7]
    rep = [q for q, v in t.items() if re.search(r"(.{12,}?)\1{3,}", v["passage"])]
    trunc = [q for q, v in t.items()
             if not v["passage"].rstrip().endswith(("।", ".", "?", "!", '"', "'"))]
    print(f"\n=== transliteration quality ({len(t)} questions) ===")
    print(f"  Devanagari share: median {100*sh[len(sh)//2]:.0f}%  min {100*sh[0]:.0f}%")
    print(f"  failed conversions (<70% Devanagari): {len(bad)} ({100*len(bad)/len(t):.0f}%)")
    print(f"  repetition loops: {len(rep)}   possibly truncated: {len(trunc)}")


def main():
    print(f"reading: {D}")
    main_rows = load("test_raw.csv")
    human_rows = load("human_test_raw.csv")

    if main_rows:
        acc_table(main_rows, "MAIN TEST (800 questions)")
        token_cost(main_rows)
        comparisons(main_rows, "MAIN COMPARISONS", [
            ("english", "devanagari", "H1a: script gap, English vs Devanagari"),
            ("devanagari", "romanized_belebele", "H1b: Devanagari vs Romanized"),
            ("romanized_belebele", "romanized_noisy", "H4: effect of texting noise"),
        ])
        letter_bias(main_rows)

    if human_rows:
        acc_table(human_rows, "HUMAN-WRITTEN SUBSET (193 questions)")
        comparisons(human_rows, "HUMAN-SUBSET COMPARISONS", [
            ("natural_romanized", "romanized_belebele", "H3: natural vs benchmark Romanized"),
            ("devanagari", "natural_romanized", "H3-alt: script effect on natural text"),
            ("natural_romanized", "natural_no_gloss", "Glosses: with vs without English glosses"),
            ("natural_to_devanagari", "natural_romanized", "H5: does transliteration fix it?"),
        ])

    translit_quality()

    v = load("hypotheses.csv")
    if v:
        print("\n=== notebook's own H1-H6 verdicts ===")
        for r in v:
            print(f"  {r['model']:<24} {r['hypothesis']:<22} {r['verdict']:<14} {r['evidence'][:72]}")

    e = load("error_analysis.csv")
    if e:
        print(f"\n=== error_analysis.csv: {len(e)} questions right in English, wrong in Romanized ===")


if __name__ == "__main__":
    main()
