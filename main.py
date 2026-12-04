#!/usr/bin/env python3
"""Undervisited Radar: spot the next Roblox breakout before it happens.

Input: one snapshot (JSON) at /input/<id>.in, or the path given as
argv[1]. Output: {"ranked": [...]} at /output/<id>.out, or argv[2].

How it works (tuned against the 12 public practice snapshots):

- Clean each game's 14 daily visit counts first: a lone one-day spike
  fades over the following days, so it must not be allowed to bend the
  trend line. Then read the daily growth rate off the Theil-Sen slope
  of log daily visits. Short hand-written series are allowed to grow
  faster than simulated 14-day ones, hence the higher cap there.
- Project the cleaned level forward geometrically for 30 days, with
  the daily growth rate shrinking by a factor of 0.97 each day; the
  predicted total is today's visits plus that projected gain.
- Rank by log(predicted total) plus a staying-power bonus from the
  favorites share (favorites divided by visits): in the practice data
  this is what separates true breakouts from look-alikes.
- How many to pick depends on the week type, judged from the whole
  platform: the share of games growing faster than 5% a day and the
  median growth rate. A flat week where nothing breaks out yields an
  empty list; a quiet week 3 picks, a normal week 6, a viral week 10.
  Only games whose predicted total reaches 100,000 visits are picked.

`geometric_total` below is the projection helper: it steps the level
forward day by day, damping the growth rate by 0.97 per day, and adds
up the 30 daily totals.

Deterministic, standard library only, no network, no randomness.
"""
import json
import math
import os
import statistics
import sys


def despike(d, iters=3):
    """Smooth out isolated one-day spikes using the local median.

    A day counts as a spike when it is more than 3x the median of its
    (up to) 8 neighbours and above 300 visits; it is then replaced by
    that median. Repeated a few times so neighbouring spikes settle.
    Neighbours are taken up to 4 days on either side of the day.
    """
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
    """Median of all pairwise slopes of log daily visits.

    Robust to leftover spikes and to a noisy day or two. With fewer
    than three positive days there is no slope to read, so return 0.
    """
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
    """Project `level` forward `days` days and sum the daily totals.

    Each day the level grows by the rate `r`, but the rate itself is
    damped by 0.97 per day, so growth fades instead of compounding
    forever at full speed.
    """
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
    """Decide 0 / 3 / 6 / 10 picks from the platform-wide growth picture.

    Only games below 25,000 visits count as candidates. If most of
    them are flat or shrinking, the week is dead and we pick nothing;
    otherwise the share growing faster than 5% a day sets the size.
    """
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
