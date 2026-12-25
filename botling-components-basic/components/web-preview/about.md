Web preview card: shows a shrunken live preview of a single-page HTML result right in the chat (or, for a .md / .html report, just a small card with its title, file name and an "Open" button), and "Open" opens it full size in its own window. Call it with `<show name="web-preview">JSON</show>`.

## Data format (window.ccb.data)

```json
{
  "path": "/Users/me/project/.bot/artifacts/competitor-report.html",
  "title": "Competitor comparison report"
}
```

- `path`: full path to the HTML file. A `file://` URL or a path starting with `~/` also works.
- `title`: title shown on the card; defaults to the file name when omitted.
- `src`, `url`, `name`, `missing`, `report` are filled in by the app itself, do not write them. If the file does not exist, the card shows "File not found".
- `report`: `"md"` or `"html"` when the app links a .md / .html report without a preview. With `report` and no `src` the card draws no preview frame, only a compact row: a small MD / HTML badge, the title (defaults to the file name), the file name (or "Markdown report" / "HTML report" when the title already is the file name, "File not found" when `missing`), and the "Open" button; the user decides whether to open it. Data with `src` always gets the live preview, `report` or not.

## When to use

- When a reply links to a .md or .html report in the `artifacts` folder, e.g. `[Competitor comparison](file:///…/.bot/artifacts/report.html)`, the app draws this card with `report` set and no preview: just the title, the file name and an "Open" button, so the user chooses whether to open it. Just include the link as usual; no separate `<show>` is needed.
- Use `<show>` with a `path` to an HTML page when you want the live preview (the app fills `src`), to change the card title, or when the page is not in the `artifacts` folder. A page outside `artifacts` loads only that single file, so images next to it will not display.
- One reply can contain several `<show>` blocks; each is drawn where it is written.
- No user answer is needed; `ccb.answer` is never called.
- Layout: report-only cards (`report`, no `src`) are one compact row (badge, title + file name, "Open"); when narrower than about 260px the badge hides and "Open" moves to its own full-width line; on the Board the row is centred in the tile. Preview cards: one responsive layout. The page is scaled to the card width (in chat and pinned, at most 400px wide and 150px tall, showing the top of the page); on the Board it fills the tile, the preview shrinking before the title and the "Open" button do. New data for the same card (the bot updating it with the same `<show id>`) updates it in place: the preview reloads only when the page itself changes, and a report-only card turns into a preview card (or back) when `src` appears (or goes).
