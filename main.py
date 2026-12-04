#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot (JSON) from /input/<id>.in (or argv[1]) and writes
{"ranked": [...]} to /output/<id>.out (or argv[2]).

Method (fitted on the 12 public practice snapshots):
- Despike each game's 14 daily counts (isolated one-day spikes decay over
  days and must not inflate the trend), then take the Theil-Sen slope of
  log daily visits as the daily growth rate, capped (short hand-written
  series may grow faster than simulated 14-day ones).
- Extrapolate geometrically for 30 days with the growth rate damped by
  0.97 per day; predicted total = visits + extrapolated gain.
- Rank by log(predicted total) plus a staying-power bonus from the
  favorites share (favorites/visits), which the practice data shows
  separates breakouts from look-alikes.
- Pick count follows the week type, read off the platform-wide share of
  games growing faster than 5%/day and the median growth rate: a week
  where nothing breaks out is flat/weak (output []), a quiet week gets
  3 picks, a normal week 6, a viral week 10. Only games whose predicted
  total reaches 100,000 visits are picked.
Deterministic, stdlib only, no network, no randomness.
"""
import json
import math
import os
import statistics
import sys


def despike(d, iters=3):
    """Replace isolated spike days by the median of their neighbourhood."""
    d = [float(x) for x in d]
    n = len(d)
    for _ in range(iters):
        nd = list(d)
        for i in range(n):
            win = sorted(d[j] for j in range(max(0, i - 4), min(n, i + 5)) if j != i)
            if not win:
                continue
            m = len(win)
            base = win[m // 2] if m % 2 else (win[m // 2 - 1] + win[m // 2]) / 2.0
            if d[i] > 3.0 * max(1.0, base) and d[i] > 300:
                nd[i] = max(1.0, base)
        d = nd
    return d


def theil_sen_log(d):
    """Median pairwise slope of log daily visits (robust to spikes)."""
    pts = [(i, math.log(y)) for i, y in enumerate(d) if y > 0]
    if len(pts) < 3:
        return 0.0
    slopes = []
    for a in range(len(pts)):
        for b in range(a + 1, len(pts)):
            dx = pts[b][0] - pts[a][0]
            if dx:
                slopes.append((pts[b][1] - pts[a][1]) / dx)
    slopes.sort()
    return slopes[len(slopes) // 2]


def geometric_total(level, r, days=30):
    """Sum of `days` geometric steps from `level`, growth damped 0.97/day."""
    tot = 0.0
    cur = level
    for t in range(1, days + 1):
        cur *= 1.0 + r * (0.97 ** (t - 1))
        tot += cur
    return tot


def predict(g):
    """Return (predicted 30-day total visits, rank score) for one game."""
    raw = g.get("daily_visits") or []
    d = despike(raw)
    cap = 0.30 if len(raw) < 14 else 0.12
    r = theil_sen_log(d)
    r = max(0.0, min(cap, r))
    level = max(1.0, d[-1]) if d else 1.0
    pred_total = g.get("visits", 0) + geometric_total(level, r)
    fav = g.get("favorites", 0) / max(1, g.get("visits", 1))
    fav = max(0.0, min(0.15, fav))
    score = math.log(max(1.0, pred_total)) + 10.0 * (fav - 0.05)
    return pred_total, score


def week_pick_count(games):
    """0 / 3 / 6 / 10 from the platform-wide growth picture."""
    rs = []
    for g in games:
        if g.get("visits", 0) >= 25000:
            continue
        rs.append(theil_sen_log(despike(g.get("daily_visits") or [])))
    if not rs:
        return 0
    frac = sum(1 for r in rs if r > 0.05) / len(rs)
    med = statistics.median(rs)
    if frac <= 0.12 and med < -0.005:
        return 0
    if frac < 0.21:
        return 3
    if frac < 0.29:
        return 6
    return 10


def main():
    if len(sys.argv) >= 3:
        in_path, out_path = sys.argv[1], sys.argv[2]
    else:
        in_dir = "/input"
        out_dir = "/output"
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        if not names:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, "answer.out"), "w") as fh:
                fh.write('{"ranked": []}')
            return
        in_path = os.path.join(in_dir, names[0])
        out_path = os.path.join(out_dir, names[0][:-3] + ".out")
    with open(in_path, "r", encoding="utf-8") as fh:
        snap = json.load(fh)
    games = snap.get("games") or []
    k = week_pick_count(games)
    ranked = []
    if k:
        scored = []
        for g in games:
            if g.get("visits", 0) >= 25000:
                continue
            pred_total, score = predict(g)
            scored.append((score, pred_total, g["id"]))
        scored.sort(key=lambda x: -x[0])
        ranked = [gid for _, pt, gid in scored[:k] if pt >= 100000]
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}))


if __name__ == "__main__":
    main()
