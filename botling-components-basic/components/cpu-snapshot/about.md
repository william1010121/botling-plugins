CPU snapshot card: one moment of a machine's CPU — the overall user / sys / idle split, the top processes ranked in %CPU against a one-core (100%) reference line, and the 1 / 5 / 15 minute load average per core — drawn from JSON a bot gives it with `<show name="cpu-snapshot">JSON</show>`.
Sizes: 2x2
Icon: cpu

The card only draws the JSON below; it has no Command, never fetches anything and never calls `ccb.answer` (nothing is sent back to the bot). To update a card in place (a new reading of the same machine), write `<show name="cpu-snapshot" id="cpu">JSON</show>` again with the same `id`: only the numbers, bars and rows that changed move.

Board command: top -l 2 -n 8 -o cpu -stats command,cpu

The Board command is only a suggestion of where the numbers come from (macOS: the second sample's `CPU usage:` line gives `split`, its process lines give `processes`, `Load Avg:` gives `load`, and `sysctl -n hw.ncpu` gives `cores`); it prints text, not this JSON, so a bot (or a small script) turns it into the format below. The card itself still only draws what a bot gives it.

## Data format (window.ccb.data)

```json
{"title":"CPU 使用量（現在）","cores":10,"split":{"user":52.2,"sys":34.7,"idle":13.1},"processes":[{"name":"mds_stores","cpu":97.8},{"name":"ffmpeg","cpu":88.7},{"name":"kernel_task","cpu":34.1},{"name":"WindowServer","cpu":30.5}],"load":[{"window":"1 分鐘","value":24.09},{"window":"5 分鐘","value":11.68},{"window":"15 分鐘","value":9.32}],"unit":"%CPU"}
```

### From command
Every field may be missing; a missing section is simply left out (with none of `split`, `processes`, `load` the card says it has no data).
- `cores` (number): logical CPU count. Labels the process axis (`10 核，滿載 = 1000%`) and divides the load average into load per core. Without it the per-core column shows "–".
- `split` (object `{user, sys, idle}`, percentages): the overall CPU split. If `idle` is missing it is `100 − user − sys`; the three are scaled to add up to exactly 100.0. Busy = user + sys.
- `processes` (array of `{name, cpu}`): `cpu` in % of one core (one core = 100%, so a multi-threaded process can pass 100). Give them in any order — the card sorts high → low. Long names are cut with "…" (full name in the tooltip). The chat shows up to 12; more are counted in the header.
- `load` (array of `{window, value}`): load averages, normally 1, 5 and 15 minutes. A plain array of numbers `[24.09, 11.68, 9.32]` also works (windows default to `1 分鐘`, `5 分鐘`, `15 分鐘`).

### Optional (bot only)
- `title` (string): the card title (default `CPU 快照`).
- `unit` (string, default `"%CPU"`): the unit named on the process axis.

## What is drawn
- **整體使用率**: the busy % as the key number, one bar split into 使用者 (blue) / 系統 (violet) / 閒置 (grey), and each part's label and percentage.
- **程序排行**: one horizontal bar per process, the value at the bar's end; the axis runs from 0 to max(top value, 100%) (rounded up to a clean tick) with a dashed reference line at 100% = one full core and a caption naming the unit and the core count. Bars above 50% are orange; the rest one neutral grey.
- **平均負載**: a table with one row per window: raw load and load per core (raw ÷ cores), the per-core value tinted green ≤ 1, amber 1–2, red > 2.
- Status dot and pin chip: `忙碌 87%` (100 − idle), or `每核 2.41` without a split; tone from the shortest window's load per core (good ≤ 1, warning ≤ 2, bad above), or from busy % when there is no load (warning from 70%, bad from 90%).
- One responsive layout: in the chat and an opened pin everything is shown, as tall as its content (side by side when the frame is wide); on the Board it fits the tile by trimming the process list, then compacting the split legend and turning the load table into three cells, and at about one cell only the busy % with the split bar and the per-core load. No frame of its own on any surface; follows the light and dark themes.
