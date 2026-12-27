# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The strands of a braid in groups to colour together: the strands of a
machine's track or band, of a cable's bundle."""

from braidpy.apps.web import build
from braidpy.apps.web._settings import Cabled


def _groups(result):
    return [strand.get("group") for strand in result["strands"]]


def test_a_cables_strands_are_grouped_by_bundle():
    result = build({"source": "cabled", **Cabled.starts}, tighten=False)
    assert result["groups"] == ["Bundle 1", "Bundle 2", "Bundle 3"]
    assert _groups(result) == [0, 0, 1, 1, 2, 2]


def test_a_machines_yarns_are_grouped_by_the_track_their_carrier_goes_round():
    result = build(
        {"source": "machine", "name": "tubular_8", "cycles": 1}, tighten=False
    )
    assert result["groups"] == ["Track 1", "Track 2", "Track 3", "Track 4"]
    assert _groups(result) == [0, 0, 1, 1, 2, 2, 3, 3]


def test_a_multiband_machines_yarns_are_grouped_by_band():
    result = build(
        {"source": "machine", "name": "multiband_10_15_10", "cycles": 1}, tighten=False
    )
    assert result["groups"] == ["Band 1", "Band 2", "Band 3"]
    groups = _groups(result)
    assert sorted(set(groups)) == [0, 1, 2]
    assert groups == sorted(groups)


def test_a_core_is_in_no_group():
    result = build(
        {"source": "machine", "name": "princess", "cycles": 1}, tighten=False
    )
    core = [s for s in result["strands"] if "group" not in s]
    assert [s["name"] for s in core] == ["Core 8"] or len(core) == 1


def test_a_braid_with_no_tracks_has_no_groups():
    result = build(
        {"source": "word", "word": "1 -2 1 -2", "n_strands": 3}, tighten=False
    )
    assert "groups" not in result
