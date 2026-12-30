# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

import pytest
from sympy import Matrix, symbols

from braidpy import Braid
from braidpy.conjugacy import SuperSummitSetTooLarge
from braidpy.garside_canonical_form import permutation_word

# Run tests with: uv run pytest /tests


class TestBraid:
    def test_init(self):
        """Test braid initialization"""

        b = Braid([], 1)
        assert b.generators == []
        assert b.n_strands == 1

        b = Braid([1, 2, -1], n_strands=3)
        assert b.generators == [1, 2, -1]
        assert b.n_strands == 3

        # Test generator inference
        b2 = Braid([1, 2, -1])
        assert b2.n_strands == 3

        # Test braid with zero generator
        bz = Braid([1, 2, 0, -1])
        assert bz.generators == [1, 2, 0, -1]
        assert bz.n_strands == 3

        # Test braid with empty step
        bz = Braid([1, 2, (), -1])
        assert bz.process == [1, 2, (), -1]
        assert bz.generators == [1, 2, -1]
        assert bz.n_strands == 3

        # Test invalid generator
        with pytest.raises(ValueError):
            Braid([1, 3], n_strands=2)

    def test_repr(self):
        """Test braid representation"""
        b = Braid([1, 2, -1], n_strands=3)
        assert repr(b) == "Braid([1, 2, -1], n_strands=3)"

        # Test braid representation with zero generator
        b = Braid([1, 2, 0, -1], n_strands=3)
        assert repr(b) == "Braid([1, 2, 0, -1], n_strands=3)"

    def test_length(self):
        """Test braid length"""
        b = Braid([1, 2, -1], n_strands=3)
        assert len(b) == 3

        # Test braid length with zero generator
        b = Braid([1, 2, 0, -1], n_strands=3)
        assert len(b) == 4

    def test_hash(self):
        """Equal braids hash alike, however written: a zero generator, the
        braid relation, a crossing and its inverse."""
        b = Braid([1, 2, -1], n_strands=3)
        b2 = Braid([1, 2, -1], n_strands=3).inverse().inverse()
        bz = Braid([1, 2, 0, -1], n_strands=3)
        assert b == bz and hash(b) == hash(bz)
        assert hash(b) == hash(b2)
        assert hash(Braid([1, 2, 1], 3)) == hash(Braid([2, 1, 2], 3))
        assert hash(Braid([1, -1, 2], 3)) == hash(Braid([2], 3))

    def test_a_braid_is_one_key_however_written(self):
        """In a set or as a key, equal braids are one."""
        words = ([1, 2, 1], [2, 1, 2], [1, 2, 1, 2, -2], [1, 3, -3, 2, 1], [2, 1, 2])
        assert len({Braid(w, 4) for w in words}) == 1
        assert {Braid([1, 2, 1], 4): "a"}[Braid([2, 1, 2], 4)] == "a"
        # Different braids stay apart, even where their hashes meet.
        assert len({Braid([1, 2], 3), Braid([2, 1], 3)}) == 2

    def test_equal_random_braids_hash_alike(self):
        import random

        from braidpy.shortening import rewrites

        rng = random.Random(0)
        for _ in range(100):
            n = rng.randint(2, 6)
            word = tuple(rng.choice((-1, 1)) * rng.randint(1, n - 1) for _ in range(10))
            for other in rewrites(word):
                assert hash(Braid(other, n)) == hash(Braid(word, n))
            padded = word[:3] + (1, -1) + word[3:]
            assert hash(Braid(padded, n)) == hash(Braid(word, n))

    def test_wordeq(self):
        b = Braid([1, 2, -1], n_strands=3)
        b2 = Braid([1, 2, -1], n_strands=3).inverse().inverse()
        # Test braid length with zero generator
        bz = Braid([1, 2, 0, -1], n_strands=3)
        assert b.word_eq(b2)
        assert not bz.word_eq(b)

    def test_format(self):
        """Test braid format to any word convention"""
        b = Braid([1, 2, -1], n_strands=3)
        assert b.format() == "σ₁σ₂σ₁⁻¹"
        assert (
            b.format(
                generator_symbols="abc", inverse_generator_symbols="ABC", separator="."
            )
            == "a.b.A"
        )

        """Test when introducing neutral generator"""
        b = Braid([1, 2, 0, -1], n_strands=3)
        assert b.format() == "σ₁σ₂eσ₁⁻¹"
        assert (
            b.format(
                generator_symbols="abc",
                inverse_generator_symbols="ABC",
                separator=".",
                zero_symbol="#",
            )
            == "a.b.#.A"
        )

    def test_change_notation(self):
        b = Braid([], n_strands=3)
        assert b.format_to_notation("artin") == "e"
        assert b.format_to_notation("alpha") == "#"

        b = Braid([0], n_strands=3)
        assert b.format_to_notation("artin") == "e"
        assert b.format_to_notation("alpha") == "#"
        b = Braid([1, 2, -1, -2], n_strands=3)
        assert (
            b.format_to_notation("artin")
            == "s_{1}^{1.0} s_{2}^{1.0} s_{1}^{-1.0} s_{2}^{-1.0}"
        )
        assert b.format_to_notation("alpha") == "abAB"
        assert b.format_to_notation("default") == "<1 : 2 : -1 : -2>"

        b = Braid([1, 2, -1, 0, -2], n_strands=3)
        assert (
            b.format_to_notation("artin")
            == "s_{1}^{1.0} s_{2}^{1.0} s_{1}^{-1.0} e s_{2}^{-1.0}"
        )
        assert b.format_to_notation("alpha") == "abA#B"
        assert b.format_to_notation("default") == "<1 : 2 : -1 : 0 : -2>"
        with pytest.raises(NotImplementedError):
            assert b.format_to_notation("blabla") == "<1 : 2 : -1 : 0 : -2>"

    def test_draw(self):
        Braid([1, 2, -1, 0, -2], n_strands=3).draw()

    def test_no_zero(self):
        b = Braid([1, 2, 0, -1], n_strands=3)
        assert b.no_zero().word_eq(Braid([1, 2, -1], n_strands=3))

        b = Braid([0, 0, 0], n_strands=3)
        assert b.no_zero().word_eq(Braid([], n_strands=3))

    def test_multiplication(self, simple_braid):
        """Test braid multiplication"""
        b = simple_braid
        b_squared = b * b
        assert b_squared.generators == [1, 2, -1, 1, 2, -1]
        assert b_squared.n_strands == 3

        # Test multiplication with different number of strands
        with pytest.raises(ValueError):
            b * Braid([1, 2, -1], n_strands=4)

    def test_inverse(self, simple_braid):
        """Test braid inverse"""
        b = simple_braid
        b_inv = b.inverse()
        assert b_inv.generators == [1, -2, -1]
        assert b_inv.n_strands == 3

        # using ~ notation
        b_inv = ~b
        assert b_inv.generators == [1, -2, -1]
        assert b_inv.n_strands == 3

    def test_flip(self):
        b = Braid([1, -2], 3)
        assert b.flip().word_eq(Braid([-(3 - 1), +(3 - 2)], 3))

    def test_up_side_down(self):
        b = Braid([1, -2], 3)
        assert (-b).word_eq(Braid([-1, 2], 3))
        assert b.up_side_down().word_eq(Braid([-1, 2], 3))

    def test_pow(self):
        """Test braid power"""
        b1 = Braid([1], 3)
        assert (b1**2).word_eq(Braid([1, 1], 3))
        assert (b1**-3).word_eq(Braid([-1, -1, -1], 3))
        assert (b1**0).word_eq(Braid([], 3))

    def test_writhe(self, simple_braid):
        """Test writhe calculation"""
        b = simple_braid
        assert b.writhe() == 1  # 1 + 1 - 1 = 1

    def test_canonical_form(self):
        f = Braid([]).get_canonical_factors()
        assert f.Ai == ()
        assert f.n_half_twist == 0
        assert f.n_strands == 1

        # σ2 σ1⁻¹ = Δ⁻¹ · σ1 · σ1σ2 in Artin's left normal form.
        f = Braid([2, -1]).get_canonical_factors()
        assert f.n_half_twist == -1
        assert f.n_strands == 3
        assert [permutation_word(a) for a in f.Ai] == [[1], [1, 2]]

    def test_canonical_form_is_the_braid_and_only_it(self):
        """Δ^k · A_1 ⋯ A_r spells the braid, and equal braids spell it alike."""
        import random

        random.seed(1)
        for _ in range(100):
            n = random.choice([3, 4, 5])
            word = [
                random.choice([1, -1]) * random.randint(1, n - 1)
                for _ in range(random.randint(1, 12))
            ]
            f = Braid(word, n_strands=n).get_canonical_factors()
            delta = permutation_word(tuple(range(n - 1, -1, -1)))
            k = f.n_half_twist
            rebuilt = delta * k if k >= 0 else [-g for g in reversed(delta)] * -k
            for a in f.Ai:
                rebuilt += permutation_word(a)
            assert Braid(rebuilt or [1, -1], n_strands=n) == Braid(word, n_strands=n)
            # The same braid spelt otherwise: σ_i σ_i⁻¹ put in, and a braid
            # relation used.
            i = random.randint(1, n - 1)
            padded = Braid(word[:1] + [i, -i] + word[1:], n_strands=n)
            assert padded.get_canonical_factors() == f
            assert (
                Braid(word + [1, 2, 1], n_strands=n).get_canonical_factors()
                == Braid(word + [2, 1, 2], n_strands=n).get_canonical_factors()
            )

    def test_canonical_form_counts_half_twists(self):
        """n_half_twist is the number of half twists Δ in front, as documented.

        It used to be the exponent of math_braid's twist δ, a 1/n turn of
        the band generators' form: a full twist read as n_strands rather
        than 2, and a single half twist as 1 with factors still after it.
        """
        for n in (2, 3, 4, 5):
            half = Braid([1, -1], n_strands=n).half_twist()
            f = half.get_canonical_factors()
            assert (n, f.n_half_twist, len(f.Ai)) == (n, 1, 0)
            f = half.half_twist().get_canonical_factors()
            assert (n, f.n_half_twist, len(f.Ai)) == (n, 2, 0)

    def test_main_generator(self):
        b = Braid([])
        assert b.main_generator is None

        b = Braid([0])
        assert b.main_generator is None

        b = Braid([1, -2])
        assert b.main_generator == 1

        b = Braid([2, -2])
        assert b.main_generator == 2

        b = Braid([2, 0, -2])
        assert b.main_generator == 2

    def test_permutations(self):
        """Test permutation calculation"""
        permutations = [
            [1, 2, 3, 4],
            [2, 1, 3, 4],
            [2, 3, 1, 4],
            [2, 3, 4, 1],
            [2, 3, 4, 1],
        ]
        assert Braid([1, 2, -3, 0]).permutations(plot=True) == permutations

        assert (Braid([1, -2]) ** 3).permutations(plot=True)[-1] == [1, 2, 3]

    def test_permutation(self):
        """Test permutation calculation"""
        assert Braid([1, 2, -3]).perm() == [2, 3, 4, 1]

    def test_trivial_braid(self, trivial_braid):
        """Test trivial braid properties"""
        assert trivial_braid.is_trivial()
        assert trivial_braid.perm() == [1, 2, 3]

    def test_a_braid_is_trivial_however_written(self):
        """A word whose crossings undo each other is the trivial braid; one
        that leaves the strands crossed is not, even if they come home."""
        assert Braid([1, -1], n_strands=3).is_trivial()
        assert Braid([1, 2, -1, -2, 1, -1, 2, 1, -2, -1], n_strands=3).is_trivial()
        assert not Braid([1, 1], n_strands=3).is_trivial()
        # Long words too, as math_braid's normal form says.
        import random

        import math_braid

        random.seed(1)
        word = [random.choice([1, -1]) * random.randint(1, 7) for _ in range(60)]
        b = Braid(word, n_strands=8)
        assert ((b * b.inverse()) ** 5).is_trivial()
        assert b.is_trivial() == (not math_braid.Braid(word, 8))

    def test_braids_compare_as_math_braid_compares_them(self):
        """Equal braids, written differently, and braids that differ only a
        little: each pair compared by handle reduction as math_braid's
        normal forms compare it."""
        import random

        import math_braid

        random.seed(2)
        for n in (3, 5, 8):
            for _ in range(20):
                word = [
                    random.choice([1, -1]) * random.randint(1, n - 1) for _ in range(30)
                ]
                b = Braid(word, n)
                # The same braid with σᵢσᵢ⁻¹ inserted; another with its last
                # crossing turned the other way.
                g = random.randint(1, n - 1)
                same = Braid(word[:10] + [g, -g] + word[10:], n)
                changed = Braid(word[:-1] + [-word[-1]], n)
                for other in (same, changed):
                    expected = math_braid.Braid(word, n) == math_braid.Braid(
                        other.generators, n
                    )
                    assert (b == other) == expected

    def test_the_normal_form_decides_when_handle_reduction_takes_too_long(
        self, monkeypatch
    ):
        """Given no time at all, handle reduction gives up on a long word:
        the braid's own left normal form then says whether it is trivial,
        as math_braid's does, without math_braid."""
        import random

        import math_braid

        import braidpy.braid

        monkeypatch.setattr(braidpy.braid, "HANDLE_REDUCTION_S", 0.0)
        b = Braid([1, 2, -1, 3, -2, 1, 2, 3, -1, 2] * 3, n_strands=4)
        assert (b * b.inverse()).is_trivial()
        assert not b.is_trivial()
        rng = random.Random(3)
        for n in (3, 5, 8):
            for _ in range(10):
                word = [rng.choice((1, -1)) * rng.randint(1, n - 1) for _ in range(20)]
                again = word[:7] + [1, -1] + word[7:]
                other = Braid(word, n) * Braid(again, n).inverse()
                assert other.is_trivial()
                changed = Braid(word, n) * Braid(word[:-1] + [-word[-1]], n).inverse()
                assert changed.is_trivial() == (
                    not math_braid.Braid(list(changed.generators), n)
                )

    @pytest.mark.slow
    def test_a_long_braid_of_many_strands_is_decided_by_its_normal_form(self):
        """ABOK #3082, 61 strands, against itself rewritten: handle
        reduction takes minutes, its normal form seconds."""
        import random
        import time

        from braidpy.annulus_braid import solid_word
        from braidpy.catalogs.solid_sinnets import abok_3082
        from braidpy.garside_canonical_form import artin_left_normal_form

        n = abok_3082.n_strands
        word = solid_word(abok_3082.annular_word(1), n)
        rewritten = list(word)
        rng = random.Random(0)
        for _ in range(3000):
            k = rng.randrange(len(rewritten) - 1)
            if abs(abs(rewritten[k]) - abs(rewritten[k + 1])) >= 2:
                rewritten[k], rewritten[k + 1] = rewritten[k + 1], rewritten[k]
        start = time.perf_counter()
        both = word + [-g for g in reversed(rewritten)]
        assert artin_left_normal_form(both, n) == (0, ())
        assert time.perf_counter() - start < 60

    def test_a_braid_compares_with_the_trivial_braid(self):
        """Compared with a braid of no crossings, either way round, a braid
        is equal to it exactly when it is trivial."""
        b = Braid([1, -2], n_strands=3)
        trivial = Braid([], n_strands=3)
        assert b * b.inverse() == trivial
        assert trivial == b * b.inverse()
        assert b != trivial and trivial != b
        assert Braid([0], n_strands=3) == trivial

    def test_to_matrix(self, simple_braid):
        """Test unreduced Burau matrix representation"""
        t = symbols("t")
        M = Matrix([[1 - t, t], [1, 0]])
        assert Braid([1]).to_matrix() == M
        M = Matrix([[1 - t, t, 0], [1, 0, 0], [0, 0, 1]])
        assert Braid([1], 3).to_matrix() == M

        M = Matrix([[0, 1, 0], [1 / t, 1 - 1 / t, 0], [0, 0, 1]])
        assert Braid([-1], 3).to_matrix() == M

        M = Matrix([[1, 0, 0], [0, 1 - t, t], [0, 1, 0]])
        assert Braid([2], 3).to_matrix() == M

        M = Matrix([[1, 0, 0], [0, 0, 1], [0, 1 / t, 1 - 1 / t]])
        assert Braid([-2], 3).to_matrix() == M

        # Unsure about this one
        M = Matrix([[1 - t, 0, t], [1, 0, 0], [0, 1 / t, 1 - 1 / t]])
        assert Braid([1, -2]).to_matrix() == M

    def test_basic_to_reduced_matrix(self, simple_braid):
        """Test reduced Burau matrix representation"""
        t = symbols("t")
        assert Braid([1], n_strands=2).to_reduced_matrix() == Matrix([-t])
        M = Matrix([[-t, 1], [0, 1]])
        assert Braid([1], n_strands=3).to_reduced_matrix() == M
        M = Matrix([[-1 / t, 1 / t], [0, 1]])
        assert Braid([-1], n_strands=3).to_reduced_matrix() == M
        M = Matrix([[1, 0], [t, -t]])
        assert Braid([2], n_strands=3).to_reduced_matrix() == M
        M = Matrix([[1, 0], [1, -1 / t]])
        assert Braid([-2], n_strands=3).to_reduced_matrix() == M

        M = Matrix([[-t, 1, 0], [0, 1, 0], [0, 0, 1]])
        assert Braid([1], n_strands=4).to_reduced_matrix() == M
        M = Matrix([[1, 0, 0], [t, -t, 1], [0, 0, 1]])
        assert Braid([2], n_strands=4).to_reduced_matrix() == M
        M = Matrix([[1, 0, 0], [0, 1, 0], [0, t, -t]])
        assert Braid([3], n_strands=4).to_reduced_matrix() == M

    @pytest.mark.skip(
        "reduced Burau matrix definition is ambiguous, skipping for now https://github.com/sagemath/sagetrac-mirror/commit/cf4f6407517615ad3bb95bf8bf752e01949b783a"
    )
    def test_to_reduced_matrix(self, simple_braid):
        """Test reduced Burau matrix representation
        According to https://arxiv.org/pdf/1410.0849
        """
        t = symbols("t")
        M = Matrix([[-t, t], [-1, 1 - 1 / t]])
        assert Braid([1, -2], n_strands=3).to_reduced_matrix() == M

    def test_conjugate(self):
        """A braid conjugated by another, c b c⁻¹, is their product."""
        b1 = Braid([1], 3)
        b2 = Braid([2], 3)
        assert (b2 * b1 * b2.inverse()).word_eq(Braid([2, 1, -2], 3))

    def test_is_reduced(self):
        assert not Braid([1, -1], 3).is_reduced()
        assert (Braid([1, -2], 3) ** 3).is_reduced()
        assert (Braid([], 3) ** 3).is_reduced()

    def test_is_pure(self, pure_braid, non_pure_braid):
        """Test pure braid detection"""
        assert pure_braid.is_pure()
        assert not non_pure_braid.is_pure()

    def test_is_periodic(self):
        """A braid that turns the strands round together is periodic; a
        twist of two strands among three keeps every strand's place, and
        is not."""
        assert Braid([1, 2], 3).is_periodic()
        assert Braid([-1, -2], 3).is_periodic()
        assert Braid([1, 2, 1], 3).is_periodic()
        assert Braid([1, 2, 1, 1, 2, 1], 3).is_periodic()
        assert Braid([1], 2).is_periodic()
        assert not Braid([1, 1], 3).is_periodic()
        assert not Braid([1, 2, -3], 4).is_periodic()

    def test_is_reducible(self):
        """Strands crossed among themselves and left alone otherwise run in
        a tube, and still do once the braid is conjugated: reducibility goes
        with a braid's conjugates, into its super summit set.  A rotation of
        the strands keeps no curve, and neither does the figure-of-eight
        braid, which makes none."""
        assert Braid([1], 3).is_reducible()
        assert Braid([1, 1], 3).is_reducible()
        assert Braid([], 4).is_reducible()
        assert Braid([2], 4).is_reducible()
        assert Braid([1, 3], 4).is_reducible()
        slid = Braid([1, 2], 4).inverse() * Braid([1, 3], 4) * Braid([1, 2], 4)
        assert slid.is_reducible()
        assert Braid([1, 2, 1, 1, 2, 1], 3).is_reducible()
        assert not Braid([1, 2], 3).is_reducible()
        assert not Braid([1, -2, 1, -2], 3).is_reducible()
        assert not Braid([1, 2, -3], 4).is_reducible()
        # Where there is a curve to find in the braid as written, no search
        # is needed; where it must be looked for, too many braids stop it.
        assert Braid([1], 3).is_reducible(limit=1)
        with pytest.raises(SuperSummitSetTooLarge):
            Braid([1, 2, -3], 4).is_reducible(limit=1)

    def test_is_palindromic(self):
        assert Braid([1, 2, 1]).is_palindromic()
        assert not Braid([1, 2, 2]).is_palindromic()

    def test_is_involutive(self):
        assert Braid([1, -1]).is_involutive()

    def draw(self):
        assert Braid([1, 2, 1]).draw() == Braid([1, 2, 1])

    def test_eq(self):
        # assert math_braid.braid.Braid([])==math_braid.braid.Braid([])
        assert Braid([]) == Braid([])
        assert Braid([0]) == Braid([0])
        assert Braid([1]) == Braid([1])
        assert Braid([10]) == Braid([10])

        # Check not equal with different number of strands
        assert Braid([1], 2) != Braid([1], 3)

        # Check with zero
        assert Braid([1, 0, 3], 4) == Braid([1, 3], 4)

        # Test the Artin relations
        # relations I:
        assert Braid([1, 3], 4) == Braid([3, 1], 4)

        # relations II (Yang-Baxter equation)
        assert Braid([1, 2, 1], 3) == Braid([2, 1, 2], 3)

        # More test taken from math-braid
        assert Braid([1, 4, 4, 1], 7) == Braid([4, -5, 1, 1, 5, 4], 7)
        assert Braid([1, 4, 4, 1], 7) != Braid([4, -5, 1, 1, 6, 4], 7)

    def test_a_strand_taken_out_takes_its_crossings_with_it(self):
        """The others keep theirs, each between the same two strands and the
        same way over, renumbered for the slot no longer taken."""
        braid = Braid([1, -2, 3, 2], 4)
        assert braid.without_strand(2) == Braid([-1, 2, 1], 3)
        assert braid.without_strand(4).generators == [1, -2]
        assert braid.without_strand(1).n_strands == 3
        with pytest.raises(ValueError):
            braid.without_strand(5)
        with pytest.raises(ValueError):
            Braid([], 1).without_strand(1)

    def test_brunnian_braids_come_apart_with_any_one_strand_out(self):
        """The Borromean rings' braid, and a commutator of two pure
        crossings: trivial with any strand out, though not before."""
        borromean = Braid([1, -2] * 3, 3)
        commutator = Braid([1, 1, 2, 2, -1, -1, -2, -2], 3)
        for braid in (borromean, commutator, Braid([], 3), Braid([1, 1], 2)):
            assert braid.is_brunnian()
        assert not borromean.is_trivial()
        # Pure, but a strand out leaves the other two still crossed.
        assert not Braid([1, 1], 3).is_brunnian()
        assert not Braid([1, 2] * 3, 3).is_brunnian()
        # Not pure.
        assert not Braid([1], 2).is_brunnian()
        assert not Braid([1, -2], 3).is_brunnian()


def test_full_twists_are_counted_and_taken_out():
    """Whole turns of every strand together, as a hanging braid sheds them."""
    b = Braid((1, -2, 3), n_strands=4)
    assert b.full_twists() == 0
    for turns in (1, 2):
        twisted = b
        for _ in range(turns):
            twisted = twisted.full_twist()
        assert twisted.full_twists() == turns
        assert twisted.without_full_twists() == b
    untwisted = b.full_twist(sign=-1)
    assert untwisted.full_twists() == -1
    assert untwisted.without_full_twists() == b
    assert Braid((), n_strands=3).full_twists() == 0
    assert Braid((1,), n_strands=3).without_full_twists() == Braid((1,), n_strands=3)


def test_turning_a_kumihimo_disk_round_is_a_full_twist():
    """Four quarter turns of the disk: the cord turns once, nothing crosses."""
    import matplotlib

    from braidpy.making.kumihimo import Kumihimo

    matplotlib.use("Agg")
    turned = Braid(tuple(Kumihimo(8).move("RRRR").braid_word), n_strands=8)
    assert turned.full_twists() == 1
    assert turned.without_full_twists() == Braid((1, -1), n_strands=8)


@pytest.mark.parametrize("n", [3, 5, 8])
def test_layers_are_the_cartier_foata_form(n):
    """Each layer's crossings touch no strand in common, each crossing is
    as early as it can be (one in the layer before touches it), the layers
    make the same braid, and swapping crossings far apart leaves them."""
    import random
    from itertools import pairwise

    rng = random.Random(n)
    for _ in range(30):
        word = [
            rng.choice([1, -1]) * rng.randrange(1, n)
            for _ in range(rng.randrange(0, 40))
        ]
        braid = Braid(word, n)
        layers = braid.layers()
        for k, layer in enumerate(layers):
            slots = sorted(abs(g) for g in layer)
            assert all(b - a >= 2 for a, b in pairwise(slots))
            if k:
                before = {abs(g) for g in layers[k - 1]}
                assert all(before & {s - 1, s, s + 1} for s in slots)
        assert sorted(word) == sorted(g for layer in layers for g in layer)
        assert braid.layered() == braid and braid.depth() == len(layers)
        swapped = list(word)
        for _ in range(len(word)):
            a = rng.randrange(max(len(word) - 1, 1))
            if a + 1 < len(word) and abs(abs(swapped[a]) - abs(swapped[a + 1])) >= 2:
                swapped[a], swapped[a + 1] = swapped[a + 1], swapped[a]
        assert Braid(swapped, n).layers() == layers


def test_a_layered_word_is_written_and_read_back():
    from braidpy.braidword import parse_process, parse_word

    braid = Braid([1, 3, 2, 3, 1, -2, 0, 4], 5)
    assert braid.layers() == [(1, 3), (2,), (1, 3), (-2, 4)]
    assert braid.depth() == 4
    written = braid.format(layered=True)
    assert written == "(σ₁σ₃)σ₂(σ₁σ₃)(σ₂⁻¹σ₄)"
    assert parse_process(written) == [(1, 3), 2, (1, 3), (-2, 4)]
    assert Braid(parse_process(written), 5) == braid
    assert parse_word(braid.no_zero().format()) == braid.no_zero().generators
    assert parse_word("(1 3) 2") == [1, 3, 2]
    with pytest.raises(ValueError):
        parse_process("((1 3) 2)")
    with pytest.raises(ValueError):
        parse_process("(1 3")


@pytest.mark.parametrize("n", [3, 5, 7])
def test_a_layered_diagram_is_the_same_braid_in_fewer_heights(n):
    """Drawn in layers, the strands make the braid they were drawn from, as
    many heights as its depth: read back off the curves."""
    import random

    from braidpy.geometry.parametric_strand import strand_paths
    from braidpy.geometry.symmetric_braid import braid_word

    rng = random.Random(n)
    for _ in range(10):
        word = [
            rng.choice([1, -1]) * rng.randrange(1, n)
            for _ in range(rng.randrange(1, 25))
        ]
        braid = Braid(word, n)
        paths = strand_paths(braid, layered=True)
        assert paths[0].length == braid.depth()
        # Read short of the very end: a path is periodic, its end its start.
        ending = [_ShortOfTheEnd(path) for path in paths]
        assert Braid(braid_word(ending, 4000 * braid.depth()), n) == braid


class _ShortOfTheEnd:
    """A strand's path, its last point taken just before the end, where a
    closed path would be back at its start."""

    def __init__(self, path) -> None:
        self.path = path

    @property
    def length(self) -> float:
        return self.path.length

    def position(self, z: float):
        return self.path.position(min(z, self.path.length * (1 - 1e-9)))


@pytest.mark.parametrize("n", [3, 5, 8])
def test_is_trivial_agrees_with_the_normal_form(n):
    """Trivial or not, as the Garside normal form decides, whichever way
    is_trivial gets there: words and their rewrites, and the same with a
    pure braid slipped in."""
    import random

    from braidpy.garside_canonical_form import artin_left_normal_form

    rng = random.Random(n)
    for _ in range(20):
        word = [
            rng.choice([1, -1]) * rng.randrange(1, n)
            for _ in range(rng.randrange(1, 60))
        ]
        other = list(word)
        for _ in range(10):
            g = rng.choice([1, -1]) * rng.randrange(1, n)
            at = rng.randrange(len(other) + 1)
            other[at:at] = [g, -g]
        if rng.random() < 0.5:
            k = rng.randrange(1, n - 1)
            at = rng.randrange(len(other) + 1)
            other[at:at] = [k, k, -(k + 1), -(k + 1)]
        both = word + [-g for g in reversed(other)]
        expected = artin_left_normal_form(both, n) == (0, ())
        # A 0 is no crossing, wherever it is kept.
        for _ in range(3):
            both.insert(rng.randrange(len(both) + 1), 0)
        assert Braid(both, n).is_trivial() == expected


@pytest.mark.parametrize(
    "word, n_strands, groups",
    [
        ((1, 3), 4, [[0, 1], [2, 3]]),  # two twists side by side
        ((1,), 3, [[0, 1], [2]]),  # a strand crossing none
        ((1, 2, 3), 4, [[0, 1, 2, 3]]),  # one braid
        ((1, -1, 3), 4, [[0], [1], [2, 3]]),  # σ₁σ₁⁻¹ taken out
        ((2, 1, 2), 3, [[0, 1, 2]]),
        ((1, 1, 3, 3), 4, [[0, 1], [2, 3]]),  # each pair linked, apart
    ],
)
def test_strand_groups_never_cross_each_other(word, n_strands, groups):
    braid = Braid(word, n_strands)
    assert braid.strand_groups() == groups
    assert braid.is_split() == (len(groups) > 1)


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_the_dehornoy_floor_of_powers_of_the_full_twist(n):
    """``Δ^{2m}`` has floor ``m``, by both forms' bounds and exactly."""
    for m in (-2, -1, 0, 1, 2):
        twist = Braid(0, n)
        for _ in range(abs(m)):
            twist = twist.full_twist(+1 if m > 0 else -1)
        assert twist.dehornoy_floor() == m
        assert twist.get_canonical_factors().dehornoy_floor_lower_bound == m
        assert twist.get_band_canonical_factors().dehornoy_floor_lower_bound == m


@pytest.mark.parametrize(
    "word, n",
    [([1], 3), ([1, 2, 1], 3), ([1, -2, 3, 1], 4), ([2, 2, -1, 3, 3], 4)],
)
def test_the_dehornoy_floor_moves_by_one_with_a_full_twist(word, n):
    """Δ² is central and the order is invariant on the left, so a full twist
    more is a floor more; and the inverse, reflecting the order, has the
    floor below the opposite; never under the bound of either form."""
    braid = Braid(word, n)
    floor = braid.dehornoy_floor()
    assert braid.full_twist(+1).dehornoy_floor() == floor + 1
    assert braid.full_twist(-1).dehornoy_floor() == floor - 1
    assert braid.inverse().dehornoy_floor() == -floor - 1
    assert braid.get_canonical_factors().dehornoy_floor_lower_bound <= floor
    assert braid.get_band_canonical_factors().dehornoy_floor_lower_bound <= floor
