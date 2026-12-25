#!/usr/bin/env python3
"""Preprocess script for script-image-card: training log -> curve PNG -> picture card JSON.

Usage:
  python3 train-curve.py LOG [--keys loss,val_loss] [--x it] [--title TEXT] [--smooth 20]
                             [--last N] [--out DIR] [--keep 3] [--inline]

LOG is any training log that grows (read only, never written):
  * JSON lines: {"it": 12, "loss": 0.3, "eval": {"wr": 0.6}} (nested dicts are flattened: eval.wr)
  * text lines: "upd 2135 step 12.3M ret -0.5 win 0.41 loss 0.12 ..." or "epoch=3 loss: 0.12 acc=0.9"
    (every "name number" / "name=number" / "name: number" pair is a value; k/M/B suffixes are expanded)
The x axis is --x, else the first of it / iter / iteration / upd / update / epoch / step / global_step found, else the line number.
A run that rewinds (x goes backwards after a restart) drops the abandoned segment, like train-curve-live's plot.
Without --keys every numeric key (up to 9, first seen first) gets a panel; --keys picks and orders them.
--smooth W overlays a rolling mean of W points (default: about 2% of the points, 0 = off). --last N plots only the last N rows.
The PNG goes to --out (default: <current folder>/.bot/artifacts/image-card, the bot's folder when run as a card Command),
under a name made from its content, written only when it changed (only the --keep newest per log are kept), so an unchanged
curve keeps its path and a live card updates in place; --inline prints a data: URI instead of a path (also in place when it changes).
Prints one line of JSON: {title, image, caption, updated, status}; on a problem {error, title} (exit 0, so the card shows it).
Needs matplotlib (falls back to `uv run --with matplotlib` when python3 lacks it).
"""
import hashlib
import argparse, base64, glob, json, math, os, re, shutil, subprocess, sys, time

XKEYS = ("it", "iter", "iteration", "upd", "update", "epoch", "step", "global_step", "steps")
SKIP = {"time", "t", "timestamp", "ts", "date", "wall", "hours", "elapsed", "pid", "seed", "rank"}
NUM = re.compile(r"(?<![\w.])([A-Za-z_][\w./-]*?)(?:\s*[=:]\s*|\s+)(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)([kKMBGs%]?)(?![\w.])")
MULT = {"k": 1e3, "K": 1e3, "M": 1e6, "B": 1e9, "G": 1e9, "s": 1.0, "%": 1.0, "": 1.0}


def say(o):
    print(json.dumps(o, ensure_ascii=False))
    sys.exit(0)


def need_mpl():
    try:
        import matplotlib  # noqa: F401
        return
    except ImportError:
        pass
    uv = shutil.which("uv") or next((p for p in (os.path.expanduser("~/.local/bin/uv"), "/opt/homebrew/bin/uv",
                                                  os.path.expanduser("~/.cargo/bin/uv")) if os.path.exists(p)), None)
    if uv and not os.environ.get("IMAGE_CARD_UV"):
        os.environ["IMAGE_CARD_UV"] = "1"
        os.execv(uv, [uv, "run", "--quiet", "--no-project", "--with", "matplotlib", "python", os.path.abspath(__file__)] + sys.argv[1:])
    raise ImportError("matplotlib is not installed (pip install matplotlib, or install uv)")


def flat(d, pre=""):
    for k, v in d.items():
        k = pre + str(k)
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            yield k, float(v)
        elif isinstance(v, dict) and not pre:
            yield from flat(v, k + ".")


def parse(path, last):
    rows = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    if lines and not lines[-1].endswith("\n"):
        lines.pop()                       # a half-written last line
    for i, l in enumerate(lines):
        l = l.strip()
        if not l:
            continue
        r = None
        if l.startswith("{"):
            try:
                r = dict(flat(json.loads(l)))
            except ValueError:
                r = None
        if r is None:
            r = {}
            for k, v, s in NUM.findall(l):
                k = k.rstrip("./-")
                if k and k not in r:
                    r[k] = float(v) * MULT[s]
        r = {k: v for k, v in r.items() if math.isfinite(v)}
        if r:
            r["__line"] = float(i + 1)
            rows.append(r)
    return rows if last <= 0 else rows[-last:]


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("log")
    ap.add_argument("--keys", default="")
    ap.add_argument("--x", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--smooth", type=int, default=-1)
    ap.add_argument("--last", type=int, default=0)
    ap.add_argument("--out", default="")
    ap.add_argument("--keep", type=int, default=3)
    ap.add_argument("--inline", action="store_true")
    a = ap.parse_args()
    log = os.path.expanduser(a.log)
    name = os.path.splitext(os.path.basename(log))[0] or "log"
    title0 = a.title or name
    if not os.path.isfile(log):
        say({"error": "Log not found: " + log, "title": title0})
    rows = parse(log, a.last)
    if not rows:
        say({"error": "No numeric values found in " + os.path.basename(log), "title": title0})
    seen = []
    for r in rows:
        for k in r:
            if k not in seen and k != "__line":
                seen.append(k)
    xk = a.x or next((k for k in XKEYS if k in seen), "__line")
    if xk not in seen and xk != "__line":
        say({"error": "x key '%s' not in the log" % xk, "title": title0})
    # rewind / duplicate handling (file order matters): x going back drops the old segment, equal x merges
    D, order, prev = {}, [], None
    for r in rows:
        if xk not in r:
            continue
        x = r[xk]
        if prev is not None and x < prev:
            for k in [k for k in order if k >= x]:
                del D[k]
            order = [k for k in order if k < x]
        if x in D:
            D[x].update(r)
        else:
            D[x] = dict(r)
            order.append(x)
        prev = x
    rows = [D[k] for k in order]
    if not rows:
        say({"error": "No rows with x key '%s'" % xk, "title": title0})
    if a.keys:
        keys = [k.strip() for k in a.keys.split(",") if k.strip()]
        miss = [k for k in keys if k not in seen]
        if miss and len(miss) == len(keys):
            say({"error": "None of the keys found: " + ", ".join(miss) + ". Keys in the log: " + ", ".join(seen[:20]), "title": title0})
        keys = [k for k in keys if k in seen]
    else:
        keys = [k for k in seen if k != xk and k not in XKEYS and k.lower() not in SKIP
                and sum(1 for r in rows if k in r) >= max(2, len(rows) // 20)][:9]
    if not keys:
        say({"error": "Nothing to plot besides '%s'" % xk, "title": title0})

    try:
        need_mpl()
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg
    except Exception as e:
        say({"error": str(e), "title": title0})
    matplotlib.rcParams.update({
        "font.sans-serif": ["PingFang TC", "Heiti TC", "Arial Unicode MS", "DejaVu Sans"], "axes.unicode_minus": False,
        "figure.facecolor": "#1B1B1F", "axes.facecolor": "#1B1B1F", "savefig.facecolor": "#1B1B1F",
        "axes.edgecolor": "#3A3A42", "axes.labelcolor": "#A0A0A8", "text.color": "#EDEDF0",
        "xtick.color": "#A0A0A8", "ytick.color": "#A0A0A8", "grid.color": "#2E2E35", "axes.titlecolor": "#EDEDF0"})
    n = len(keys)
    nc = 1 if n == 1 else 2 if n in (2, 4) else 3
    nr = math.ceil(n / nc)
    fig = Figure(figsize=(4.6 * nc, 3.0 * nr + 0.2), dpi=120)
    FigureCanvasAgg(fig)
    w = a.smooth if a.smooth >= 0 else max(1, len(rows) // 50)
    xl = "line" if xk == "__line" else xk
    for j, k in enumerate(keys):
        ax = fig.add_subplot(nr, nc, j + 1)
        pts = [(r[xk], r[k]) for r in rows if k in r]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        sm = w > 1 and len(ys) > w
        ax.plot(xs, ys, color="#4C8DFF", lw=1.0, alpha=0.45 if sm else 1.0)
        if sm:
            acc, out = 0.0, []
            for i, y in enumerate(ys):
                acc += y
                if i >= w:
                    acc -= ys[i - w]
                out.append(acc / min(i + 1, w))
            ax.plot(xs, out, color="#F7C27F", lw=1.6)
        if ys:
            ax.set_title("%s   %s" % (k, fmt(ys[-1])), fontsize=11, loc="left")
        ax.grid(True, lw=0.6)
        ax.set_xlabel(xl, fontsize=9)
        ax.tick_params(labelsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.tight_layout(pad=0.8)

    stem = re.sub(r"[^\w.-]+", "_", name)[:60]
    import io
    if a.inline:
        b = io.BytesIO()
        fig.savefig(b, format="png", dpi=110)
        img = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    else:
        # Named by its content and written only when new: an unchanged curve keeps the same path and file time,
        # so the card's picture map stays the same and a refresh updates the card in place (no frame rebuild).
        b = io.BytesIO()
        fig.savefig(b, format="png", dpi=120)
        png = b.getvalue()
        fname = "curve_%s_h%s.png" % (stem, hashlib.sha256(png).hexdigest()[:16])
        out_dir = os.path.expanduser(a.out) if a.out else os.path.join(os.getcwd(), ".bot", "artifacts", "image-card")
        try:
            os.makedirs(out_dir, exist_ok=True)
            img = os.path.join(out_dir, fname)
            if not os.path.isfile(img):
                with open(img, "wb") as f:
                    f.write(png)
        except OSError:
            out_dir = os.path.join(os.environ.get("TMPDIR", "/tmp"), "image-card")
            os.makedirs(out_dir, exist_ok=True)
            img = os.path.join(out_dir, fname)
            if not os.path.isfile(img):
                with open(img, "wb") as f:
                    f.write(png)
        # the --keep newest per log (by file time), never the one just printed; older timestamped names too
        olds = glob.glob(os.path.join(glob.escape(out_dir), "curve_%s_h*.png" % glob.escape(stem)))
        olds += glob.glob(os.path.join(glob.escape(out_dir), "curve_%s_[0-9]*.png" % glob.escape(stem)))
        olds = sorted((o for o in olds if o != img), key=lambda o: os.path.getmtime(o) if os.path.exists(o) else 0, reverse=True)
        for old in olds[max(0, a.keep - 1):]:
            try:
                os.remove(old)
            except OSError:
                pass

    xv = rows[-1][xk]
    xs_txt = ("line %d" if xk == "__line" else xk + " %s") % (int(xv) if xk == "__line" else fmt(xv))
    title = a.title or "%s · %s" % (name, xs_txt)
    cap = " · ".join("%s %s" % (k, fmt(next((r[k] for r in reversed(rows) if k in r), float("nan")))) for k in keys[:3])
    say({"title": title, "image": img, "caption": cap, "updated": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
         "status": {"text": xs_txt[:14], "tone": "good"}})


def fmt(v):
    if not math.isfinite(v):
        return "–"
    if v == int(v) and abs(v) < 1e6:
        return str(int(v))
    a = abs(v)
    if a >= 1e9:
        return "%.2fB" % (v / 1e9)
    if a >= 1e6:
        return "%.2fM" % (v / 1e6)
    if a >= 100:
        return "%.1f" % v
    if a >= 0.01:
        return "%.3f" % v
    return "%.2e" % v


if __name__ == "__main__":
    main()
