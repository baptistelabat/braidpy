# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The site's front page: everything published on gh-pages, in one list.

Written by .github/gh_pages.sh each time it publishes, from the folders
gh-pages then holds, so it never lists what is gone nor misses what came:

- the documentation, of each release (``0.4.0/``…) and of ``develop/``;
- Braid Studio, of the last release (``studio/``) and of develop
  (``studio-beta/``);
- each open pull request, with its studio (``studio-pr/<n>/``) and its
  documentation (``docs-pr/<n>/``), whichever it has; their titles are
  asked of GitHub as the page opens;
- other branches' studios (``studio-pr/<name>/``).

``studio-pr/`` and ``docs-pr/`` themselves send a visitor on to it.

    python pages_index.py <gh-pages checkout>
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

# A release's documentation: its folder is its version.
RELEASE = re.compile(r"^\d+\.\d+\.\d+$")
# Where a pull request's studio and documentation are, by its number.
STUDIOS, DOCUMENTATION = "studio-pr", "docs-pr"
# The page's words, in English and in French, chosen by the browser's
# language as it opens.
WORDS = {
    "en": {
        "documentation": "Documentation",
        "studio": "Braid Studio",
        "pulls": "Pull requests",
        "branches": "Other branches",
        "release": "release {}",
        "released": "last release",
        "develop": "develop",
        "pull_studio": "studio",
        "pull_documentation": "documentation",
        "pulls_note": "Each until it is closed. Any studio's address ending in "
        "#<number> opens that pull request's.",
        "none": "None open.",
    },
    "fr": {
        "documentation": "Documentation",
        "studio": "Braid Studio",
        "pulls": "Demandes de fusion",
        "branches": "Autres branches",
        "release": "version {}",
        "released": "dernière version",
        "develop": "develop",
        "pull_studio": "studio",
        "pull_documentation": "documentation",
        "pulls_note": "Chacune jusqu'à sa fermeture. L'adresse d'un studio finissant "
        "par #<numéro> ouvre celui de cette demande.",
        "none": "Aucune ouverte.",
    },
}


def _version(name: str) -> tuple[int, ...]:
    return tuple(int(part) for part in name.split("."))


def _folders(root: Path, name: str) -> list[str]:
    where = root / name
    return (
        sorted(p.name for p in where.iterdir() if p.is_dir()) if where.is_dir() else []
    )


def contents(root: Path) -> dict:
    """What gh-pages holds, by kind: see the module."""
    releases = sorted(
        (p.name for p in root.iterdir() if p.is_dir() and RELEASE.match(p.name)),
        key=_version,
        reverse=True,
    )
    pulls: dict[int, list[str]] = {}
    for kind in (STUDIOS, DOCUMENTATION):
        for name in _folders(root, kind):
            if name.isdigit():
                pulls.setdefault(int(name), []).append(kind)
    return {
        "releases": releases,
        "develop": (root / "develop").is_dir(),
        "studio": (root / "studio").is_dir(),
        "studio_beta": (root / "studio-beta").is_dir(),
        "pulls": {n: pulls[n] for n in sorted(pulls, reverse=True)},
        "branches": [n for n in _folders(root, STUDIOS) if not n.isdigit()],
    }


def page(found: dict) -> str:
    """The front page, in HTML, its words put into the browser's language
    as it opens."""

    def link(href: str, key: str, *args: str) -> str:
        return (
            f'<a href="{html.escape(href)}" data-words="{key}" '
            f"data-args='{html.escape(json.dumps(args))}'></a>"
        )

    documentation = [link(f"{v}/", "release", v) for v in found["releases"]]
    if found["develop"]:
        documentation.append(link("develop/", "develop"))
    studios = []
    if found["studio"]:
        studios.append(link("studio/", "released"))
    if found["studio_beta"]:
        studios.append(link("studio-beta/", "develop"))
    pulls = []
    for number, kinds in found["pulls"].items():
        links = [
            link(
                f"{kind}/{number}/",
                f"pull_{'studio' if kind == STUDIOS else 'documentation'}",
            )
            for kind in (STUDIOS, DOCUMENTATION)
            if kind in kinds
        ]
        pulls.append(
            f'<li data-pull="{number}">#{number} <span class="title"></span> '
            + " · ".join(links)
            + "</li>"
        )
    branches = [
        f'<li><a href="{STUDIOS}/{html.escape(b)}/">{html.escape(b)}</a></li>'
        for b in found["branches"]
    ]

    def items(links: list[str]) -> str:
        return "".join(f"<li>{x}</li>" for x in links)

    return f"""<!doctype html>
<!-- Written by .github/pages_index.py each time gh-pages is published to:
   - edit that, not this. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>braidpy</title>
<style>
body {{ font: 16px/1.6 system-ui, sans-serif; max-width: 40rem; margin: 2rem auto;
  padding: 0 1rem; color: #222; background: #fafaf8; }}
h1 {{ font-size: 2.4rem; font-weight: 500; }}
h2 {{ font-size: 1.2rem; margin-top: 1.8rem; }}
ul {{ padding-left: 1.2rem; }}
.note, .title {{ color: #555; }}
</style>
</head>
<body>
<h1>braidpy</h1>
<h2 data-words="documentation"></h2>
<ul>{items(documentation)}</ul>
<h2 data-words="studio"></h2>
<ul>{items(studios)}</ul>
<h2 data-words="pulls"></h2>
<p class="note" data-words="pulls_note"></p>
<ul id="pulls">{"".join(pulls) or '<li data-words="none"></li>'}</ul>
{f'<h2 data-words="branches"></h2><ul>{"".join(branches)}</ul>' if branches else ""}
<script>
const WORDS = {json.dumps(WORDS, ensure_ascii=False)};
const words = WORDS[navigator.language.startsWith("fr") ? "fr" : "en"];
document.documentElement.lang = navigator.language.startsWith("fr") ? "fr" : "en";
for (const node of document.querySelectorAll("[data-words]")) {{
  const args = JSON.parse(node.dataset.args || "[]");
  node.textContent = args.reduce((text, arg) => text.replace("{{}}", arg), words[node.dataset.words]);
}}
// Each pull request's title, asked of GitHub: a project's pages are served
// at <owner>.github.io/<repository>/.
const owner = location.hostname.split(".")[0];
const repository = location.pathname.split("/").filter(Boolean)[0];
fetch(`https://api.github.com/repos/${{owner}}/${{repository}}/pulls?state=open&per_page=100`)
  .then((answer) => (answer.ok ? answer.json() : []))
  .then((open) => {{
    for (const pull of open) {{
      const item = document.querySelector(`[data-pull="${{pull.number}}"] .title`);
      if (item) item.textContent = `${{pull.title}}: `;
    }}
  }})
  .catch(() => {{}});
</script>
</body>
</html>
"""


# Where a visitor to the pull requests' folders is sent: the front page.
_ONWARD = """<!doctype html>
<meta charset="utf-8">
<title>braidpy</title>
<meta http-equiv="refresh" content="0; url=../">
<a href="../">braidpy</a>
"""


def write(root: Path) -> None:
    """The front page written into a gh-pages checkout, and the pull
    requests' folders sending visitors on to it."""
    (root / "index.html").write_text(page(contents(root)))
    for name in (STUDIOS, DOCUMENTATION):
        if (root / name).is_dir():
            (root / name / "index.html").write_text(_ONWARD)


if __name__ == "__main__":
    write(Path(sys.argv[1]))
