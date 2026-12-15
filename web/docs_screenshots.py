# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Take the documentation's pictures of Braid Studio.

Each picture is described in ``docs/screenshots.toml``: the braid, by the
studio's own address; what the view shows (its tick boxes, the making's
slider); and what is kept (the whole window, the 3D view, the card, the
form).  This opens each in the built studio, in a headless browser, waits
for the braid to be made and settled, and keeps it as
``docs/source/screenshots/<name>.webp``, at twice the window's pixels, for
sharp screens.  The pages show them as any image.

    make docs-screenshots                         # build the studio, take all
    python web/docs_screenshots.py --behind       # only those behind the code
    python web/docs_screenshots.py --only plait   # only these
    python web/docs_screenshots.py --check        # which are behind; no browser

A picture may be a little behind the studio between releases: the
documentation is read for what a braid looks like, not for its last pixel.
But a release is shown as it is.  So each picture is recorded in
``docs/source/screenshots/manifest.json`` with a fingerprint of what it was
taken from — its description, and the studio's code, braidpy's included —
and ``--check`` says which no longer match.  ``make release`` refuses to tag
while any does (scripts/release.sh); ``make docs`` only says so.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

from build import ROOT, WEB, fingerprint, tomllib
from smoke_test import SITE, _serve

# What the pictures show, one table each.
SHOTS = ROOT / "docs" / "screenshots.toml"
# Where they are kept, with the record of what each was taken from.
OUT = ROOT / "docs" / "source" / "screenshots"
MANIFEST = OUT / "manifest.json"
# What the studio shows a braid with: the page, and braidpy, which makes it.
# A change to any is a change the pictures may show.
STUDIO = [
    *sorted(WEB.glob("*.js")),
    *sorted(WEB.glob("*.html")),
    *sorted(WEB.glob("*.css")),
    WEB / "locales",
    ROOT / "src" / "braidpy",
]
# The browser's window, in pixels, unless a picture says otherwise.
WINDOW = (1400, 900)
# How good the pictures are, 0 to 100: small files, the eye sees no loss.
QUALITY = 82
# Seconds a braid may take to be made and settled before it is given up.
TIMEOUT_S = 600
# Milliseconds left for the view to be drawn again after a box is ticked or
# the slider moved, before it is taken.
REDRAWN_MS = 800
# How far one step of the mouse wheel zooms the view, in the wheel's pixels,
# and the milliseconds left between steps for the view to follow.
WHEEL_STEP = 400
WHEEL_MS = 200
# What the braid is waited for: settled, or, for a braid only made, made;
# either way with nothing more being worked on, no "…" in the status.  A
# braid is shown settled first as laid, then as each stage of its settling
# ends — made by its carriers, the simulation starts after — so the state
# must hold QUIET_MS on end, looked at every POLL_MS, to be the last.
_IDLE = "!document.getElementById('status').textContent.includes('…')"
WAITS = {
    "settled": f"() => Boolean(window.braidStudio?.result?.settled) && {_IDLE}",
    "made": f"() => Boolean(window.braidStudio?.result) && {_IDLE}",
}
QUIET_MS = 5000
POLL_MS = 500
# Trimmed to what is drawn (trim): pixels nearer the background's colour than
# this, each of red, green and blue, 0 to 255, are background; and the margin
# kept round the rest, in the picture's pixels.
TRIM_TOLERANCE = 12
TRIM_MARGIN = 40
# The margin kept round the parts of the page a picture is cut to, in the
# page's pixels.
CROP_MARGIN = 6
# The band round a picture's edge that trimming does not look at, in the
# page's pixels: the margin round the part cut to, and the border, a pixel
# or two, the part may have.
TRIM_EDGE = CROP_MARGIN + 2
# How many times the window may be made taller for the parts cut to to fit.
FIT_TRIES = 4


def shots() -> list[dict[str, Any]]:
    """The pictures, as docs/screenshots.toml describes them."""
    return tomllib.loads(SHOTS.read_text())["shot"]


def scale() -> int:
    """Pixels taken for each of the page's, as docs/screenshots.toml says."""
    return tomllib.loads(SHOTS.read_text())["scale"]


def studio_code() -> str:
    """A fingerprint of the studio's code, braidpy's included."""
    return fingerprint(STUDIO)


def described(shot: dict[str, Any]) -> str:
    """A fingerprint of what a picture is to show."""
    return hashlib.sha256(json.dumps(shot, sort_keys=True).encode()).hexdigest()


def behind(manifest: dict[str, Any], code: str) -> dict[str, str]:
    """Each picture that no longer shows what it would now, and why."""
    found = {}
    for shot in shots():
        name = shot["name"]
        kept = manifest.get(name)
        if kept is None or not (OUT / f"{name}.webp").exists():
            found[name] = "not taken"
        elif kept["described"] != described(shot):
            found[name] = "described otherwise since"
        elif kept["code"] != code:
            found[name] = "taken with older code"
    return found


def _manifest() -> dict[str, Any]:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def _address(base: str, query: str, shot: dict[str, Any]) -> str:
    if shot.get("page", "make") == "front":
        return f"{base}index.html{query}"
    return f"{base}make.html{query}#{urlencode(shot['spec'])}"


def _wait_quiet(page, condition: str) -> None:
    """Wait until ``condition`` (JavaScript) has held QUIET_MS on end."""
    page.wait_for_function(condition, timeout=TIMEOUT_S * 1000)
    held = 0
    waited = 0
    while held < QUIET_MS:
        page.wait_for_timeout(POLL_MS)
        waited += POLL_MS
        held = held + POLL_MS if page.evaluate(condition) else 0
        if waited > TIMEOUT_S * 1000:
            page.wait_for_function("() => false", timeout=1)


def _trimmed(picture, margin: int = TRIM_MARGIN):
    """The picture cut to what differs from its background, with a margin:
    its edge band (TRIM_EDGE), where the borders round the part cut to
    show, left out, and the background the colour just inside it."""
    from PIL import Image, ImageChops

    edge = TRIM_EDGE * scale()
    rgb = picture.convert("RGB")
    inside = rgb.crop((edge, edge, rgb.width - edge, rgb.height - edge))
    background = inside.getpixel((0, 0))
    plain = Image.new("RGB", inside.size, background)
    differs = (
        ImageChops.difference(inside, plain)
        .convert("L")
        .point(lambda v: 255 if v > TRIM_TOLERANCE else 0)
    )
    box = differs.getbbox()
    if box is None:
        return picture
    left, top, right, bottom = (side + edge for side in box)
    return picture.crop(
        (
            max(0, left - margin),
            max(0, top - margin),
            min(picture.width, right + margin),
            min(picture.height, bottom + margin),
        )
    )


def _take(page, shot: dict[str, Any], url: str) -> bytes:
    """The picture, as PNG: the page opened, the braid made and settled,
    the view set as described, and the part kept."""
    page.goto(url)
    if shot.get("page", "make") == "front":
        page.wait_for_selector("tbody tr", timeout=TIMEOUT_S * 1000)
    else:
        _wait_quiet(page, WAITS[shot.get("wait", "settled")])
        # The view's tick boxes, by their ids, ticked or not as described.
        page.evaluate("() => { document.querySelector('details.menu').open = true; }")
        for box, ticked in shot.get("view", {}).items():
            page.set_checked(f"#{box}", ticked)
        page.evaluate("() => { document.querySelector('details.menu').open = false; }")
        if "made" in shot:
            page.evaluate(
                """(fraction) => {
                  const slider = document.getElementById('made');
                  slider.value = String(Math.round(fraction * Number(slider.max)));
                  slider.dispatchEvent(new Event('input'));
                }""",
                shot["made"],
            )
        if shot.get("portrait"):
            page.evaluate("() => window.braidStudio.portrait()")
        if shot.get("zoom"):
            # Steps of the mouse wheel over the view: out, for more of it seen,
            # or in (negative).
            box = page.locator("#viewer canvas").bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            for _ in range(abs(shot["zoom"])):
                page.mouse.wheel(0, WHEEL_STEP if shot["zoom"] > 0 else -WHEEL_STEP)
                page.wait_for_timeout(WHEEL_MS)
    # What is clicked first, in order: a menu opened, a section unfolded.
    for part in shot.get("click", []):
        page.locator(_selector(part)).first.click()
        page.wait_for_timeout(REDRAWN_MS)
    for details in shot.get("open", []):
        page.evaluate(f"() => {{ document.getElementById({details!r}).open = true; }}")
    # Parts of the page out of the picture's way: the card over the view, say,
    # by its id, or by a CSS selector (".toolbar").
    for part in shot.get("hide", []):
        selector = part if part[0] in ".#" else f"#{part}"
        page.evaluate(
            "(s) => document.querySelectorAll(s).forEach((e) => { e.style.visibility = 'hidden'; })",
            selector,
        )
    page.wait_for_timeout(REDRAWN_MS)
    crop = shot.get("crop", "page")
    if crop == "page":
        return page.screenshot()
    # A part below the window's bottom would come out blank, its panel
    # scrolling within the window: the window made taller until it fits,
    # a few times, as a taller window may lay the page out taller.
    for _ in range(FIT_TRIES):
        box = _around(page, crop, shot["name"])
        window = page.viewport_size
        bottom = math.ceil(box["y"] + box["height"])
        if window is None or bottom <= window["height"]:
            break
        page.set_viewport_size({"width": window["width"], "height": bottom})
        page.wait_for_timeout(REDRAWN_MS)
    return page.screenshot(clip=_around(page, crop, shot["name"]), full_page=True)


def _selector(part: str) -> str:
    """A part of the page: by its id if a bare name, else as Playwright
    takes it (CSS, ``:has-text()``…)."""
    return f"#{part}" if part.replace("-", "").replace("_", "").isalnum() else part


def _around(page, crop: str | list[str], name: str) -> dict[str, float]:
    """The box round every part named, with a margin, in the page's pixels."""
    boxes = []
    for part in [crop] if isinstance(crop, str) else crop:
        box = page.locator(_selector(part)).first.bounding_box()
        if box is None:
            raise SystemExit(f"{name}: {part!r} is not on the page, or not shown.")
        boxes.append(box)
    scroll = page.evaluate("() => [window.scrollX, window.scrollY]")
    left = min(b["x"] for b in boxes) - CROP_MARGIN + scroll[0]
    top = min(b["y"] for b in boxes) - CROP_MARGIN + scroll[1]
    right = max(b["x"] + b["width"] for b in boxes) + CROP_MARGIN + scroll[0]
    bottom = max(b["y"] + b["height"] for b in boxes) + CROP_MARGIN + scroll[1]
    return {
        "x": max(0, left),
        "y": max(0, top),
        "width": right - max(0, left),
        "height": bottom - max(0, top),
    }


def take(args: argparse.Namespace) -> int:
    from PIL import Image
    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright

    code = studio_code()
    manifest = _manifest()
    wanted = shots()
    if args.only:
        unknown = set(args.only) - {s["name"] for s in wanted}
        if unknown:
            raise SystemExit(f"No such picture: {', '.join(sorted(unknown))}")
        wanted = [s for s in wanted if s["name"] in args.only]
    elif args.behind:
        late = behind(manifest, code)
        wanted = [s for s in wanted if s["name"] in late]
    print(f"Taking {len(wanted)} pictures")
    OUT.mkdir(parents=True, exist_ok=True)
    server = _serve(args.site)
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    query = f"?pyodide={quote(args.pyodide)}" if args.pyodide else ""
    missed: list[str] = []
    with sync_playwright() as playwright:
        launch: dict[str, Any] = {}
        if args.chromium:
            launch["executable_path"] = args.chromium
        browser = playwright.chromium.launch(**launch)
        for shot in wanted:
            width, height = shot.get("window", WINDOW)
            page = browser.new_page(
                viewport={"width": width, "height": height}, device_scale_factor=scale()
            )
            try:
                png = _take(page, shot, _address(base, query, shot))
            except PlaywrightTimeout:
                missed.append(shot["name"])
                print(f"MISS {shot['name']:28} not made in {TIMEOUT_S} s", flush=True)
                continue
            finally:
                page.close()
            picture = OUT / f"{shot['name']}.webp"
            image = Image.open(io.BytesIO(png))
            if shot.get("trim"):
                image = _trimmed(image)
            image.save(picture, "WEBP", quality=QUALITY, method=6)
            manifest[shot["name"]] = {"described": described(shot), "code": code}
            print(
                f"ok  {shot['name']:28} {picture.stat().st_size / 1000:6.1f} kB",
                flush=True,
            )
        browser.close()
    server.shutdown()
    names = {s["name"] for s in shots()}
    MANIFEST.write_text(
        json.dumps({k: v for k, v in sorted(manifest.items()) if k in names}, indent=2)
        + "\n"
    )
    for gone in set(OUT.glob("*.webp")) - {OUT / f"{n}.webp" for n in names}:
        gone.unlink()
    return 1 if missed else 0


def check() -> int:
    late = behind(_manifest(), studio_code())
    for name, why in late.items():
        print(f"behind  {name:28} {why}")
    if late:
        print(
            f"{len(late)} of {len(shots())} pictures of Braid Studio are behind it: "
            "make docs-screenshots takes them again."
        )
        return 1
    print(f"All {len(shots())} pictures of Braid Studio show it as it is.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="Say which are behind; take none."
    )
    parser.add_argument("--behind", action="store_true", help="Take only those behind.")
    parser.add_argument("--only", nargs="+", help="Take only these, by name.")
    parser.add_argument("--site", type=Path, default=SITE, help="The built site.")
    parser.add_argument("--pyodide", help="Where Pyodide is; its CDN if not given.")
    parser.add_argument("--chromium", help="A Chromium to use instead of Playwright's.")
    args = parser.parse_args()
    return check() if args.check else take(args)


if __name__ == "__main__":
    sys.exit(main())
