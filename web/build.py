# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Assemble Braid Studio as a static site.

The page is plain files: the page itself, three.js, and braidpy as a wheel
for Pyodide to install in the browser.  Pyodide itself is loaded from
its CDN, or from wherever ``?pyodide=`` says.  With them, what braidpy
would otherwise say in every browser, said here once: what the page can
make, so that its form is filled before Python has started, and the
catalog of braids by topology (:mod:`braidpy.apps.topology_catalog`), some ten
seconds here, minutes there.

Run from the repository root, after ``npm install`` in ``web/``::

    python web/build.py            # writes web/site/
    python -m http.server -d web/site

"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Optional

WEB = Path(__file__).resolve().parent
ROOT = WEB.parent
# The page's settling, run by Node on the braids made with the site
# (settle_node.js): what it runs, and where what it made is kept between
# builds, by what went in.
SETTLING = [
    "settle_node.js",
    "settle.js",
    "tighten.js",
    "rope.js",
    "form.js",
    "carried.js",
    "marudai.js",
    "b3d.js",
    "frames.js",
]
SETTLED_CACHE = Path(os.environ.get("BRAID_STUDIO_SETTLED", WEB / ".settled"))
# What braidpy says once for the site — its catalogs (_data) and the braids
# made with it, before settling (_premade) — kept between builds by what
# says it: braidpy's code and this script.  Minutes of making, done again
# only when either changes; a change to the page alone makes nothing again.
MADE_CACHE = Path(os.environ.get("BRAID_STUDIO_MADE", WEB / ".made"))
# What says it, from the repository's root: every file under these.
MAKING = ["src/braidpy", "pyproject.toml", "web/build.py"]
# Hex digits of a fingerprint naming a version of the page's files, or of a
# wheel: enough that two versions never share one.
FINGERPRINT = 10
# How hard the braids made with the site are gzipped (_compressed): the most,
# as it costs only the build; a browser unpacks any level as fast.
GZIP_LEVEL = 9
PAGE = [
    # The front page: the braids to look up, each to open in the studio.
    "index.html",
    "home.js",
    # Another build of the studio, by a number after the "#".
    "elsewhere.js",
    # The studio.
    "make.html",
    "style.css",
    # The page, in modules (app.js says what each is).
    "app.js",
    "page.js",
    "fields.js",
    "diagram.js",
    "word.js",
    "starts.js",
    "schemes.js",
    "movetext.js",
    "machine.js",
    "gears.js",
    "gearmodel.js",
    "editor.js",
    "bobbins.js",
    "spec.js",
    "workers.js",
    "defaults.js",
    "scene.js",
    "frames.js",
    "insets.js",
    "trackmarks.js",
    "info.js",
    "links.js",
    "section.js",
    "colours.js",
    "controls.js",
    "settings.js",
    "mysettings.js",
    "suggestion.js",
    "suggest.js",
    "i18n.js",
    # Its workers, and what they load.
    "worker.js",
    "settle.js",
    "tighten.js",
    "rope.js",
    "form.js",
    "carried.js",
    "marudai.js",
    "b3d.js",
]
# What the site calls itself, whom it credits and where it links: this
# repository's Braid Studio, unless another profile is given (--profile).
PROFILE = WEB / "profile.toml"
# Each language's words, by their English (web/i18n.js), every one offered
# by the page's menu.
LOCALES = WEB / "locales"
THREE = WEB / "node_modules" / "three"


def _fingerprinted(wheel: Path) -> str:
    """A wheel moved into a folder named by its fingerprint, and its path
    from the wheels' folder.  A wheel keeps its name from one build to the
    next — braidpy's version — and a browser holding it would install the
    old one with a new page, whose catalogue then names braids the old
    braidpy does not know; under a new folder it is a new file.  Its name
    is kept as it is, which Pyodide reads it by."""
    fingerprint = hashlib.sha256(wheel.read_bytes()).hexdigest()[:FINGERPRINT]
    (wheel.parent / fingerprint).mkdir()
    wheel.rename(wheel.parent / fingerprint / wheel.name)
    return f"{fingerprint}/{wheel.name}"


def _wheel(source: str | Path, out: Path) -> Path:
    """Build one wheel of ``source`` — a directory or a source package."""
    before = set(out.glob("*.whl"))
    if shutil.which("uv"):
        command = ["uv", "build", "--wheel", "-o", str(out), str(source)]
    else:
        command = [sys.executable, "-m", "pip", "wheel", "--no-deps", "-w", str(out)]
        command.append(str(source))
    subprocess.run(command, check=True, cwd=ROOT)
    made = set(out.glob("*.whl")) - before
    if len(made) != 1:
        raise RuntimeError(f"Expected one wheel from {source}, got {made}.")
    return made.pop()


# braidpy's dependencies that the page needs and Pyodide does not bring: pure
# Python, so a wheel from PyPI as it is.  (numpy, Pyodide's own, is loaded by
# name; the others, for drawing or for what the page does not ask, are left.)
PAGE_DEPENDENCIES = ("hershey-fonts",)


def _downloaded(requirement: str, out: Path) -> Path:
    """The wheel of a pure-Python dependency, from PyPI, as it is."""
    before = set(out.glob("*.whl"))
    if shutil.which("uvx"):
        command = ["uvx", "pip"]
    else:
        command = [sys.executable, "-m", "pip"]
    command += ["download", "--no-deps", "--only-binary", ":all:", "-d", str(out)]
    subprocess.run([*command, requirement], check=True, cwd=ROOT)
    made = set(out.glob("*.whl")) - before
    if len(made) != 1:
        raise RuntimeError(f"Expected one wheel of {requirement}, got {made}.")
    return made.pop()


# A page file named in another, in double quotes, as a module's imports, a
# worker, importScripts and the page's stylesheet and script name them:
# "name.js", "./name.js".
_NAMED = re.compile(r'"(\./)?([\w.-]+\.(?:js|css))"')
# A page's parts kept only when a key of the profile is set (or, with
# "not", only when it is not): a whole line or more, markers on lines of
# their own, or a few words.
_IF = r"<!-- if (not )?(\w+) -->"
_END = r"<!-- end if -->"
_LINES = re.compile(rf"^[ \t]*{_IF}\n(.*?)^[ \t]*{_END}\n", re.MULTILINE | re.DOTALL)
_WORDS = re.compile(rf"{_IF}(.*?){_END}", re.DOTALL)
_FILLED = re.compile(r"\{\{(\w+)\}\}")


def profile(path: Path = PROFILE) -> dict[str, Any]:
    """A site's profile: what it calls itself, whom it credits and where it
    links.  It gives every key this repository's own profile gives, and no
    other: a site built from braidpy decides each, a key added here
    included, rather than taking this one's.  Its ``packages``, given from
    where the profile is, come back as absolute paths."""
    given = tomllib.loads(path.read_text())
    expected = tomllib.loads(PROFILE.read_text())
    if given.keys() != expected.keys():
        raise SystemExit(
            f"{path} gives {sorted(given)}; a profile gives {sorted(expected)}."
        )
    given["packages"] = [str((path.parent / p).resolve()) for p in given["packages"]]
    return given


def _rendered(text: str, site: dict[str, Any]) -> str:
    """A page filled with its site's profile: ``{{key}}`` by its value, a
    part kept or left out as its key is set or not."""

    def value(key: str) -> Any:
        if key not in site:
            raise RuntimeError(f"The page asks for {key!r}, which no profile gives.")
        return site[key]

    def kept(block: re.Match) -> str:
        negated, key, body = block.groups()
        return body if bool(value(key)) != bool(negated) else ""

    def filled(named: re.Match) -> str:
        escaped = html.escape(str(value(named.group(1))), quote=False)
        return escaped.replace('"', "&quot;")

    return _FILLED.sub(filled, _WORDS.sub(kept, _LINES.sub(kept, text)))


def locale(language: str, packages: Sequence[str] = ()) -> str:
    """The page's words in every language of ``web/locales/`` (web/i18n.js),
    as the module the page imports, opening in ``language``: each
    ``<code>.toml`` a text by its English; English needs none.  Each of the
    site's ``packages`` adds the words of its own braids from its own
    ``locales/``, kept out of braidpy's."""
    catalogs: dict[str, dict[str, str]] = {}
    for folder in [LOCALES, *(Path(p) / "locales" for p in packages)]:
        for source in sorted(folder.glob("*.toml")):
            catalogs.setdefault(source.stem, {}).update(
                tomllib.loads(source.read_text())
            )
    if language != "en" and language not in catalogs:
        raise SystemExit(f"No words in {language!r}: no {LOCALES}/{language}.toml.")
    return (
        "// The page's words in each language, written by web/build.py from\n"
        "// web/locales/: see web/i18n.js.\n"
        f"export const language = {json.dumps(language)};\n"
        f"export const catalogs = {json.dumps(catalogs, ensure_ascii=False, indent=0)};\n"
    )


def _copy_page(site: Path, about: dict[str, Any]) -> None:
    """The page's own files, each naming the others with the page's version,
    its HTML filled with the site's profile (``about``), and its words in
    the site's language (:func:`locale`).

    The version is a fingerprint of all of them: a browser holding an old
    copy of any file fetches the new one, and never mixes old modules with
    new ones.  Modules import each other both ways, so a file's own
    fingerprint could not go into the files that name it."""
    texts = {}
    for name in PAGE:
        text = (WEB / name).read_text()
        texts[name] = _rendered(text, about) if name.endswith(".html") else text
    texts["locale.js"] = locale(str(about["language"]), about["packages"])
    digest = hashlib.sha256()
    for name, text in texts.items():
        digest.update(name.encode() + b"\0" + text.encode())
    version = digest.hexdigest()[:FINGERPRINT]

    def stamp(named: re.Match) -> str:
        here, name = named.groups()
        if name not in texts:
            return named.group(0)
        return f'"{here or ""}{name}?v={version}"'

    for name, text in texts.items():
        for module in re.findall(r'(?:from|import) "\./([^"]+)"', text):
            if module not in texts:
                raise RuntimeError(f"{name} imports {module}, which is not in PAGE.")
        # A worker's own scripts, too: those named outright, not a URL
        # put together.
        for loaded in re.findall(r"importScripts\(([^)]*)\)", text):
            for given in loaded.split(","):
                script = re.fullmatch(r'\s*"([^"]+)"\s*', given)
                if script and script.group(1) not in PAGE:
                    raise RuntimeError(
                        f"{name} loads {script.group(1)}, which is not in PAGE."
                    )
        (site / name).write_text(_NAMED.sub(stamp, text))


def _braidpy(script: str, packages: Sequence[str] = ()) -> subprocess.CompletedProcess:
    """A Python script run with braidpy and all it needs: the project's own
    environment, with the site's ``packages`` (without uv, installed in it
    already)."""
    if shutil.which("uv"):
        command = ["uv", "run", "--project", str(ROOT)]
        for package in packages:
            command += ["--with", package]
        command += ["python", "-c", script]
    else:
        command = [sys.executable, "-c", script]
    return subprocess.run(command, check=True, cwd=ROOT, capture_output=True, text=True)


def _premade(site: Path, packages: Sequence[str] = ()) -> None:
    """Every braid the page offers as it comes, made once here
    (``braidpy.apps.web.premade``): a visitor choosing one sees it at once,
    without waiting for Python — the biggest sinnets took minutes."""
    script = f"from braidpy.apps import web; web.premade({str(site / 'made')!r})"
    _braidpy(script, packages)


def _settled(site: Path, cache: Path = SETTLED_CACHE) -> None:
    """Every braid made with the site, settled as the page would settle it
    as it comes (settle_node.js runs the page's own settle.js): a visitor
    choosing one is shown it settled at once, rather than after a minute
    or more on the marudai.

    Settling them all takes some twenty minutes of a processor, so each is
    kept in ``cache`` by what went into it — the braid as laid, and the
    settling's code — and settled again only when either changes.  What is
    no longer asked for is cleared from the cache.  Without Node, the page
    settles them itself, as before.
    """
    from concurrent.futures import ThreadPoolExecutor

    if not shutil.which("node"):
        print("No Node: the braids made with the site are left for the page to settle.")
        return
    made = site / "made"
    code = hashlib.sha256(b"".join((WEB / name).read_bytes() for name in SETTLING))
    index = json.loads((made / "index.json").read_text())
    cache.mkdir(parents=True, exist_ok=True)

    def settle(entry: dict) -> None:
        laid = made / entry["file"]
        key = code.copy()
        key.update(laid.read_bytes())
        kept = cache / f"{key.hexdigest()}.json"
        if not kept.exists():
            fresh = kept.with_suffix(".part")
            done = subprocess.run(
                ["node", str(WEB / "settle_node.js"), str(laid), str(fresh)],
                check=False,
            )
            if done.returncode:
                # Left for the page to settle, as it would without Node.
                print(f"Not settled: {entry['spec']}")
                return
            fresh.replace(kept)
        entry["settled"] = laid.stem + ".settled.json"
        shutil.copyfile(kept, made / entry["settled"])
        entry["key"] = kept.name

    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        list(pool.map(settle, index))
    kept = {cache / e.pop("key") for e in index if "key" in e}
    for stale in set(cache.glob("*.json")) - kept:
        stale.unlink()
    (made / "index.json").write_text(json.dumps(index))


def _compressed(site: Path) -> None:
    """The braids made with the site, gzipped: a tenth of their size or less,
    and the site within what GitHub Pages will serve.  The page unpacks each
    as it fetches it (workers.js), natively.  Done last, so that what they
    are made and settled from, and the settled cache's keys, are the braids
    themselves; written the same every time, the same braid unchanged."""
    made = site / "made"
    index = json.loads((made / "index.json").read_text())
    for entry in index:
        for key in ("file", "settled"):
            if key not in entry:
                continue
            plain = made / entry[key]
            packed = plain.with_name(plain.name + ".gz")
            packed.write_bytes(gzip.compress(plain.read_bytes(), GZIP_LEVEL, mtime=0))
            plain.unlink()
            entry[key] = packed.name
    (made / "index.json").write_text(json.dumps(index))


def _data(site: Path, packages: Sequence[str] = ()) -> None:
    """What braidpy says once, for every visit, as JSON: the page's
    catalog — what it can make, offered before Python has started — the
    catalog of braids by topology, and the table of braids the front
    page lists (``braids.json``).  Made by braidpy with all it
    needs, in the project's own environment."""
    script = (
        "import json, sys; from braidpy.apps import web; "
        "from braidpy.apps.topology_catalog import export; "
        "topologies = export(); "
        "json.dump({'catalog': web.catalog(), 'topologies': topologies, "
        "'braids': web.braids(topologies)}, sys.stdout)"
    )
    _as_json(site, json.loads(_braidpy(script, packages).stdout))


def _as_json(site: Path, data: dict) -> None:
    """Each entry of ``data``, written as ``name.json``; the catalog, as
    ``catalogue.json`` too, while the sites built before it fetch that."""
    for name, value in data.items():
        (site / f"{name}.json").write_text(json.dumps(value))
    (site / "catalogue.json").write_text(json.dumps(data["catalog"]))


def fingerprint(tops: Sequence[Path]) -> str:
    """A hash of files and folders, whole: each file's path and bytes, in
    order, Python's caches left out.  Two trees share it only when every
    file of them is the same.

    Args:
        tops: The files and folders.

    Returns:
        The hash, in hexadecimal.
    """
    key = hashlib.sha256()
    for top in tops:
        files = sorted(top.rglob("*")) if top.is_dir() else [top]
        for path in files:
            if path.is_file() and "__pycache__" not in path.parts:
                key.update(str(path.relative_to(top.parent)).encode())
                key.update(path.read_bytes())
    return key.hexdigest()


def _making_key(packages: Sequence[str]) -> str:
    """A hash of everything that says the site's catalogs and the braids
    made with it: braidpy's code, this script, and the site's own packages
    (their folders, whole)."""
    return fingerprint([*(ROOT / name for name in MAKING), *map(Path, packages)])


def _made_kept(site: Path, key: str, premade: bool, cache: Path = MADE_CACHE) -> bool:
    """The catalogs, and the braids made with the site if ``premade``, as
    kept under ``key`` by an earlier build, copied into ``site``: True if
    they were there to copy."""
    kept = cache / key
    wanted = ["data", "made"] if premade else ["data"]
    if not all((kept / part).is_dir() for part in wanted):
        return False
    # A keep that was cut short (a failed build saves its cache too) has no
    # index of the braids made: not kept, to be made again.
    if premade and not (kept / "made" / "index.json.gz").is_file():
        return False
    for path in (kept / "data").iterdir():
        shutil.copyfile(path, site / path.name)
    if premade:
        made = site / "made"
        made.mkdir()
        for packed in (kept / "made").iterdir():
            (made / packed.name.removesuffix(".gz")).write_bytes(
                gzip.decompress(packed.read_bytes())
            )
    print(
        f"Catalogs{' and braids made' if premade else ''} kept from before ({key[:FINGERPRINT]})"
    )
    return True


def _keep_made(site: Path, key: str, premade: bool, cache: Path = MADE_CACHE) -> None:
    """The catalogs, and the braids made with the site if ``premade``, kept
    under ``key`` for the next build; what was kept under any other key
    goes."""
    kept = cache / key
    if kept.exists():
        shutil.rmtree(kept)
    (kept / "data").mkdir(parents=True)
    for name in ("catalog", "topologies", "braids", "catalogue"):
        shutil.copyfile(site / f"{name}.json", kept / "data" / f"{name}.json")
    if premade:
        (kept / "made").mkdir()
        for path in (site / "made").iterdir():
            (kept / "made" / f"{path.name}.gz").write_bytes(
                gzip.compress(path.read_bytes(), GZIP_LEVEL, mtime=0)
            )
    for other in cache.iterdir():
        if other.is_dir() and other != kept:
            shutil.rmtree(other)


def build(
    site: Path,
    premade: bool = True,
    about: Path = PROFILE,
    documentation: Optional[str] = None,
) -> None:
    if not (THREE / "build" / "three.module.js").exists():
        raise SystemExit("three.js is missing: run `npm install` in web/ first.")
    if site.exists():
        shutil.rmtree(site)
    site.mkdir(parents=True)

    described = profile(about)
    if documentation is not None:
        # Where this build is published: a pull request's studio, a level
        # deeper than the others, links to the documentation of develop.
        described["documentation"] = documentation
    _copy_page(site, described)
    if not described["indexed"]:
        # Search engines read it only at a host's root: a site served there.
        (site / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    key = _making_key(described["packages"])
    if not _made_kept(site, key, premade):
        _data(site, described["packages"])
        if premade:
            _premade(site, described["packages"])
        _keep_made(site, key, premade)
    if premade:
        _settled(site)
        _compressed(site)
    else:
        # None made: an empty index, which the page asks for all the same,
        # rather than a missing one, which a browser reports as an error.
        (site / "made").mkdir()
        (site / "made" / "index.json").write_text("[]")
    vendor = site / "vendor" / "three"
    (vendor / "addons" / "controls").mkdir(parents=True)
    shutil.copy2(THREE / "build" / "three.module.js", vendor / "three.module.js")
    (vendor / "addons" / "exporters").mkdir(parents=True)
    for addon in [
        "controls/OrbitControls.js",
        "exporters/STLExporter.js",
        "exporters/OBJExporter.js",
    ]:
        shutil.copy2(THREE / "examples" / "jsm" / addon, vendor / "addons" / addon)
    shutil.copy2(THREE / "LICENSE", vendor / "LICENSE")

    wheels = site / "wheels"
    wheels.mkdir()
    braidpy = _wheel(ROOT, wheels)
    needed = [_downloaded(name, wheels) for name in PAGE_DEPENDENCIES]
    # The site's own packages, installed after braidpy, whose catalogs
    # they add to (braidpy.catalogs.entry.extended).
    own = [_wheel(package, wheels) for package in described["packages"]]
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    (wheels / "manifest.json").write_text(
        json.dumps(
            {
                "version": version,
                "wheels": [_fingerprinted(w) for w in (braidpy, *needed, *own)],
            },
            indent=2,
        )
    )
    # uv build leaves a .gitignore of "*" beside its wheels: published by
    # committing to gh-pages, they would be left out, and the page would
    # find no braidpy.
    for ignore in site.rglob(".gitignore"):
        ignore.unlink()
    # GitHub Pages: serve the files as they are.
    (site / ".nojekyll").write_text("")
    print(f"Braid Studio written to {site}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--out", type=Path, default=WEB / "site", help="Where to write the site."
    )
    parser.add_argument(
        "--no-premade",
        action="store_true",
        help="Leave out the braids made with the site: quicker, for trying the page.",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        default=PROFILE,
        help="What the site calls itself, whom it credits and where it links.",
    )
    parser.add_argument(
        "--documentation",
        help="Where the front page links to the documentation, if not where the profile says.",
    )
    args = parser.parse_args()
    build(
        args.out,
        premade=not args.no_premade,
        about=args.profile,
        documentation=args.documentation,
    )


if __name__ == "__main__":
    main()
