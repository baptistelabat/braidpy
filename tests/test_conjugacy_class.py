# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""braidpy.conjugacy_class: a braid read from any starting point."""

import pytest

from braidpy.braid import Braid
from braidpy.conjugacy_class import ConjugacyClass


def test_a_braid_read_from_another_point_is_one_class():
    a, b = Braid([1, 2], 3), Braid([2, 1], 3)
    assert a != b
    assert a.conjugacy_class() == b.conjugacy_class()
    assert hash(a.conjugacy_class()) == hash(b.conjugacy_class())
    assert a.conjugacy_class().proven(b.conjugacy_class()) is True


def test_repeating_a_braid_is_another_class_but_the_same_pattern():
    """The difference from a pattern, which ignores repeats."""
    w = Braid([1, -2], 3)
    assert w.conjugacy_class() != (w * w).conjugacy_class()
    assert w.pattern() == (w * w).pattern()
    assert w.conjugacy_class().pattern() == w.pattern()


def test_braids_with_one_writhe_and_permutation_are_told_apart_by_conjugacy():
    """σ₁⁴ and σ₁²σ₂², both pure with four crossings, are not conjugate."""
    a, b = Braid([1, 1, 1, 1], 3), Braid([1, 1, 2, 2], 3)
    assert a.perm() == b.perm() and a.writhe() == b.writhe()
    assert a.conjugacy_class() != b.conjugacy_class()


def test_a_class_in_a_set_keeps_one_of_each():
    rng_words = [[1, 2], [2, 1], [1, -2], [-2, 1], [1, 2, 1], [2, 1, 2]]
    classes = {Braid(w, 3).conjugacy_class() for w in rng_words}
    assert len(classes) == 3


def test_what_braids_do_that_goes_through_to_classes():
    b = Braid([1, 2, -1, 2], 3)
    c = b.conjugacy_class()
    other = Braid([2, -1, 2, 1], 3).conjugacy_class()
    assert c == other
    assert c.inverse() == other.inverse()
    assert c.mirror() == other.mirror()
    assert c**3 == other**3
    assert (c**2).root(2) == c
    assert c.inverse().inverse() == c


def test_a_braid_with_no_root_has_no_root_class():
    assert Braid([1], 3).conjugacy_class().root(2) is None


def test_the_circuit_is_the_same_whatever_braid_stands_for_the_class():
    a = Braid([1, 2, -1, 2], 3).conjugacy_class()
    b = Braid([2, -1, 2, 1], 3).conjugacy_class()
    assert a.circuit() == b.circuit()
    assert all(c.conjugacy_class() == a for c in a.circuit())


def test_classes_of_other_strands_are_other_classes():
    assert Braid([1], 2).conjugacy_class() != Braid([1], 3).conjugacy_class()
    assert ConjugacyClass(Braid([1], 3)) != "σ₁"


def test_a_class_closes_into_one_link():
    a, b = Braid([1, -2], 3), Braid([-2, 1], 3)
    assert a.conjugacy_class().closed() == b.conjugacy_class().closed()


@pytest.mark.parametrize("k", [2, 3])
def test_caruso_s_class_is_told_from_its_inverse_and_mirror(k):
    from braidpy.catalogs.braids import caruso

    c = caruso(k, draw=False)[0].conjugacy_class()
    assert c.key()[3:] == (0, 4 * k - 1)
    assert c != c.inverse()


def test_the_function_that_listed_some_conjugates_keeps_its_old_name():
    """``conjugacy_class`` listed a few conjugates, not the class: it is
    ``conjugates`` now, the old name answering with a warning.  The module of
    that name has taken the name in braidpy: it answers as the function did."""
    import braidpy
    from braidpy import conjugacy_class as module
    from braidpy import properties

    assert module.ConjugacyClass is ConjugacyClass
    braid = Braid([1, 2], 3)
    with pytest.warns(DeprecationWarning, match="conjugates"):
        assert module(braid) == braidpy.conjugates(braid)
    with pytest.warns(DeprecationWarning, match="conjugates"):
        assert properties.conjugacy_class is properties.conjugates
    some = braidpy.conjugates(braid)
    assert some and all(c.conjugacy_class() == braid.conjugacy_class() for c in some)
