分組長條圖（誤差線）卡片: draws a grouped vertical bar chart — several bars side by side per category (one bar per series, each with its own colour and legend), optional ±SD error bars and n on each bar, "無資料" cells for missing values, and an optional outer group level (dashed separators, group names under the x axis); clear in light and dark. Show it with `<show name="grouped-bar-errorbar">JSON</show>`.
Sizes: 4x2
Icon: chart.bar.fill

Use it to compare one number across categories × series, e.g. training time per run of each model (Model A / Model B / Model C) on two machines, split by dataset (Set 1 | Set 2). It only displays: it never calls `ccb.answer`, nothing comes back to the bot. Give the same `id` again (`<show name="grouped-bar-errorbar" id="train-speed">`) to update the card in place (redrawn inside the kept frame).

## Data format (window.ccb.data)

One JSON object (or a string of it):

```json
{
  "title": "訓練速度：GPU B 比 GPU A 快約一倍",
  "subtitle": "每個 run 的訓練時間（越短越好），5-fold 平均",
  "unit": "分鐘／run",
  "footnote": "誤差線為 ±1 SD；n 為 run 數。Set 2 沒有在 GPU B 上跑過 Model C。",
  "series": [
    {"name": "GPU A", "color": "blue"},
    {"name": "GPU B", "color": "orange"}
  ],
  "groups": [
    {"name": "Set 1", "categories": [
      {"label": "Model A", "values": [{"mean": 12, "sd": 0.8, "n": 10}, {"mean": 6, "sd": 0.4, "n": 10}]},
      {"label": "Model B", "values": [{"mean": 8, "sd": 0.8, "n": 10}, {"mean": 4, "sd": 0.4, "n": 10}]},
      {"label": "Model C", "values": [{"mean": 15, "sd": 0.8, "n": 10}, {"mean": 8, "sd": 0.4, "n": 10}]}
    ]},
    {"name": "Set 2", "categories": [
      {"label": "Model A", "values": [{"mean": 21, "sd": 0.8, "n": 10}, {"mean": 11, "sd": 0.4, "n": 10}]},
      {"label": "Model B", "values": [{"mean": 14, "sd": 0.8, "n": 10}, {"mean": 7, "sd": 0.4, "n": 10}]},
      {"label": "Model C", "values": [{"mean": 26, "sd": 0.8, "n": 10}, null]}
    ]}
  ]
}
```

Fields:

- `series` (required, 1–8): `[{name, color?}]`, the bars of every category in this order; each is one legend entry. `color` (optional): one of `blue`, `orange`, `green`, `purple`, `grey`, `red`, `terracotta` (these follow the app's light / dark theme — prefer them), or a hex `#RRGGBB`. Without `color` the series take blue, orange, green, purple, grey, terracotta in turn (skipping colours another series named). A plain string `"GPU A"` is accepted as `{"name": "GPU A"}`.
- `groups` (required unless `categories` is given): `[{name, categories[]}]`. Groups are drawn left to right with a dashed vertical line between them; each group's `name` is written under the x axis, below its categories (with a thin bracket line).
- `categories` (flat form, instead of `groups`): `[{label, values[]}]` at the top level when there is no outer group level.
- category: `label` (required, shown under its bars; too long → shortened with …, the full label is in the tooltip) and `values` (required): exactly one entry per series, in the order of `series`. Each entry is `{"mean": number, "sd"?: number, "n"?: integer}` or `null` for a missing value (drawn as a dashed outline labelled 無資料). A bare number is accepted as `{"mean": number}`. `mean` and `sd` must be ≥ 0.
- `title` (optional): the conclusion in one sentence; also what a one-cell Board tile shows.
- `subtitle` (optional): one muted line under the title (what was measured, how).
- `unit` (optional): e.g. `"分鐘／run"`, shown as 單位：… at the end of the legend and in the tooltip.
- `footnote` (optional): a short note under the chart (what the error bars mean, the data source, why a cell is missing).
- `better` (optional): `"lower"` or `"higher"`. Only used for the one-cell summary and the pin chip: they show the best bar's mean (and which category / series). Without it they show the range of all means.
- `decimals` (optional, 0–4): fixed decimals for every value label and tooltip value; default: up to 2 decimals (1 for ≥ 10, 0 for ≥ 100).
- `missingLabel` (optional): the text for missing cells instead of `無資料`.

What it draws: each bar's mean as a bar from 0, a ±SD whisker (from mean−SD, clamped at 0, to mean+SD) when `sd` is given, the mean value above the whisker, and `n=…` inside the bar (or above it when the bar is too short) when `n` is given. Value and n labels are left out when the bars get too narrow or the card too short; they are always in the tooltip. A legend line lists the series, plus ±SD and 無資料 keys when the data has them, and the unit.

## Interaction

Hovering, tapping or tabbing to a bar (arrow keys move, Esc closes) shows a tooltip for that category: the category and group name, then every series' `mean ± sd` with `n`, the hovered one in bold (missing ones say 無資料), and the unit; the other bars dim. Nothing is sent anywhere.

## Data from a script (refreshable card)

The JSON can come from a read-only script in the bot's project that prints exactly this object to stdout, e.g. `<show name="grouped-bar-errorbar" command="python3 .bot/card-scripts/train-speed-groupbar/groupbar.py">`; the card is then drawn from the script's output and can be run again to refresh. The component itself has no Command line.

## Wrong data

Invalid JSON, a missing `series` or `groups` / `categories`, a `values` array whose length differs from the number of series, a non-number or negative `mean` / `sd`, a non-integer `n`, an unknown `color`, or every value being null draws a red-dashed error card saying what is wrong and where (e.g. `groups[1].categories[2].values`), with a minimal valid example; never a blank card. The pin chip then says 圖表資料錯誤.

## From command

`title`, `subtitle`, `unit`, `footnote`, `series`, `groups` / `categories` (a script can print all of them; see above).

## Optional (bot only)

None beyond the optional fields above; every optional field (`subtitle`, `footnote`, `unit`, `color`, `sd`, `n`, `better`, `decimals`, `missingLabel`) can be left out and its part is simply not drawn.

## Display rules

- No card frame of its own in the chat, a pin or on the Board (no background, border or radius; only the error card has a tinted box). Every colour comes from semantic variables mapped onto the app's theme tokens, so light and dark both read clearly; n labels inside a bar pick dark or light ink from the bar's real colour.
- One responsive layout: the chart fills the width, bars and gaps shrink with it. In the chat and an unsized pin the plot has a fixed height; on the Board it fills the tile. A short tile (about one row high) shows the title, the legend and the bars only (no subtitle, footnote or value labels). About one cell (under ~220px wide) shows the title, the key number big (the best mean with `better`, else the range of means) and "N 個分類 · M 個系列 · K 格無資料".
- Pin chip: the icon with the same key value (e.g. `6.1 分鐘／run` or `4.3–26`); 圖表資料錯誤 (red) for bad data.
