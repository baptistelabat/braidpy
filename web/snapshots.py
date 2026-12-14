# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Take a picture of every braid the front page lists, settled, as the
studio shows it.

Each braid of braids.json is opened in the built studio (make.html), in a
headless browser; made with the site, it is shown settled at once.  The 3D
view is then drawn into a small picture, kept beside the site as
snapshots/<key>.webp, for the front page's table (home.js).

    python web/build.py && python web/snapshots.py

Pictures are kept between runs in ``web/.snapshots`` (or wherever
``BRAID_STUDIO_SNAPSHOTS`` says), each filed under a hash of what it shows —
the braid as made and settled with the site — and of the code drawing it:
only a braid new or changed is pictured again.  Several are pictured at
once, one page each.

The last picture of each braid is kept too, by its name
(``latest/<key>.webp``): with ``--stale``, a braid whose picture is not
kept as it now is shown with that one rather than pictured again.  The
pull requests' and develop's studios are so published in minutes, their
pictures perhaps a little behind the braids; the night's build and a
release's picture every braid as it is.

It needs a browser, as web/smoke_test.py does; a site built without one
has no pictures, and its front page shows none.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

from smoke_test import SITE, _serve

WEB = Path(__file__).resolve().parent
# Where pictures are kept between runs, by what they show.
CACHE = Path(os.environ.get("BRAID_STUDIO_SNAPSHOTS", WEB / ".snapshots"))
# The code a picture is drawn by: changed, every braid is pictured again.
# The rest of the page is not counted; the full build, daily, pictures all.
DRAWING = [
    "snapshots.py",
    "scene.js",
    "frames.js",
    "colours.js",
    "defaults.js",
    "package-lock.json",
]

# Where the last picture of each braid is kept, in the cache, by its name.
LATEST = "latest"
# The picture, in pixels: twice the front page's 96 × 128, for sharp screens.
WIDTH, HEIGHT = 192, 256
# The browser's window: the studio's panel beside a view of the picture's
# shape, twice its size, to draw it well.
PANEL = 360
VIEW_SCALE = 2
# How good the pictures are, 0 to 1: small files, the eye sees no loss.
QUALITY = 0.8
# Milliseconds left for the view, framed close, to be drawn before it is read.
SETTLE_DRAWING_MS = 500

# The view, drawn into a picture of its own, its middle kept: what the
# studio frames is in the middle.
_DRAWN = """([width, height, quality]) => {
  const view = document.querySelector('#viewer canvas');
  const picture = document.createElement('canvas');
  picture.width = width;
  picture.height = height;
  const scale = Math.max(width / view.width, height / view.height);
  const w = view.width * scale, h = view.height * scale;
  picture.getContext('2d').drawImage(view, (width - w) / 2, (height - h) / 2, w, h);
  return picture.toDataURL('image/webp', quality);
}"""


# When a braid is ready to be pictured: settled; or, for one the page has
# no way of settling, as a weave (the Settle field hidden), made, with
# nothing more being worked on, no "…" in the status.  Waited for settling,
# a weave would never be pictured, each run waiting it out to the timeout.
_DONE = """() => {
  const result = window.braidStudio?.result;
  if (!result) return false;
  if (result.settled) return true;
  const settles = !document.getElementById('settle').closest('label').hidden;
  return !settles && !document.getElementById('status').textContent.includes('…');
}"""


def _spec_key(spec: dict[str, Any]) -> str:
    return json.dumps(spec, sort_keys=True)


def picture_keys(site: Path) -> dict[str, str]:
    """Each braid's name in the cache: a hash of the drawing code, of its
    spec, and of the files it was made and settled in with the site.  A
    braid not made with the site has none: it is pictured every time.

    Args:
        site: The built site.

    Returns:
        By braid key (braids.json's ``key``), its picture's file name.
    """
    drawing = hashlib.sha256(b"".join((WEB / name).read_bytes() for name in DRAWING))
    made = site / "made"
    index = json.loads((made / "index.json").read_text()) if made.exists() else []
    files = {
        _spec_key(e["spec"]): [e[k] for k in ("file", "settled") if k in e]
        for e in index
    }
    keys = {}
    for braid in json.loads((site / "braids.json").read_text()):
        spec = _spec_key(braid["spec"])
        if spec not in files:
            continue
        key = drawing.copy()
        key.update(spec.encode())
        for name in files[spec]:
            key.update((made / name).read_bytes())
        keys[braid["key"]] = f"{key.hexdigest()}.webp"
    return keys


async def _picture(context, url: str, timeout_s: float) -> bytes:
    page = await context.new_page()
    try:
        await page.goto(url)
        await page.wait_for_function(_DONE, timeout=timeout_s * 1000)
        # The braid alone, framed close, drawn before it is read.
        await page.evaluate("() => window.braidStudio.portrait()")
        await page.wait_for_timeout(SETTLE_DRAWING_MS)
        data = await page.evaluate(_DRAWN, [WIDTH, HEIGHT, QUALITY])
        return base64.b64decode(data.split(",", 1)[1])
    finally:
        await page.close()


async def take(args: argparse.Namespace) -> int:
    from playwright.async_api import TimeoutError as PlaywrightTimeout
    from playwright.async_api import async_playwright

    site, cache = args.site, args.cache
    braids = json.loads((site / "braids.json").read_text())
    keys = picture_keys(site)
    out = site / "snapshots"
    out.mkdir(exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    server = _serve(site)
    base = f"http://127.0.0.1:{server.server_address[1]}/make.html"
    query = f"?pyodide={quote(args.pyodide)}" if args.pyodide else ""
    missed: list[str] = []
    kept = 0
    to_take = []
    latest = cache / LATEST
    latest.mkdir(parents=True, exist_ok=True)
    behind = 0
    for braid in braids:
        cached = cache / keys[braid["key"]] if braid["key"] in keys else None
        last = latest / f"{braid['key']}.webp"
        if cached is not None and cached.exists():
            shutil.copyfile(cached, out / f"{braid['key']}.webp")
            shutil.copyfile(cached, last)
            kept += 1
        elif args.stale and last.exists():
            shutil.copyfile(last, out / f"{braid['key']}.webp")
            behind += 1
        else:
            to_take.append((braid, cached))
    print(
        f"{kept} of {len(braids)} pictures kept from before, {behind} perhaps "
        f"behind their braid; taking {len(to_take)}"
    )
    async with async_playwright() as playwright:
        launch: dict[str, Any] = {
            "args": ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"]
        }
        if args.chromium:
            launch["executable_path"] = args.chromium
        browser = await playwright.chromium.launch(**launch)
        # One context for them all: Pyodide and the page are fetched once.
        context = await browser.new_context(
            viewport={
                "width": PANEL + WIDTH * VIEW_SCALE,
                "height": HEIGHT * VIEW_SCALE,
            }
        )
        at_once = asyncio.Semaphore(args.jobs)

        async def one(braid: dict[str, Any], cached: Path | None) -> None:
            async with at_once:
                started = time.time()
                url = base + query + "#" + urlencode(braid["spec"])
                try:
                    picture = await _picture(context, url, args.timeout)
                except PlaywrightTimeout:
                    missed.append(braid["key"])
                    print(f"MISS {braid['key']:40} not settled in {args.timeout:.0f}s")
                    return
                (out / f"{braid['key']}.webp").write_bytes(picture)
                (latest / f"{braid['key']}.webp").write_bytes(picture)
                if cached is not None:
                    cached.write_bytes(picture)
                print(
                    f"ok   {braid['key']:40} {time.time() - started:5.1f}s "
                    f"{len(picture) / 1000:5.1f} kB",
                    flush=True,
                )

        await asyncio.gather(*(one(braid, cached) for braid, cached in to_take))
        await browser.close()
    server.shutdown()
    # What no braid listed shows any more goes.
    for stale in set(cache.glob("*.webp")) - {cache / k for k in keys.values()}:
        stale.unlink()
    listed = {latest / f"{braid['key']}.webp" for braid in braids}
    for gone in set(latest.glob("*.webp")) - listed:
        gone.unlink()
    print(f"{len(braids) - len(missed)} of {len(braids)} braids pictured")
    return 1 if missed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pyodide", help="Where Pyodide is; its CDN if not given.")
    parser.add_argument("--chromium", help="A Chromium to use instead of Playwright's.")
    parser.add_argument("--site", type=Path, default=SITE, help="The built site.")
    parser.add_argument(
        "--cache",
        type=Path,
        default=CACHE,
        help="Where pictures are kept between runs.",
    )
    parser.add_argument(
        "--stale",
        action="store_true",
        help="Show a braid by its last picture, if any, rather than picture it again.",
    )
    # Seconds per braid: a braid word waits for Python, and the biggest, of
    # 20 strands, takes minutes.
    parser.add_argument("--timeout", type=float, default=300, help="Seconds per braid.")
    parser.add_argument(
        "--jobs",
        type=int,
        default=os.cpu_count() or 1,
        help="Braids pictured at once; one per processor if not given.",
    )
    return asyncio.run(take(parser.parse_args()))


if __name__ == "__main__":
    sys.exit(main())
