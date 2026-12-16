# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Every catalog lists its braids the same way."""

import importlib

import pytest

from braidpy.catalogs.entry import Entry

CATALOGS = {
    "braidpy.catalogs.braids": "braidpy.braid.Braid",
    "braidpy.catalogs.mobidai": "braidpy.catalogs.mobidai.CatalogedMobidai",
    "braidpy.catalogs.solid_sinnets": "braidpy.making.ashley_solid_sinnet.AshleySolidSinnet",
    "braidpy.catalogs.machines": "braidpy.making.horn_gear.model.BraidingMachine",
}


def _class(path):
    module, name = path.rsplit(".", 1)
    return getattr(importlib.import_module(module), name)


@pytest.mark.parametrize("module, kind", sorted(CATALOGS.items()))
def test_a_catalog_names_titles_and_makes_each_braid(module, kind, monkeypatch):
    from braidpy.braid import Braid

    def no_drawing(*args, **kwargs):
        raise AssertionError("drawn")

    monkeypatch.setattr(Braid, "draw", no_drawing)
    catalog = importlib.import_module(module).CATALOG
    assert catalog
    titles = [entry.title for entry in catalog.values()]
    assert len(set(titles)) == len(titles)
    for name, entry in catalog.items():
        assert isinstance(entry, Entry), name
        assert name.isidentifier() and entry.title, name
        assert isinstance(entry.make(), _class(kind)), name


def test_the_mobidai_braid_keeps_its_old_name():
    from braidpy.catalogs.mobidai import CataloguedBraid, CataloguedMobidai

    assert CataloguedBraid is CataloguedMobidai


def test_a_package_under_the_group_s_old_name_is_read_and_warned_of(monkeypatch):
    """A package adding to a catalogue under braidpy.catalogues, the
    group's name before American spelling: its braids are added all the
    same, with a warning to use braidpy.catalogs."""
    import importlib.metadata

    from braidpy.catalogs.entry import GROUP, OLD_GROUP, Entry, extended

    added = {"theirs": Entry("Their braid", lambda: None)}

    class Point:
        value = "their_package:MACHINES"

        @staticmethod
        def load():
            return added

    def entry_points(group, name):
        return [Point()] if group == OLD_GROUP else []

    monkeypatch.setattr(importlib.metadata, "entry_points", entry_points)
    with pytest.warns(DeprecationWarning, match=GROUP):
        merged = extended("machines", {"ours": Entry("Our braid", lambda: None)})
    assert list(merged) == ["ours", "theirs"]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("braidpy.catalog", "braidpy.catalogs.entry"),
        ("braidpy.braid_catalog", "braidpy.catalogs.braids"),
        ("braidpy.machine_catalog", "braidpy.catalogs.machines"),
        ("braidpy.mobidai_catalog", "braidpy.catalogs.mobidai"),
        ("braidpy.solid_sinnets_catalog", "braidpy.catalogs.solid_sinnets"),
    ],
)
def test_a_catalog_s_old_path_still_answers_with_a_warning(old, new):
    old_module = importlib.import_module(old)
    name = "Entry" if new.endswith("entry") else "CATALOG"
    with pytest.warns(DeprecationWarning, match=new):
        moved = getattr(old_module, name)
    assert moved is getattr(importlib.import_module(new), name)


@pytest.mark.parametrize("group", ["braidpy.catalogs", "braidpy.catalogues"])
def test_a_package_under_a_catalog_s_old_name_is_read_and_warned_of(monkeypatch, group):
    """A package adding to the machines as machine_catalog, the module's
    name before braidpy.catalogs: its machines are added all the same, with
    a warning to name them machines."""
    import importlib.metadata

    from braidpy.catalogs.entry import Entry, extended

    added = {"theirs": Entry("Their machine", lambda: None)}

    class Point:
        value = "their_package:MACHINES"

        @staticmethod
        def load():
            return added

    def entry_points(group: str, name: str, theirs: str = group):
        return [Point()] if (group, name) == (theirs, "machine_catalog") else []

    monkeypatch.setattr(importlib.metadata, "entry_points", entry_points)
    with pytest.warns(DeprecationWarning, match="braidpy.catalogs machines"):
        merged = extended("machines", {"ours": Entry("Our machine", lambda: None)})
    assert list(merged) == ["ours", "theirs"]


def test_a_cataloged_mobidai_braid_read_on_another_disk():
    """The same braid on a disk of other slots: each slot keeps the mark it
    starts from — the 1 of 32 stays the 1 of 64, the 17 of 32 the 33 of 64,
    the 32 of 32 the 63 of 64, and the top still lies between the 32's and
    the 1's."""
    from braidpy.catalogs.mobidai import KONGO_8

    wide = KONGO_8.rescaled(64)
    assert [slot for slot, _ in wide.initial_slots] == [63, 1, 33, 31, 49, 47, 15, 17]
    assert wide.moves == ((1, 29), (33, 61), (49, 13), (17, 45))
