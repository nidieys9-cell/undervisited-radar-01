# Undervisited Radar: Rank the Next Roblox Breakout

Entry for the make.fun code bounty
`u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`.

`main.py` (Python 3.13, stdlib only) reads one snapshot from
`/input/<id>.in` and writes `{"ranked": [...]}` to `/output/<id>.out`.

Method: despike each game's 14 daily visits, take the Theil-Sen slope of
log daily visits as the daily growth rate, extrapolate geometrically for
30 days (growth damped 0.97/day), and rank by log predicted total plus a
favorites-share staying-power bonus. The pick count (0/3/6/10) follows
the week type read off platform-wide growth, so weeks where nothing
breaks out get an empty list. Only games predicted to reach 100,000
visits are picked.

Dev grade on the 13 public examples (official checker): 13/13 pass.
