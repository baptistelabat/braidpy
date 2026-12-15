# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

from sympy import symbols

t = symbols("t")
# Run tests with: uv run pytest /tests


# class TestProperties:
#     def test_alexander_polynomial(self, simple_braid):
#         """Test Alexander polynomial calculation"""
#         t = symbols("t")
#         poly = alexander_polynomial(Braid([1, 1, 1]))
#         assert simplify(poly - (t**2 - t + 1)) == 0
#
#     def test_conjugacy_class(self, conjugate_braids):
#         """Test conjugacy class generation"""
#         b1, b2 = conjugate_braids
#         class_b1 = conjugacy_class(b1)
#
#         # Both braids should be in each other's conjugacy class
#         assert b2 in class_b1
#
#     def test_garside_normal_form(self, simple_braid):
#         """Test Garside normal form calculation"""
#         pos, neg = garside_normal_form(simple_braid)
#         assert pos == [1, 2]
#         assert neg == [-1]


import pytest

from braidpy import Braid, alexander_polynomial


@pytest.mark.parametrize(
    "word, n_strands, expected",
    [
        # Rolfsen's table: trefoil, figure eight, 5₁.
        ([1, 1, 1], 2, t**2 - t + 1),
        ([1, -2, 1, -2], 3, t**2 - 3 * t + 1),
        ([1] * 5, 2, t**4 - t**3 + t**2 - t + 1),
        # Hopf link: Δ = t − 1, up to sign.
        ([1, 1], 2, t - 1),
        # Borromean rings: Conway polynomial z⁴, z = t^½ − t^-½.
        ([1, -2] * 3, 3, (t - 1) ** 4),
        # Unknots, on any number of strands (Markov's theorem).
        ([], 1, 1),
        ([1], 2, 1),
        ([1, 2], 3, 1),
        # Loops that pull apart: a split link, Δ = 0.
        ([], 2, 0),
        ([], 3, 0),
    ],
)
def test_alexander_polynomial_of_known_closures(word, n_strands, expected):
    poly = alexander_polynomial(Braid(word, n_strands))
    assert (poly.as_expr() - expected).expand() == 0


def test_alexander_polynomial_does_not_see_the_starting_point_nor_the_mirror():
    """Conjugate braids close up alike; a mirror image has the same Δ."""
    word = [1, -2, 1, 1, -2, 2]
    rotated = word[2:] + word[:2]
    mirrored = [-g for g in word]
    expected = alexander_polynomial(Braid(word, 3))
    assert alexander_polynomial(Braid(rotated, 3)) == expected
    assert alexander_polynomial(Braid(mirrored, 3)) == expected


def test_a_negative_crossing_on_two_strands_is_the_inverse():
    """σ₁⁻¹ on two strands: the reduced Burau matrix is −1/t, not −t."""
    assert (Braid([1, -1], 2).to_reduced_matrix()[0, 0] - 1) == 0


@pytest.mark.parametrize(
    "word, n_strands, repeats",
    [([1, -2, 3, 1, -3, 2, 2], 4, 3), ([1, 2, 3, 4, -1, -2], 5, 1), ([1], 2, 7)],
)
def test_burau_polynomial_mod_is_the_exact_one_reduced(word, n_strands, repeats):
    """The characteristic polynomial of Bᵏ over the rationals, at t = 3, by
    sympy, B the product of the generators' whole matrices, its
    coefficients then taken modulo the prime."""
    from sympy import QQ
    from sympy.polys.matrices import DomainMatrix

    from braidpy.braid import reduced_burau_generator
    from braidpy.properties import PRIME, burau_polynomial_mod

    braid = Braid(word, n_strands)
    m = n_strands - 1
    burau = DomainMatrix.eye(m, QQ)
    for g in word:
        rows = reduced_burau_generator(g, n_strands, QQ(3), QQ.one, QQ.zero)
        burau = burau * DomainMatrix(rows, (m, m), QQ)
    exact = [
        c.numerator * pow(c.denominator, -1, PRIME) % PRIME
        for c in (burau**repeats).charpoly()
    ]
    assert burau_polynomial_mod(braid, 3, repeats) == tuple(exact)


def test_a_long_word_overflows_nothing():
    """A unit whose Burau matrix grows, written out two thousand times: its
    entries went past a float's range, its eigenvalues came out as NaN and
    the fingerprint failed.  Scaled down as it is made, it overflows
    nothing.  (Its samples are rounding all the same, so long a product:
    :func:`~braidpy.properties.burau_polynomial_mod` is what is exact.)"""
    import math

    from braidpy.properties import alexander_on_circle, burau_polynomial_on_circle

    written = Braid([1, -2, 3, -4, 5, -6, 7] * 2000, 8)
    angles = (1.0, 2.0)
    assert all(math.isfinite(v) for v in burau_polynomial_on_circle(written, angles))
    alexander = alexander_on_circle(written, angles)
    assert all(v is None or math.isfinite(v) for v in alexander)


def test_a_braid_that_stays_small_is_never_scaled():
    """Scaling starts only past ``_LARGEST``: below it the matrix is made
    exactly as it was."""
    import numpy as np

    from braidpy.properties import _LARGEST, _burau_product, _scaled_burau_product

    braid = Braid([1, -2, 3, -4, 5, -6, 7] * 20, 8)
    t = complex(np.exp(1j))
    scaled, log_scale = _scaled_burau_product(braid, t, 1 + 0j, 0j, largest=_LARGEST)
    assert log_scale == 0.0
    assert np.array_equal(scaled, _burau_product(braid, t, 1 + 0j, 0j))


# The Lawrence–Krammer–Bigelow representation.

LKB_AT = [(7919, 104729), (12345, 678), (2, 3)]


def _lkb(word, n, q, t):
    from braidpy.properties import lkb_matrix_mod

    return lkb_matrix_mod(Braid(word, n), q, t)


@pytest.mark.parametrize("q, t", LKB_AT)
@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_lkb_keeps_artins_relations(n, q, t):
    """σ_k σ_{k+1} σ_k = σ_{k+1} σ_k σ_{k+1}, far crossings commute, and a
    crossing undone is none: the matrices make a representation."""
    import numpy as np

    one = np.eye(n * (n - 1) // 2, dtype=np.int64)
    for k in range(1, n - 1):
        assert np.array_equal(
            _lkb([k, k + 1, k], n, q, t), _lkb([k + 1, k, k + 1], n, q, t)
        )
    for a in range(1, n):
        assert np.array_equal(_lkb([a, -a], n, q, t), one)
        assert np.array_equal(_lkb([-a, a], n, q, t), one)
        for b in range(a + 2, n):
            assert np.array_equal(_lkb([a, b], n, q, t), _lkb([b, a], n, q, t))


def test_lkb_is_krammers():
    """σ_k's images of the basis, as Krammer gives them, read off its
    columns: one of each of his cases, on six strands, σ_3."""
    from braidpy.properties import PRIME, _lkb_index

    n, k, q, t = 6, 3, 12345, 678
    at = _lkb_index(n)
    m = _lkb([k], n, q, t)

    def image(i, j):
        column = m[:, at[(i, j)]]
        return {pair: int(column[a]) for pair, a in at.items() if column[a]}

    p = PRIME
    assert image(3, 4) == {(3, 4): t * q * q % p}
    assert image(1, 3) == {(1, 3): (1 - q) % p, (1, 4): q}
    assert image(1, 4) == {(1, 3): 1, (3, 4): t * pow(q, 3, p) * (q - 1) % p}
    assert image(3, 6) == {(3, 4): t * q * (q - 1) % p, (4, 6): q}
    assert image(4, 6) == {(3, 6): 1, (4, 6): (1 - q) % p}
    assert image(1, 2) == {(1, 2): 1}
    assert image(5, 6) == {(5, 6): 1}
    assert image(2, 5) == {(2, 5): 1, (3, 4): t * q * (q - 1) ** 2 % p}


def test_lkb_image_of_a_vector_is_the_matrix_times_it():
    import numpy as np

    from braidpy.properties import PRIME, lkb_image_mod, lkb_matrix_mod

    braid = Braid([1, -3, 2, 2, -1, 4, -2, 3], 5)
    vector = np.random.default_rng(0).integers(0, PRIME, 10)
    expected = [
        sum(int(a) * int(b) for a, b in zip(row, vector)) % PRIME
        for row in lkb_matrix_mod(braid)
    ]
    assert list(lkb_image_mod(braid, vector)) == expected


def test_lkb_tells_apart_braids_burau_alone_does_not():
    """Pure braids whose crossings add up to none, and yet not trivial: the
    Lawrence–Krammer–Bigelow matrix moves a vector for each."""
    import numpy as np

    from braidpy.properties import PRIME, lkb_image_mod

    for word, n in [([1, 1, -2, -2], 3), ([1, 2, 2, 1, -3, -3, -1, -1], 4)]:
        vector = np.random.default_rng(1).integers(0, PRIME, n * (n - 1) // 2)
        assert not np.array_equal(lkb_image_mod(Braid(word, n), vector), vector)


def test_a_place_kept_in_a_word_is_no_crossing_for_burau():
    """A 0 in a word is no crossing: the Burau matrix modulo a prime, and
    the polynomial from it, are those of the word without it."""
    import numpy as np

    from braidpy.properties import burau_matrix_mod, burau_polynomial_mod

    kept, plain = Braid([1, 0, -2, 0, 1], 3), Braid([1, -2, 1], 3)
    assert np.array_equal(burau_matrix_mod(kept, 3), burau_matrix_mod(plain, 3))
    assert burau_polynomial_mod(kept, 3) == burau_polynomial_mod(plain, 3)
