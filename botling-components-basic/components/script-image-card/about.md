The one generic picture card: it shows a picture produced by a script (e.g. the scripts in `scripts/image-card/*`) or one a bot already has (a local path or data: URI), with a title and an optional caption, note, status and update time. The card only displays the picture; the script (a live training curve from a log, an existing chart with a note, or a script of your own that prints the JSON below) makes it.
Icon: chart.xyaxis.line
Sizes: 2x2, 4x2
Command: "$BOTLING_DATA_DIR/plugins/botling-components-basic/components/script-image-card/run.sh"
Board command: python3 "$BOTLING_DATA_DIR/plugins/botling-components-basic/scripts/image-card/train-curve.py" train.log
Refresh: every 10m

It replaces `chart-note-card` (picture + note) and `train-curve-live` (live training curve): use this card with a preprocess script instead. The card only draws the JSON below; every fetch / plot step lives in a script that prints that JSON.

## Data format (window.ccb.data)

```json
{
  "title": "z1 training · it 2135",
  "image": "/Users/me/proj/.bot/artifacts/image-card/curve_train_1762600000000.png",
  "caption": "loss 0.181 · win 0.62 · ev 0.93",
  "note": "Loss still falling; val flat since it 1900.",
  "updated": "2026-11-17T17:42:00+0800",
  "status": { "text": "it 2135", "tone": "good" }
}
```

### From command
- `title`: card title (one line, ellipsised).
- `image`: absolute path (`~/` and `file://` read too) of a .png/.jpg/.gif/.webp, or a `data:image/...;base64,` URI. Click opens it full size.
- `caption`: one short line under the picture (secondary text), e.g. the latest values.
- `updated`: ISO time (`2026-11-17T17:42:00+0800`), epoch seconds/ms, or any text; shown as "Updated 17:42".
- `status`: the key value for the pin chip and the pill: `{"text": "it 2135", "tone": "good"|"warning"|"bad"|"neutral"}` or a plain string. Without it, an "iteration N" / "it N" / "epoch N" in the title becomes the status.
- `error` (instead of `image`): a script failure; the card shows it in red-ish text with `title` above it, the chip says "error".

### Optional (bot only)
- `note`: a remark or advice, drawn as a highlighted block (orange edge). Leave it out unless you have something to say.

Older data keeps working: `{"title","image"}` (old script-image-card), and chart-note-card / train-curve-live data (`caption`, `note`) now also draws those texts.

## Preprocess scripts (one card, many scripts)
In `$BOTLING_DATA_DIR/plugins/botling-components-basic/scripts/image-card/`. Each prints the JSON above as one line (on a problem `{"error","title"}` with exit 0). Pictures are written to `<current folder>/.bot/artifacts/image-card/` (the bot's folder when run as a card command) under names made from their content (written only when the picture changed; 3 newest kept); `--out DIR` changes the folder, `--inline` prints a data: URI instead.

- `train-curve.py LOG` replaces **train-curve-live**: reads a training log (JSON lines, or text lines like `upd 2135 step 12.3M ret 0.5 win 0.41 loss 0.12` / `epoch=3 loss: 0.12`), handles restarts that rewind the iteration and half-written last lines, and draws one panel per value (raw line in blue, rolling mean in orange). Options: `--keys loss,val_loss` (panels and order; default every numeric key, up to 9), `--x it` (x axis; default it/iter/iteration/upd/epoch/step), `--title TEXT`, `--smooth W` (0 = off), `--last N` (last N rows only). Status = the last iteration, caption = the latest values. Needs matplotlib (falls back to `uv run`). For a remote log, fetch it first in a small script of your own (e.g. `ssh host cat run/log.jsonl > /tmp/log.jsonl && python3 …/train-curve.py /tmp/log.jsonl`).
- `image-note.py IMAGE` replaces **chart-note-card**: wraps an existing picture with `--title`, `--caption`, `--note`, `--status TEXT --tone good` (title defaults to the file name, updated to the file's time). `image-note.py --caption … --run /abs/draw.sh ARGS` first runs your own "fetch + draw" script (50 s limit) and takes its last stdout line: an image path, or JSON `{"image","title","caption","note","status"}`.
- The card's own Command, `run.sh` (next to this file), runs the script named in `script-image.conf` (copy `script-image.conf.example`; lines `script=/abs/path`, optional `title=`, `timeout=120`, `workdir=`). Its last stdout line is an image path or the JSON above; the picture is copied to `cache/` next to it under a name made from its content (copied only when it changed). Updating the plugin replaces this folder, so keep a copy of your conf elsewhere. `run.sh` needs zsh (macOS has it; on Linux install it first). Only name scripts you trust.

## How to call it
- A script's picture, kept live: `<show name="script-image-card" command='python3 "$BOTLING_DATA_DIR/plugins/botling-components-basic/scripts/image-card/train-curve.py" runs/z1/log.jsonl --keys loss,val_loss' refresh="10m" id="z1-curve"></show>` (runs in your folder after the user allows it; relative paths are from your folder). Any of the scripts above, or your own printing the same JSON, works the same way.
- The conf script: `<show name="script-image-card"></show>` with nothing inside (runs `run.sh`, every 10 minutes while on screen).
- A picture you have: `<show name="script-image-card" id="chart">{"title":"…","image":"/abs/chart.png","caption":"…","note":"…"}</show>`; send the same `id` again to update it in place.

## Behaviour
- No answer: `ccb.answer` is never called. Click (or Enter on) the picture to open it larger.
- The picture box never collapses: its size comes from the picture's ratio (the last picture shown; 16:9 before the first). Before the first picture, or when there is none, the same box shows a readable placeholder ("Loading picture…", "No image", "Image not found", "Could not make the picture"). Once a picture is shown, a missing file, a picture that fails to load, an `error` or data without `image` keep that picture on screen with a small note on it ("… showing the last one"); an `error`'s text is shown under it.
- One responsive layout. Chat and pinned panel: title, picture at full width, then caption, note, status pill and update time. Board: the picture keeps its ratio and shrinks to fit the tile, texts right under it; wide one-row tiles (3x1, 4x1) put the texts beside the picture; short tiles clamp the caption and note; about one cell high (1x1, 2x1) shows only the picture with the status pill on it.
- Live updates: new data (a refresh, or the same `<show id>` again) updates the card in place: texts change where they are, and a new picture is decoded off screen and swapped in only when it is ready, so the old picture stays until then (no blank frame, no jump in height). Only the latest picture asked for is swapped in; an older one that finishes loading later is dropped. The same picture again (same path and file time, or the same data: URI) is not touched at all. A local path's picture is served under a token made from its path and file time, so a new path or a rewritten file is a new picture: keep a path (and its file) the same while the picture is the same (the scripts above and `run.sh` do); `--inline` (a data: URI) works too.
- Pin chip: `status` (or the iteration in the title); else the title (neutral); errors show "error" (bad).
