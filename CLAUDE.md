# braidpy: working notes for Claude

## Before writing anything, look for it

Most things braidpy needs already exist somewhere in it. Search first (by
name and by idea: `git grep`, the module docstrings), and extend what is
there rather than write a second one. Places that have been rewritten by
mistake before:

| Need | Already in |
|---|---|
| Read a braid word from text | `braidword.parse_word` |
| Permutation, purity, cycles, closing repeats | `pure_braid` |
| Ring words, turns, `solid_word` / `ring_moves` | `annulus_braid` |
| A laid rope's or a braided tube's shape, in closed form | `geometry.tubes` |
| Lay a word as curves or points, read a word back | `geometry.parametric_strand` (`strand_paths`, `sample_strands`, `SampledStrand`), `geometry.symmetric_braid.braid_word` |
| Linking numbers, from a word or from yarns | `linking` |
| Alexander polynomial, Burau matrix | `properties`, `braid.reduced_burau_generator` |
| Compare braids, find similar ones | `similarity`; among the catalogue's, `catalogs.braids.similar` |
| Braids by topology, and every way of making each | `apps.topology_catalog` |
| A braid as neighbours swapping places round a ring: the step to other ways of making it | `making.ring_program` |
| A braid as a punchcard for the Jacquard lace machine | `making.lace` |
| A hexagonal machine: six-slot gears on a grid, a programme, with or without two-slot rotors as switches | `making.horn_gear.hexagonal`; its grid and programmes, light, `making.hexagonal` |
| A machine driven gear by gear from a programme, bobbins in shared notches | `making.horn_gear.jacquard.ProgrammedMachine` |
| A braid as moves on a kumihimo disk | `making.disk` |
| A braid as a sinnet on Ashley's stand, found by searching | `making.ashley` |
| A sinnet's bobbins going round its track plan, and the braid made by them | `making.track_plan` (a port of `web/bobbins.js`), `making.carried.eyes_job` |
| A sinnet from the shape it takes, as Ashley draws it | `making.ashley.sinnet_from_shape` |
| A shape as cells on a grid (square, diagonal, triangular), its outline | `making.ashley.grid_shape`, `grid_outline` |
| From a sinnet's moves back to its shape | `making.ashley.move_groups`, `shapes_from_moves` |
| Which of the book's sinnets a shape draws | `catalogs.solid_sinnets.DRAWN` |
| A word's repeating unit | `pure_braid.repeating_unit` |
| Uniform braids, braids of one track, searched for, the shortest period they allow | `one_track`; a machine's tracks, `making.horn_gear.tracks.tracks` |
| A braid of braids: strands made bundles, a braid inside each, and found again | `cabling` (`cable`, `cable_each`, `slid_to_end`, `find_cabling`); in the studio, `apps.web.cables` |
| Yarn physics, a marudai, in Python | `geometry.rope`, `geometry.form`, `making.marudai` (ports of `web/*.js`) |
| Colours, Plotly play/pause controls | `utils.PALETTE`, `utils.play_controls` |
| A catalogue of braids | `catalogs.entry.Entry`, each catalogue's `CATALOG` |
| Your own horn gear machine drawn: snap places, meshing, the graph written | `web/gearmodel.js` (drawn by `web/gears.js`) |
| Defaults and limits for the web page | `apps/web/_settings.py` |
| The page in another language: a text by its English | `web/i18n.js`, `web/locales/` |

## Rules

- **Areas, each importing only from those below.** From the top:
  applications (Studio, MCP), catalogs, visualization, manufacturing,
  geometry, core, foundation; the modules of each are listed in
  `pyproject.toml`'s `[tool.importlinter]`, and `make layers` checks them.
  A new module goes in its area's list; an import going up is mended, never
  let through.
- **Dependencies are allowed.** Before writing something low level (fonts,
  geometry, file formats), look for a maintained library and use it: add it to
  `pyproject.toml`'s `dependencies`. What Braid Studio runs in the page needs
  it too: Pyodide brings numpy, and a pure-Python one goes in
  `PAGE_DEPENDENCIES` in `web/build.py`, which bundles its wheel.
- **One implementation.** Do not copy code between modules, nor between
  Python and JavaScript. `make duplicates` checks both and runs in CI.
- **JavaScript only where the browser needs speed.** When a Python algorithm
  must also run in the page (as `web/tighten.js` does `geometry.take_off.tighten_yarns`),
  the Python is the reference and a test runs both and compares them
  (`tests/test_tighten_js.py`). Where the JavaScript came first, a Python
  port step for step is checked the same way, bead for bead with the maths
  library rounded alike (`tests/js_maths.py`; `braidpy.making.marudai`,
  `braidpy.geometry.rope`, `braidpy.geometry.form`): change one, change the other. JavaScript test cases run only what is
  JavaScript's: geometry going in and checks coming out are done in Python,
  with braidpy (`tests/test_rope.py`).
- **Documentation links, it does not restate.** If a method is described on
  one page, other pages link to it and say only what differs.
- **Data apart from code.** Defaults, limits, titles and catalogues are data
  (`apps/web/_settings.py`, the `CATALOG`s), not literals inside functions.
- **No magic numbers.** A number that means something (a size, a margin, a
  factor) gets a name and a comment saying what it is, once, beside its
  kin (`REACH`, `THICK`, `CLEAR` in `making.marudai`), and is written as that
  name, or derived from it, wherever it is used: `CLEAR * THICK`, never
  `2.2`.
- **A unit in the name, unless SI.** A quantity in another unit carries it
  as a suffix: `bobbin_diameter_mm`, `mm_per_unit`. One in the drawing's own
  units, or in whatever unit it is given, says so in its docstring.
- **`Optional[X]` for an optional argument, `X | None` for the rest.** A
  parameter whose default is `None`, meaning "not given", is `Optional[X]`.
  A parameter that takes `None` as a value of its own (with no default, or
  another default, as `limit: int | None = 10000`, None for no limit), a
  return, an attribute and an element type are `X | None`.
- **Refactoring keeps results.** Check outputs are the same before and after
  (for `braidpy.apps.web`, the same JSON for every build); say so in the PR, and
  say what changes when something does.
- **The page's words are English, their French beside them.** A sentence
  added to or changed on Braid Studio, in Python or in JavaScript, gets
  its line in `web/locales/fr.toml` (a pattern for one with numbers or
  names in it); `tests/test_i18n_js.py` checks the pages and catalogues.
- **American spelling for names, prose as you like.** Names braidpy
  defines, in Python and JavaScript, say `color`, `center`, `neighbor`,
  `catalog`, as Python and its libraries do — no exceptions. Comments,
  docstrings and pages may be British. Strings and JSON keys are data and
  keep their spelling. A name renamed keeps its old one working, warning
  (`braidpy._renamed`), for the release that renames it and one more, and
  goes at the next; `tests/test_spelling.py` checks the spelling.
- **Commit only what you mean to.** `git add` named paths, never a whole
  directory: `web/site/` and `web/node_modules/` are build output.

## Before pushing

```sh
make lint && make typecheck && make test && make duplicates && make layers
```

`make test` is the quick run CI makes on every push: every test but those
marked `slow`, in parallel. `make test-all` runs the slow ones too, as CI
does daily; run it when a change touches what they test. `make
test-changed` runs only the tests touching code changed since they last ran
(pytest-testmon). A test that takes seconds is marked
`@pytest.mark.slow`.
