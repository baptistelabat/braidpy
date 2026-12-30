# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Loop braids' track plans, as Braid Studio makes them
(:mod:`braidpy.making.loop_plan`): a row of turned and straight transfers,
made as a sinnet on Ashley's stand, a plan or several one after another."""

from __future__ import annotations

import re
from collections.abc import Callable

from braidpy.apps.web._settings import OWN, Loop
from braidpy.apps.web._spec import _numbers, defaults
from braidpy.apps.web._types import Entry, Result, Source, Spec
from braidpy.apps.web.shapes import _sinnet_result


def _sections(text: str, cycles: int) -> list[tuple[str, int]]:
    """The sections typed, a line each: its transfers, then how many cycles
    it is made, as ``XXOX 3``; the page's cycles where there is no number."""
    sections = []
    for line in text.splitlines():
        found = re.fullmatch(r"\s*([XxOo0,\s]*?)\s*(?:[x×*:]?\s*(\d+))?\s*", line)
        if not line.strip():
            continue
        if found is None or not found.group(1).strip():
            raise ValueError(
                f"A section is its transfers, X or O, and its cycles: {line!r}."
            )
        sections.append((found.group(1), int(found.group(2) or cycles)))
    if not sections:
        raise ValueError("Give the transfers, X for turned and O for straight.")
    return sections


def _from_loop(spec: Spec) -> Result:
    """A loop braid's track plan made as a sinnet, flat or round a core."""
    from braidpy.making.loop_plan import (
        loop_plan,
        loop_plan_svg,
        loop_sections_sinnet,
        loop_sinnet,
        parse_flags,
    )

    layout = Loop.layout.read(spec)
    if layout not in Loop.layouts:
        raise ValueError(f"No layout {layout!r}: one of {sorted(Loop.layouts)}.")
    ring = layout == "ring"
    cycles = Loop.cycles.read(spec)
    turned = sorted(set(_numbers(Loop.turned.read(spec) or "0", "tracks")) - {0})
    sections = [
        (parse_flags(flags), n) for flags, n in _sections(Loop.plan.read(spec), cycles)
    ]
    if len(sections) == 1:
        flags, cycles = sections[0]
        sinnet = loop_sinnet(loop_plan(flags, ring), turned=turned)
        called = f"Track plan {flags},"
    else:
        sinnet = loop_sections_sinnet(sections, ring, turned=turned)
        called = "Track plans " + ", ".join(f"{f} x{n}" for f, n in sections) + ","
        cycles = 1
    if sinnet.n_strands > Loop.most_strands:
        raise ValueError(f"That is over {Loop.most_strands} strands.")
    result = _sinnet_result(sinnet, spec, cycles, called)
    # The plan drawn, each track a colour with a strand going round it.
    result["loop_plan"] = loop_plan_svg(
        [(f, n) for f, n in (sections if len(sections) > 1 else [(flags, cycles)])],
        ring,
        turned,
    )
    return result


def _loop_entry() -> Source:
    """What Braid Studio offers for a loop braid's track plan: the plans
    the book draws, each with its transfers, and your own."""
    entries: list[Entry] = []
    for plan in Loop.plans:
        entry: Entry = {
            "name": plan["name"],
            "title": plan["title"],
            "pattern": {"plan": plan["plan"]},
        }
        # Each with its layout, so that choosing another puts it back.
        entry["defaults"] = {"layout": plan.get("layout", "flat")}
        entries.append(entry)
    return {
        "title": "Loop braid, from its track plan",
        "defaults": defaults(*Loop.shown),
        "entries": entries + [{"name": OWN, "title": "Your own transfers…"}],
    }


SOURCES: dict[str, tuple[Callable[[], Source], Callable[[Spec], Result]]] = {
    "loop": (_loop_entry, _from_loop),
}
