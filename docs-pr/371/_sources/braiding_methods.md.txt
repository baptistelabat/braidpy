# Which braids a braiding method can make

Every braiding method ({doc}`conversions` lists them and what braidpy converts
between them) gives a braid, by reading it off as a word. The other way is not
the same: a method can make **any braid**, **only some**, or **some by a
search that may find nothing**. This page keeps the general considerations;
the table of what braidpy does today is in {doc}`conversions`.

## Any braid

- **A word, and strands in space**: a braid is its words, and any word lays
  strands ({doc}`geometric_braids`).
- **The stand**: without the sinnet's own rule (every space giving one strand
  and taking one in a cycle), any braid can be made on Ashley's stand, one
  strand per space with an empty space after each and each crossing made in
  three or four moves through the empty spaces
  ({func}`~braidpy.making.ashley.ashley_moves`). It is the braid itself,
  exactly, though not a sinnet of the book's kind.
- **A hexagonal machine with a gear for each strand**: a crossing is two gears
  turned until their bobbins face each other, then the rotor between them
  turned; so any braid is made, its strands in another row
  ({func}`~braidpy.making.hexagonal.routed_program`).

## Only some

- **A horn gear machine's carriers on one track** make the braids whose
  strands follow one track: evenly spaced they make the uniform ones, unevenly
  the others ({doc}`one_track_braids`). So not every word can be converted to
  such a machine, and braidpy finds the track, not yet the machine, for them.
- **A sinnet of the book's kind**: some braids, among them the four-strand
  flat, are not one; every sinnet of up to as many spaces as strands was
  tried, and the nearest is given, with how far it is ({doc}`making`).

## By a search

A sinnet and a cabling are looked for, and may not exist: a braid may lie as a
braid of braids only from another point of its word (a conjugate), or not at
all. What is found is exact; what is not found says nothing against it.
A disk, a lace card and a hexagonal programme are made from a word exactly
(a test reads each back), though how few moves they take is searched.
