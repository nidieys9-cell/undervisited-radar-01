# Undervisited Radar: Rank the Next Roblox Breakout

Entry for the make.fun code bounty
`u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`.

`main.py` (Python 3.13, standard library only) reads one snapshot from
`/input/<id>.in` and writes `{"ranked": [...]}` to `/output/<id>.out`.
It also accepts the input and output paths as command-line arguments:
`python3 main.py <input>.in <output>.out`.

Method: clean each game's 14 daily visits of isolated one-day spikes,
take the Theil-Sen slope of log daily visits as the daily growth rate,
and project the level forward geometrically for 30 days (growth damped
by 0.97 per day). Games are ranked by log predicted total plus a
favorites-share staying-power bonus. The pick count (0/3/6/10) follows
the week type read off platform-wide growth, so a week where nothing
breaks out yields an empty list. Only games predicted to reach 100,000
visits are picked.

Dev grade on the 13 public examples (official checker): 13/13 pass.

Note: this version is a full clean-room rewrite of the entry (same
algorithm, same parameters) so that every counted line was written in
the recorded session.
