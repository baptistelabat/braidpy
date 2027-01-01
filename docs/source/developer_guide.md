# Developer guide

How braidpy is worked on: setting it up, the rules it is written by, its
tests, its documentation and its releases. Braid Studio, the web page, has a
page of its own: [Braid Studio's internals](braid_studio_internals.md).

```{toctree}
:maxdepth: 1

braid_studio_internals.md
private_sites.md
```

## Setting up

From a clone of the repository (on the `develop` branch), with
[uv](https://docs.astral.sh/uv/), the project's package manager:

```sh
make install-uv            # uv itself, if missing
uv sync --all-extras --dev # braidpy, its extras and the tools to work on it
pre-commit install         # format and lint each commit
make help                  # every target, with what it does
```

The project's Python is in `.python-version`; every Python braidpy supports
is tested daily (see below). It is 3.12, a version everything installs on
without building from source; CI runs the quick tests on the newest Python
supported.

## Where things are

- `src/braidpy/` — the library. A module per idea; each module's docstring
  says what it is for, and {doc}`reference` lists them by area.
- `web/` — Braid Studio: the page, its workers, and `build.py`, which makes
  the site.
- `tests/` — pytest tests; `tests/js/` runs the page's JavaScript in Node for
  them.
- `docs/source/` — these pages.
- `examples/` — short scripts using braidpy, and the console tour `make
  demo` runs.
- `scripts/` — the documentation's figures (`gen_docs_figures.py`) and the
  demo pages (`gen_demos.py`, `gen_braid_geometry_demo.py`), each run from
  the repository's root.

## How braidpy is written

These are the rules braidpy is worked on by, for people and for Claude
alike; they are kept in `CLAUDE.md`, at the root of the repository.

```{include} ../../CLAUDE.md
:start-line: 1
:heading-offset: 1
```

Code and comments are in English, with Google-style docstrings and type
hints throughout.

## Tests and CI

- `make test` runs the quick tests, in parallel: every test but those marked
  `@pytest.mark.slow`, in a couple of minutes. CI runs them on every push.
- `make test-all` runs every test, as CI does daily on every Python
  supported, and on demand (`workflow_dispatch`).
- `make test-changed` runs only the tests touching code changed since they
  last ran (pytest-testmon).
- `make typecheck`, `make lint` and `make duplicates` check types, style and
  code copied rather than shared, in Python and JavaScript.
- `make layers` checks that each of braidpy's areas imports only from those
  below it: applications, catalogs, visualization, manufacturing, geometry,
  core and foundation, from the top, their modules listed in
  `pyproject.toml`'s `[tool.importlinter]`.
- `.github/workflows/braid_studio.yml` builds Braid Studio and makes a braid
  of every kind in a browser, and publishes it: a release's under
  `studio/`, `develop`'s under `studio-beta/`, each pull request's under
  `studio-pr/<number>/` (see [Braid Studio's
  internals](braid_studio_internals.md)).

## Documentation

`make docs` builds these pages in `docs/build/html`, with Sphinx and MyST.
They are in three parts — the user manual, the theory manual and this
guide — and each page links to others rather than repeat them. The figures
are drawn by `scripts/gen_docs_figures.py` from braidpy's own functions: change one,
draw them again.

A subject is introduced by a picture of it in Braid Studio, before it is
explained. Each picture is described in `docs/screenshots.toml` — the braid,
by the studio's own address, and what the view shows — and taken by
`make docs-screenshots`, which builds the studio and opens each in a
headless browser, into `docs/source/screenshots/`. A page shows one by its
name, with a caption:

````md
```{screenshot} plait
The plait, typed as its braid word.
```
````

Its alt text comes from its description, and clicking it, or the *Open in
Braid Studio* link its caption ends with, opens the same braid in Braid
Studio (`docs/source/_ext/screenshot.py`). A page links to the studio
anywhere with the `studio` role, by a picture's name or by the studio's
own address: `` {studio}`made on a disk <kongo_disk>` ``,
`` {studio}`the plait <source=word&word=1 -2&n_strands=3&repeat=6>` ``. The pictures may
be a little behind the studio between releases, but not at one:
`docs/source/screenshots/manifest.json` records what each was taken from,
`make docs` says how many are behind, and `make release` refuses to tag
while any is (`python3 web/docs_screenshots.py --check` says which).

On every push to `develop` that touches the pages or the
code they are drawn from, the documentation workflow (`docs.yml`) builds
them and publishes them to GitHub Pages under `develop/`; on every push to
a pull request that does, under `docs-pr/<number>/`, taken down once it is
closed (and, should that be missed, at the next publishing, which takes
down the pages of every pull request no longer open); and when a version is
tagged, under the version. The site's front
page lists them all, with Braid Studio's, and is written again each time
(`.github/pages_index.py`). `make doc-deploy` publishes a release's by
hand, from `main`, should its workflow have failed.

## Releasing

A release needs `uv`. Its steps, each by its own command, so that one
failing stops the rest:

1. **On `develop`, a release PR** sets the version in `pyproject.toml`,
   `server.json` (twice), `CITATION.cff` (and its date) and `uv.lock`
   (`uv lock`), writes `CHANGELOG.md`'s
   section for the version and its date (a short summary of what the merged
   pull requests since the last release changed, as the GitHub release's
   notes say it; the changelog takes no line from each pull request), and takes the
   documentation's pictures of Braid Studio again
   (`make docs-screenshots`), so that they show the release. From
   anywhere the studio can't be opened, name the branch
   `release-<version>`: the pull request's build takes them
   (`braid_studio.yml`) and pushes them, one commit, to the branch
   `<branch>-pictures` (and keeps them as the run's `docs-screenshots`
   artifact). Commit them to the pull request:
   `git fetch origin <branch>-pictures && git checkout FETCH_HEAD -- docs/source/screenshots`.
2. **Merge `develop` into `main`** by a pull request from `develop`, merged
   with a merge commit, not squashed, so that `main` keeps `develop`'s
   history.
3. **`make release`**, from `main` (`scripts/release.sh`). It checks
   everything before it changes anything, and stops at the first that
   fails, saying what to do:
   - that this is `main`, with nothing uncommitted;
   - that `main` fast-forwards to `origin/main`;
   - that `server.json`, `CITATION.cff` and `CHANGELOG.md` agree with
     `pyproject.toml`'s version;
   - that no tag of that version exists, here or on GitHub;
   - that the documentation's pictures of Braid Studio show it as it is.

   Then it tags `main` with the version and pushes the tag. The release
   workflow (`release.yml`) builds the package and publishes it on PyPI,
   refusing a tag that is not `pyproject.toml`'s version; the tag also
   publishes the release's documentation, under its version (`docs.yml`),
   and its Braid Studio, under `studio/` (`braid_studio.yml`).
   Once the package is published, the workflow also makes the tag's GitHub
   release: the changelog's summary of the version, then the merged pull
   requests since the last release as GitHub lists them (one already made by
   hand is left as it is).

If a tag went onto the wrong commit, nothing was published: the workflow
refused it. Take it away, here and on GitHub, and run `make release` again:

```sh
git tag -d 0.4.0
git push origin :refs/tags/0.4.0
```

A release is cut every two or three weeks while the API still moves: each
break costs less made sooner, and `CHANGELOG.md` is what the people using
braidpy read to follow it.
