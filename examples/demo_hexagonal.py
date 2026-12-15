# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Hexagonal braiding machines of every size, run and their braids read.

    python examples/demo_hexagonal.py

Braid Studio's catalogue has the seven-gear machines; the same programmes
run on larger grids (:func:`~braidpy.making.horn_gear.hexagonal.hexagonal_lace`,
:func:`~braidpy.making.horn_gear.hexagonal.hexagonal_switched`).  Each is run long
enough to be sure no two bobbins meet, its braid read off it, and the largest
written to ``demo_hexagonal_machine.html``, drawn from above, rotors and all.
See *Hexagonal braiding machines* in the documentation.
"""

from braidpy import Braid
from braidpy.making.horn_gear.hexagonal import hexagonal_lace, hexagonal_switched
from braidpy.making.horn_gear.simulation import simulate
from braidpy.making.horn_gear.visualization import visualize_machine
from braidpy.making.horn_gear.word import flat_word

#: Grids run, as gears from the middle one to an edge: 7, 19 and 37 gears.
RADII = (1, 2, 3)

#: Passes of the programme each is run for, its gears back square after each.
PASSES = 20


def main() -> None:
    for make, kind in (
        (hexagonal_lace, "no switches"),
        (hexagonal_switched, "switches"),
    ):
        for radius in RADII:
            machine = make(radius)
            carriers = machine.default_carriers()
            period = machine.contact_period()
            simulate(machine, PASSES * period, carriers)
            word = flat_word(machine, carriers=carriers, n_steps=period)
            braid = Braid(word, len(carriers))
            print(
                f"{len(machine.grid_gears)} gears, {kind}: {len(machine.rotors)} "
                f"rotors, {len(carriers)} bobbins, {len(word)} crossings a pass, "
                f"no two bobbins meeting in {PASSES * period} steps; "
                f"{'pure' if braid.is_pure() else 'not pure'}"
            )
    largest = hexagonal_switched(RADII[-1])
    visualize_machine(
        largest,
        output_html="demo_hexagonal_machine.html",
        title=f"{len(largest.grid_gears)} gears and {len(largest.rotors)} rotors",
    )


if __name__ == "__main__":
    main()
