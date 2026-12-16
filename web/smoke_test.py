# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Open the built Braid Studio in a browser and make a braid of every kind.

Serves ``web/site`` locally, opens it in headless Chromium through
Playwright, and for each source checks that braidpy, running in the page,
made the braid and every yarn was drawn — with nothing logged as an error;
for the plait, that the card says what else makes it, and how to make it
on a disk or a lace machine; and for a machine, a lace or a hexagonal one,
that its handle turns it a step.

    python web/build.py
    python web/smoke_test.py                       # Pyodide from its CDN
    python web/smoke_test.py --pyodide /pyodide/   # or from the site itself

Needs ``pip install playwright`` and ``playwright install chromium``.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import math
import socketserver
import sys
import threading
import time
from pathlib import Path
from urllib.parse import quote, urlencode

SITE = Path(__file__).resolve().parent / "site"

# Small braids of every kind, and how many yarns each should draw.
CASES = [
    ({"source": "word", "word": "1 -2", "n_strands": 3, "repeat": 3}, 3),
    ({"source": "kumihimo", "pattern": "SR", "n_strands": 8, "repeat": 2}, 8),
    ({"source": "mobidai", "name": "KONGO_8", "cycles": 2}, 8),
    ({"source": "sinnet", "name": "abok_3042", "cycles": 1}, 8),
    # A sinnet from the shape it is to take: the book's #3045, ten strands.
    (
        {
            "source": "shape",
            "shape": "triangle",
            "size": 2,
            "cycles": 1,
        },
        10,
    ),
    ({"source": "machine", "name": "tubular_8", "cycles": 1}, 8),
    # Laid on its fell ring, a machine's braid can be settled by physics.
    ({"source": "machine", "name": "flat_3", "cycles": 1, "settle": "physics"}, 3),
    # Tightened as a length of an endless braid.
    ({"source": "machine", "name": "tubular_8", "cycles": 1, "settle": "endless"}, 8),
    # A machine of your own, written as the gears that mesh.
    (
        {
            "source": "machine",
            "name": "custom",
            "graph": "A-B B-C C-D D-A",
            "n_slots": 4,
            "cycles": 1,
        },
        8,
    ),
    # And one of split gears: three plaits round a gear split in three.
    (
        {
            "source": "machine",
            "name": "custom",
            "graph": "H1-A H2-B H3-C H1+H2+H3",
            "n_slots": 3,
            "cycles": 1,
        },
        9,
    ),
    # And made by its carriers going round.
    ({"source": "machine", "name": "flat_3", "cycles": 1, "settle": "carriers"}, 3),
    # A lace machine, its card turning the gears; its handle too.
    ({"source": "lace", "name": "lace_plait", "cycles": 2}, 3),
    # A hexagonal machine, without switches and with; its handle too.
    ({"source": "hexagonal", "name": "hex_lace_7", "cycles": 1}, 12),
    ({"source": "hexagonal", "name": "hex_switched_7", "cycles": 1}, 14),
    # And one of your own programme.
    (
        {
            "source": "hexagonal",
            "name": "custom",
            "radius": 1,
            "switches": "no",
            "program": "...+.../+...++./.++...+",
            "cycles": 1,
        },
        12,
    ),
    # And a card of your own: every gear turning on a ring of 6.
    (
        {
            "source": "lace",
            "name": "custom",
            "n_gears": 6,
            "card": "101010 010101",
            "cycles": 1,
        },
        6,
    ),
    (
        {
            "source": "sinnet",
            "name": "custom",
            "counts": "2 1 2 1 2 1",
            "moves": "1>5, 4>2, 5>3, 2>6, 3>1, 6>4",
            "cycles": 1,
        },
        9,
    ),
]

# The plait, as a braid word and on its machine: each also made as the other.
ALSO_MADE = [("word", "1 -2"), ("name", "flat_3")]

# A small design as braid3d saves it, imported on the mobidai page: four
# yarns a quarter turn apart, two of them moving three eighths round, and
# how many yarns it should draw (braidpy.apps.b3d).
B3D_DESIGN = {
    "nThreads": 4,
    "threadStates": [{"colour": c} for c in (0xE41A1C, 0x377EB8, 0x4DAF4A, 0x984EA3)],
    "steps": [
        {
            "type": None,
            "moves": [],
            "poss": [{"angle": k * 0.5 * math.pi, "id": str(k)} for k in range(4)],
        },
        {"type": "threadMove", "moves": [{"from": 0.0, "to": 0.75 * math.pi}]},
        {"type": "threadMove", "moves": [{"from": math.pi, "to": -0.25 * math.pi}]},
    ],
}
B3D_YARNS = 4


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def _serve(site: Path) -> socketserver.TCPServer:
    handler = functools.partial(_Quiet, directory=str(site))
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _front_page(browser, base: str, query: str) -> bool:
    """The front page lists every braid of braids.json, filters them, and
    sends an address naming a braid on to the studio."""

    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    listed = len(json.loads((SITE / "braids.json").read_text()))
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(base + query)
        page.wait_for_function(
            f"() => document.querySelectorAll('#braids tbody tr').length === {listed}",
            timeout=30000,
        )
        page.fill("#strands_min", "3")
        page.fill("#strands_max", "3")
        page.wait_for_function(
            "() => [...document.querySelectorAll('#braids tbody tr')]"
            ".every((row) => row.cells[2].textContent === '3')",
            timeout=10000,
        )
        shown = page.locator("#braids tbody tr").count()
        # An old address, opened afresh.
        old = browser.new_page()
        old.goto(base + query + "#" + urlencode({"source": "word", "word": "1 -2"}))
        old.wait_for_url("**/make.html*", timeout=10000)
        old.close()
        ok = 0 < shown < listed and not errors
    except PlaywrightTimeout as error:
        ok, shown = False, 0
        errors.append(str(error).splitlines()[0])
    print(
        f"{'ok  ' if ok else 'FAIL'} front page: {listed} braids listed, "
        f"{shown} of 3 strands, an old address sent on to the studio"
        + (f"  errors: {errors}" if errors else "")
    )
    page.close()
    return ok


def _typed_gears(browser, base: str, query: str) -> bool:
    """A machine of your own, typed in: the machine is made of the text.

    Every ask has braidpy make the machine from its graph again, seconds
    for one of many gears, so the page asks once the typing stops
    (machine.js) and the worker answers only the newest ask (worker.js).
    Typed a keystroke at a time, the machine drawn is still the text's
    when the keys stop, and the text is left as it was typed.
    """
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    page = browser.new_page(viewport={"width": 1200, "height": 800})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(base + "make.html" + query)
        page.wait_for_function(
            "() => document.getElementById('source').options.length > 0",
            timeout=120000,
        )
        page.select_option("#source", "machine")
        page.wait_for_selector("select[name=name]")
        page.select_option("select[name=name]", "tubular_8")
        page.select_option("select[name=name]", "custom")
        # Your own starts from the machine chosen before, its graph and
        # slots filled once braidpy has said what that machine is; typed
        # before that, braidpy still reads the graph, its slots the default.
        try:
            page.wait_for_function(
                "() => document.querySelector('[name=n_slots]').value !== ''",
                timeout=30000,
            )
        except PlaywrightTimeout:
            pass
        typed = "A-B B-C C-D D-E E-F F-G G-H H-I I-J J-A"
        page.focus("textarea[name=graph]")
        page.keyboard.press("Control+a")
        page.keyboard.press("Delete")
        page.keyboard.type(typed, delay=40)
        page.wait_for_function(
            "() => document.querySelector('.editor.machine small')"
            ".textContent.includes('10 gears')",
            timeout=60000,
        )
        kept = page.input_value("textarea[name=graph]").strip() == typed
        ok = kept and not errors
    except PlaywrightTimeout as error:
        ok = False
        errors.append(str(error).splitlines()[0])
    print(
        f"{'ok  ' if ok else 'FAIL'} typed gears: a machine typed in is made of it"
        + (f"  errors: {errors}" if errors else "")
    )
    page.close()
    return ok


def _rewritten_word(browser, base: str, query: str) -> bool:
    """A braid word rewritten in place: a button by the word has braidpy
    rewrite it (braidpy.apps.web.rewritten), the form filled with what it
    gives, and the braid made again.  Mirrored, 1 2 -3 is 3 -2 -1."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    page = browser.new_page(viewport={"width": 1200, "height": 800})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    spec = {"source": "word", "word": "1 2 -3", "n_strands": 4, "repeat": 1}
    made = "() => document.getElementById('status').textContent.startsWith('Made')"
    try:
        page.goto(base + "make.html" + query + "#" + urlencode(spec))
        page.wait_for_function(made, timeout=300000)
        page.click(".word-rewrites button:text-is('Mirror')")
        page.wait_for_function(
            "() => document.querySelector('[name=word]').value === '3 -2 -1'",
            timeout=120000,
        )
        page.wait_for_function(made, timeout=300000)
        ok = not errors
    except PlaywrightTimeout as error:
        ok = False
        errors.append(str(error).splitlines()[0])
    print(
        f"{'ok  ' if ok else 'FAIL'} rewritten word: mirrored in place, and made"
        + (f"  errors: {errors}" if errors else "")
    )
    page.close()
    return ok


def _shape_on_stand(browser, base: str, query: str) -> bool:
    """A shape's sinnet opened on Ashley's stand from its track plan: the
    sinnet as your own (source "sinnet"), its moves the shape's, and made."""
    from playwright.sync_api import TimeoutError as PlaywrightTimeout

    page = browser.new_page(viewport={"width": 1200, "height": 800})
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    spec = {"source": "shape", "grid": "triangle", "shape": "triangle", "size": 3}
    made = "() => document.getElementById('status').textContent.startsWith('Made')"
    try:
        page.goto(base + "make.html" + query + "#" + urlencode(spec))
        page.wait_for_function(made, timeout=300000)
        page.click('button:text-is("On Ashley\'s stand")')
        page.wait_for_function(
            "() => document.getElementById('source').value === 'sinnet'"
            " && document.querySelector('[name=moves]')?.value",
            timeout=120000,
        )
        page.wait_for_function(made, timeout=300000)
        ok = not errors
    except PlaywrightTimeout as error:
        ok = False
        errors.append(str(error).splitlines()[0])
    print(
        f"{'ok  ' if ok else 'FAIL'} shape on the stand: its sinnet opened as your own, and made"
        + (f"  errors: {errors}" if errors else "")
    )
    page.close()
    return ok


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pyodide", help="Where Pyodide is; its CDN if not given.")
    parser.add_argument("--chromium", help="A Chromium to use instead of Playwright's.")
    parser.add_argument("--screenshots", type=Path, help="Save a picture of each.")
    parser.add_argument("--timeout", type=float, default=300, help="Seconds per page.")
    args = parser.parse_args()

    from playwright.sync_api import TimeoutError as PlaywrightTimeout
    from playwright.sync_api import sync_playwright

    server = _serve(SITE)
    base = f"http://127.0.0.1:{server.server_address[1]}/"
    query = f"?pyodide={quote(args.pyodide)}" if args.pyodide else ""
    failures = 0
    with sync_playwright() as playwright:
        launch = {"args": ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"]}
        if args.chromium:
            launch["executable_path"] = args.chromium
        browser = playwright.chromium.launch(**launch)
        failures += not _front_page(browser, base, query)
        for spec, n_yarns in CASES:
            page = browser.new_page(viewport={"width": 1200, "height": 800})
            errors: list[str] = []
            # Each page's errors to its own list.
            page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
            page.on(
                "console",
                lambda message, errors=errors: (
                    errors.append(message.text) if message.type == "error" else None
                ),
            )
            started = time.time()
            page.goto(base + "make.html" + query + "#" + urlencode(spec))
            page.wait_for_function(
                "() => { const s = document.getElementById('status');"
                " return s.textContent.startsWith('Made') ||"
                " s.classList.contains('error'); }",
                timeout=args.timeout * 1000,
            )
            status = page.text_content("#status")
            drawn = page.evaluate("window.braidStudio.drawn")
            ok = status.startswith("Made") and drawn == n_yarns and not errors
            # Settled as asked, not fallen back to sideways.
            if spec.get("settle") == "physics":
                # In the notes, on their own tab of the card over the view.
                ok = ok and "Settled by physics" in (page.text_content("#notes") or "")
            # A braid made in moves on a disk opens at its beginning: its
            # moves are there to follow, a move at a time.
            if spec["source"] in ("kumihimo", "mobidai", "sinnet"):
                ok = ok and page.evaluate(
                    "Number(document.getElementById('made').value) === 0"
                )
            # Made on a marudai, a moment of its making shows that
            # moment's beads, halfway through its history.
            if spec["source"] == "kumihimo":
                page.evaluate("document.getElementById('view-menu').open = true")
                page.check("#showbeads")
                page.evaluate(
                    "() => { const s = document.getElementById('made');"
                    " s.value = String(Math.round(Number(s.max) / 2));"
                    " s.dispatchEvent(new Event('input')); }"
                )
                ok = ok and page.evaluate("window.braidStudio.frameBeadsShown()")
            # Settled as beads, they are to be seen with the braid, its
            # tubes as wireframes: made by its carriers, with each run.
            if spec.get("settle") in ("carriers", "physics"):
                ok = ok and not page.evaluate(
                    "document.getElementById('beads-check').hidden"
                )
                page.evaluate("document.getElementById('view-menu').open = true")
                page.check("#showbeads")
                page.check("#wireframe")
                ok = (
                    ok
                    and page.evaluate("window.braidStudio.beadsShown()")
                    and not errors
                )
            # A machine's handle turns it a step.
            if spec["source"] in ("machine", "lace", "hexagonal"):
                try:
                    forward = ".handle button[title='Turn the handle a step']"
                    page.wait_for_selector(forward + ":not([disabled])", timeout=30000)
                    page.click(forward)
                    page.wait_for_function(
                        "() => document.querySelector('.handle .step')"
                        ".textContent === 'Step 1'",
                        timeout=30000,
                    )
                except PlaywrightTimeout:
                    ok = False
                    errors.append("the machine's handle did not turn")
            # A sinnet's moves stepped through, the moves typed left as they are.
            if spec["source"] == "sinnet" and "moves" in spec:
                try:
                    typed = page.input_value("textarea[name=moves]")
                    page.click("button[title='Before the first move']")
                    page.click("button[title='A move on']")
                    page.wait_for_function(
                        "() => [...document.querySelectorAll('.handle .step')]"
                        ".some((s) => s.textContent.startsWith('Move 1 of 6'))",
                        timeout=10000,
                    )
                    if page.input_value("textarea[name=moves]") != typed:
                        raise PlaywrightTimeout("the moves changed")
                except PlaywrightTimeout:
                    ok = False
                    errors.append("a sinnet's moves were not stepped through")
            # Two strands coloured at once are a group, recoloured together.
            if spec["source"] == "word":
                try:
                    # On their own tab of the card over the view.
                    page.click("#tab-strands")
                    page.click("#strand-list button[data-strand='0']")
                    page.click(
                        "#strand-list button[data-strand='1']", modifiers=["Shift"]
                    )
                    page.click("#strand-palette .dab[data-colour='#000000']")
                    group = "#strand-groups button[data-strands='0,1']"
                    page.wait_for_selector(group, timeout=10000)
                    page.click(group)
                    page.click("#strand-palette .dab[data-colour='#ffffff']")
                    page.wait_for_function(
                        "() => ['0', '1'].every((i) => document.querySelector("
                        "`#strand-list button[data-strand='${i}']`)"
                        ".style.getPropertyValue('--swatch') === '#ffffff')",
                        timeout=10000,
                    )
                except PlaywrightTimeout:
                    ok = False
                    errors.append("a group of strands was not recoloured together")
            # A braid3d design imported: its moves in the fields, and made.
            if spec["source"] == "mobidai":
                try:
                    page.set_input_files(
                        "input[type=file]",
                        files=[
                            {
                                "name": "design.b3d",
                                "mimeType": "text/plain",
                                "buffer": quote(json.dumps(B3D_DESIGN)).encode(),
                            }
                        ],
                    )
                    page.wait_for_function(
                        "(n) => document.querySelector('[name=name]').value === 'custom'"
                        " && document.getElementById('status').textContent"
                        ".startsWith('Made') && window.braidStudio.drawn === n",
                        arg=B3D_YARNS,
                        timeout=args.timeout * 1000,
                    )
                except PlaywrightTimeout:
                    ok = False
                    errors.append("a braid3d design was not imported and made")
            # Its kin, found in the page from the catalogue made with it.
            kin = ""
            if any(spec.get(key) == value for key, value in ALSO_MADE):
                try:
                    page.wait_for_function(
                        "() => document.getElementById('kin')"
                        ".textContent.includes('Also made as')",
                        timeout=30000,
                    )
                    kin = "  also made as others"
                except PlaywrightTimeout:
                    ok, kin = False, "  no kin shown"
                # And the braid made other ways: a disk, a lace card.
                try:
                    page.wait_for_function(
                        "() => document.getElementById('making')"
                        ".textContent.includes('Lace machine')",
                        timeout=30000,
                    )
                except PlaywrightTimeout:
                    ok, kin = False, kin + ", no other ways to make it shown"
            failures += not ok
            print(
                f"{'ok  ' if ok else 'FAIL'} {spec['source']:9} "
                f"{time.time() - started:5.1f}s  {status}  "
                f"{drawn} of {n_yarns} yarns drawn{kin}"
                + (f"  errors: {errors}" if errors else "")
            )
            if args.screenshots:
                args.screenshots.mkdir(parents=True, exist_ok=True)
                page.wait_for_timeout(500)
                name = str(spec["source"]) + (
                    "_custom" if spec.get("name") == "custom" else ""
                )
                page.screenshot(path=args.screenshots / f"{name}.png")
            page.close()
        failures += not _typed_gears(browser, base, query)
        failures += not _rewritten_word(browser, base, query)
        failures += not _shape_on_stand(browser, base, query)
        browser.close()
    server.shutdown()
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
