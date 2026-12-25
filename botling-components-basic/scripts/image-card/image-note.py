#!/usr/bin/env python3
"""Preprocess script for script-image-card: an existing picture (+ a note) -> picture card JSON.

Usage:
  python3 image-note.py IMAGE [--title TEXT] [--caption TEXT] [--note TEXT] [--status TEXT] [--tone good|warning|bad|neutral]
                              [--out DIR] [--keep 3] [--no-copy] [--inline]
  python3 image-note.py --run /abs/script.sh [args...] [same options before --run]

IMAGE: a .png/.jpg/.jpeg/.gif/.webp file (absolute, ~/ or relative to the current folder, file:// accepted).
--run SCRIPT ARGS...: run your own "fetch + draw" script first (no stdin, 50 s limit); its LAST stdout line is the
  picture: an image path, or JSON {"image", "title"?, "caption"?, "note"?, "status"?} whose fields fill the gaps.
  Everything after --run is the script and its arguments.
The picture is copied to --out (default: <current folder>/.bot/artifacts/image-card) under a name holding its modification
time, so a redrawn file is never shown stale from caching (only the --keep newest copies per picture are kept);
--no-copy prints the original path; --inline prints a data: URI (small pictures only: the card output limit is 1 MB).
Defaults: title = file name, updated = the file's modification time.
Prints one line of JSON: {title, image, caption?, note?, updated, status?}; on a problem {error, title} (exit 0).
"""
import argparse, base64, glob, json, os, re, shutil, subprocess, sys, time

EXT = re.compile(r"\.(png|jpe?g|gif|webp)$", re.I)
MIME = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp"}


def say(o):
    print(json.dumps({k: v for k, v in o.items() if v not in (None, "")}, ensure_ascii=False))
    sys.exit(0)


def redact(s):
    return re.sub(r'(?i)((?:pass(?:word|wd)?|token|secret|api[_-]?key|authorization|bearer)\S*\s*[=:]\s*)\S+', r'\1***', s)


def main():
    argv = sys.argv[1:]
    run = []
    if "--run" in argv:
        i = argv.index("--run")
        argv, run = argv[:i], argv[i + 1:]
        if not run:
            say({"error": "--run needs a script path."})
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?" if run else None, default="")
    for o in ("title", "caption", "note", "status", "tone", "out"):
        ap.add_argument("--" + o, default="")
    ap.add_argument("--keep", type=int, default=3)
    ap.add_argument("--no-copy", action="store_true")
    ap.add_argument("--inline", action="store_true")
    a = ap.parse_args(argv)
    extra = {}
    path = a.image
    if run:
        try:
            p = subprocess.run(run, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=50)
        except subprocess.TimeoutExpired:
            say({"error": "Script timed out after 50 s.", "title": a.title})
        except OSError as e:
            say({"error": "Cannot run %s (%s). Make it executable or give it a shebang." % (run[0], e.strerror), "title": a.title})
        tail = redact("\n".join(p.stderr.strip().splitlines()[-5:]))[-600:]
        if p.returncode != 0:
            say({"error": "Script exited with code %d.%s" % (p.returncode, ("\n" + tail) if tail else ""), "title": a.title})
        lines = [l.strip() for l in p.stdout.splitlines() if l.strip()]
        if not lines:
            say({"error": "Script printed nothing; its last stdout line must be an image path or JSON.", "title": a.title})
        last = lines[-1]
        if last.startswith("{"):
            try:
                extra = json.loads(last)
            except ValueError:
                say({"error": "Last stdout line looks like JSON but is invalid.", "title": a.title})
            path = str(extra.get("image") or "")
        else:
            path = last
    path = path.strip()
    if path.startswith("file://"):
        path = path[7:]
    path = os.path.abspath(os.path.expanduser(path)) if path else ""
    title = a.title or str(extra.get("title") or "") or (os.path.splitext(os.path.basename(path))[0] if path else "Picture")
    if not path or not os.path.isfile(path):
        say({"error": "Image not found: " + (path or "(none)"), "title": title})
    m = EXT.search(path)
    if not m:
        say({"error": "Not a .png/.jpg/.gif/.webp picture: " + os.path.basename(path), "title": title})
    mt = os.path.getmtime(path)
    if a.inline:
        if os.path.getsize(path) > 700_000:
            say({"error": "Picture too big for --inline (over 700 KB); leave --inline out.", "title": title})
        img = "data:%s;base64,%s" % (MIME[m.group(1).lower()], base64.b64encode(open(path, "rb").read()).decode())
    elif a.no_copy:
        img = path
    else:
        out_dir = os.path.expanduser(a.out) if a.out else os.path.join(os.getcwd(), ".bot", "artifacts", "image-card")
        stem = re.sub(r"[^\w.-]+", "_", os.path.splitext(os.path.basename(path))[0])[:60]
        ext = m.group(0).lower()
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            out_dir = os.path.join(os.environ.get("TMPDIR", "/tmp"), "image-card")
            os.makedirs(out_dir, exist_ok=True)
        img = os.path.join(out_dir, "pic_%s_%d%s" % (stem, int(mt * 1000), ext))
        if os.path.abspath(path) != img and not os.path.isfile(img):
            shutil.copyfile(path, img)
        for old in sorted(glob.glob(os.path.join(glob.escape(out_dir), "pic_%s_[0-9]*%s" % (glob.escape(stem), ext))), reverse=True)[max(1, a.keep):]:
            try:
                os.remove(old)
            except OSError:
                pass
    status = None
    if a.status:
        status = {"text": a.status[:14], "tone": a.tone or "neutral"}
    elif extra.get("status"):
        status = extra["status"]
    say({"title": title, "image": img, "caption": a.caption or str(extra.get("caption") or ""),
         "note": a.note or str(extra.get("note") or ""),
         "updated": str(extra.get("updated") or "") or time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(mt)),
         "status": status})


if __name__ == "__main__":
    main()
