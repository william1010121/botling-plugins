估計範圍卡 (estimate-ranges): "estimates before deciding" — draws a set of estimated numbers as low–high ranges on one shared scale, with a badge saying how solid they are (推估 · 未實測 / 實測 / 部分實測), plus the user's question restated, the bot's recommendation, ways to get real numbers and the question back to the user. Show it with `<show name="estimate-ranges">{JSON}</show>`.
Sizes: 2x2, 4x2
Icon: ruler

Use it when you only have estimates (from reading code, rough reasoning) and must not ask the user to decide on them as if they were facts: show the ranges, label them honestly, recommend how to get measured numbers, and ask before starting. When real measurements arrive, show it again with `"basis": "measured"` and `value`s (same `id` to update the card in place: `<show name="estimate-ranges" id="load-timing">…</show>`).

It does not call `ccb.answer`: the user answers in the chat (the `confirm` line is the question you ask them), and nothing comes back to the bot from the card. It has no Command, no saved state and no Board command.

## Data format (window.ccb.data)

Write all text in the user's language (the card's own labels follow it: Chinese when the data holds Chinese text, else English).

```json
{
  "title": "頁面載入各段耗時：目前只有推估",
  "question": "為什麼沒先量各段花了多少時間，就叫我選修法？",
  "basis": "estimate",
  "basisNote": "只讀了程式碼，沒有實際量過。",
  "unit": "ms",
  "items": [
    { "label": "畫面重繪", "low": 150, "high": 600 },
    { "label": "清單重建", "low": 300, "high": 1500 },
    { "label": "等設定寫入硬碟", "low": 30, "high": 200 }
  ],
  "recommendation": "先實際量一次再決定修哪一項，不拿推估直接請你做決定。",
  "options": [
    "加上計時，量出各段實際耗時",
    "先看現有的效能紀錄"
  ],
  "confirm": "你要的是這個嗎？確認後我再開始。"
}
```

Required:
- `title` (string): the point of the card, e.g. "頁面載入各段耗時：目前只有推估". Missing: the header shows only the badge.
- `items` (array, any length, drawn in the order given): each `{ "label": string, "low": number, "high": number }`, optional `"value": number` (a measured single value), `"unit": string` (overrides the card's `unit`), `"basis": "estimate" | "measured"` (overrides the card's basis for this item), `"note": string` (a small line under the label). A measured item may give only `value` (no `low`/`high`); `low > high` is swapped; numbers in strings ("150") are accepted.

## From command

(none: the bot writes the data; there is no Command.)

## Optional (bot only)

- `question` (string): the user's question restated; shown as a quote under the title ("你問的是").
- `basis` (`"estimate"` | `"measured"` | `"mixed"`): the badge — 推估 · 未實測 (orange, dashed dot), 實測 (green), 部分實測 (blue). Missing: worked out from the items (all measured → measured, some → mixed, none → estimate; an item with only `value` counts as measured).
- `basisNote` (string): where the numbers come from ("只讀了程式碼，沒有實際量過"), a muted line under the title.
- `unit` (string): the default unit for every item, e.g. "ms".
- `recommendation` (string): the bot's advice, one boxed line ("建議").
- `options` (array of strings): ways to get real numbers / next steps, a numbered list ("下一步").
- `confirm` (string): the question back to the user, e.g. "你要的是這個嗎？確認後我再開始。", a blue highlighted line at the bottom.

With only `title` and `items` the card is the header, the badge and the range chart.

## How it draws

- Range chart on one shared scale (starting at 0, with a light axis): label on the left (wraps, never clipped), a bar from `low` to `high`, and the value text on the right ("150–600 ms"). Estimates are hatched with a dashed outline; measured items are solid with a dot on `value` (a value-only item is a dot on a thin line from 0). When the card mixes estimated and measured items each row also gets a small 推估 / 實測 tag. Items in different units each get their own scale (and no shared axis).
- Under the chart: a legend, and the total ("加總 480–2300 ms") when every item shares one unit and there are two or more.
- One responsive, frameless layout (no border, background or radius of its own; it follows the app's light / dark theme). In the chat and in a pin it is as tall as its content. Narrow (about 420px or less): each row puts label and value on one line and the bar under them.
- Board tile (or a pin the user made a fixed height): below about 440px tall the question, basis note, item notes and next steps are left out; below about 320px also the recommendation, the confirm line and the legend (the total stays). If it still does not fit, the card scrolls inside the tile.
- Tiny (about one Board cell: 210px wide or 150px tall or less): just the badge, the key number big (the total range, or the largest item when units differ or there is one item) and a one-line label ("加總 · 3 項").
- Pin chip: status like "3 項推估 · 480–2300 ms" ("2/3 實測 · …" when mixed, "3 項實測 · …" when measured); tone warning unless the basis is measured (good).
- Wrong data (invalid JSON, no `items`, an item without any number) draws a small red-dashed card that says what is wrong and shows an example; never blank.
- Each new data (`<show … id="x">` again) redraws the card inside the kept frame (scroll positions stay); nothing is saved.
