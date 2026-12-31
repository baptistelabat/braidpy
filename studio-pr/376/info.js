// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The card over the braid: what is known of it, its words to copy or make
// again; its strands' colours; the other ways of making it, the braids
// nearest it, and notes — a tab each, folded to their names when not
// wanted.

import { showNormalForm } from "./diagram.js?v=e91ef532be";
import { catalog } from "./fields.js?v=e91ef532be";
import { englishText, tr } from "./i18n.js?v=e91ef532be";
import { makeLink } from "./links.js?v=e91ef532be";
import { $, round } from "./page.js?v=e91ef532be";
import { lastResult } from "./scene.js?v=e91ef532be";
import { GEAR_CHOICES, laceGears, setSetting } from "./settings.js?v=e91ef532be";
import { widestAcross } from "./section.js?v=e91ef532be";
import { writeSpec } from "./spec.js?v=e91ef532be";
import { pending, submit, worker } from "./workers.js?v=e91ef532be";

// The card's tabs, each with the panel it shows: one shown at a time.
// The tab shown clicked again, or the fold, folds the card to its tabs and
// gives the view the room.
const TABS = ["tab-about", "tab-strands", "tab-more", "tab-cards"];
function choose(chosen) {
  const board = $("board");
  const again = $(chosen).getAttribute("aria-selected") === "true";
  board.classList.toggle("folded", again && !board.classList.contains("folded"));
  if (again) return;
  board.classList.remove("folded");
  for (const tab of TABS) {
    $(tab).setAttribute("aria-selected", String(tab === chosen));
    $($(tab).getAttribute("aria-controls")).hidden = tab !== chosen;
  }
}
for (const tab of TABS) $(tab).addEventListener("click", () => choose(tab));
$("board-fold").addEventListener("click", () => $("board").classList.toggle("folded"));

// A lace machine's card as the cardboards to cut (planform, an SVG) in a tab
// of its own, as the picture it will be cut as; no tab for another braid.
let cardsUrl = null;
function showCards(planform, diagonal) {
  if (cardsUrl) URL.revokeObjectURL(cardsUrl);
  cardsUrl = planform ? URL.createObjectURL(new Blob([planform], { type: "image/svg+xml" })) : null;
  $("cards-image").src = cardsUrl ?? "";
  $("tab-cards").hidden = !planform;
  // Not every machine's strips fit a page on the diagonal.
  $("cards-save-diagonal").hidden = !diagonal;
  // Showing, and no longer there: back to the braid.
  if (!planform && $("tab-cards").getAttribute("aria-selected") === "true") {
    $("tab-about").setAttribute("aria-selected", "true");
    $("tab-cards").setAttribute("aria-selected", "false");
    $("about").hidden = false;
    $("cards-panel").hidden = true;
  }
}

// The braid the card describes, to describe again when its kind comes.
let described = null;
// The form changed since it was described: what was known of it is to be
// found again, each value "--" until it is.
let stale = false;
// A value to be found again, or worked out once the braid is made.
const PENDING = "--";

// What is known of a braid made — or, with ``facts``, of a word before
// its yarns are laid (braidpy.apps.web.facts), what needs them pending.
export function describe(result, seconds, facts = false) {
  if (result !== described?.result) stale = false;
  described = { result, seconds, facts };
  // The braid diagram sets the parts of the normal form apart, if the word
  // typed is the braid's normal form: as soon as it is typed, from what is
  // known of the word (facts), not only once the braid is made.
  showNormalForm(result.info?.garside_typed ?? result.info?.garside);
  $("board").hidden = false;
  // A disk's or a sinnet's moves have a page of their own (button by Braid).
  $("moves").hidden = facts || !result.moves_page;
  $("about").classList.toggle("stale", stale);
  $("about").classList.toggle("facts", facts);
  $("title").textContent = result.title;
  // Which braid this is: the word typed, not made yet, or the braid drawn
  // before the form changed; the braid drawn as asked says nothing.
  const which = facts
    ? "As typed, not made yet: press Braid"
    : stale
      ? "The braid drawn; the form has changed since"
      : "";
  $("which").textContent = which;
  $("which").hidden = !which;
  const info = result.info;
  // What the marudai's or the disk's hole must let through.
  const widest = facts ? null : widestAcross(result.strands, result.yarn_diameter);
  const rows = [
    ["Strands", info.n_strands],
    [
      // Every strand back where it started: after so many of its words, or
      // of its moves' cycles; so many made, and whether that is pure.
      "Pure after",
      info.repeated &&
        (info.pure_after === null
          ? `over 64 ${info.repeated}s`
          : times(info.pure_after, info.repeated)),
    ],
    ["Made", info.made && info.repeated && times(info.made, info.repeated)],
    ["Pure", info.pure === undefined ? undefined : info.pure ? "yes" : "no"],
    // Pure, and trivial with any one strand out, as the Borromean rings.
    ["Brunnian", info.brunnian === undefined ? undefined : info.brunnian ? "yes" : "no"],
    [
      // Every strand doing what its neighbour did a fraction of a period
      // before: one curve at even phases, which no period shorter than a
      // yarn per strand can hold (braidpy.one_track).
      "Uniform",
      info.uniform === undefined
        ? undefined
        : info.uniform
          ? `yes: period at least ${info.n_strands} yarns`
          : "no",
    ],
    [
      // Which of periodic, reducible or pseudo-Anosov it is
      // (Nielsen–Thurston); null when the search was too long.
      "Kind",
      facts
        ? PENDING
        : info.nielsen_thurston === undefined
        ? info.kind_later
          ? "working it out…"
          : undefined
        : info.nielsen_thurston === null
          ? "too much to tell"
          : info.nielsen_thurston,
    ],
    ["Should look", info.expected_shape && `${info.expected_shape} in cross-section`],
    ["Crossings", info.crossings],
    ["Exponent sum", info.exponent_sum],
    ["Permutation", info.permutation && info.permutation.join(" ")],
    // Braids side by side, on strands that never cross: a split braid.
    [
      "Splits",
      info.split &&
        `into ${info.split.length} parts that never cross: strands ${info.split
          .map((group) => group.join(" "))
          .join(" | ")}`,
    ],
    [
      "Normal form",
      info.garside &&
        `Δ^${info.garside.half_twists} and ${info.garside.factors} permutation braids`,
    ],
    ["Full twists", info.garside && info.garside.full_twists],
    // A reducible braid's strands that run together as a tube: a round curve
    // it keeps, in the braid read from where it is round (braidpy.round_curves).
    [
      "Round curve",
      info.round_curve &&
        `strands ${info.round_curve.strands.join(" ")} run together as a tube: a round curve about them is kept`,
    ],
    ["Read from", info.round_curve?.conjugate, { layout: "row" }],
    // Each strand of another braid made a bundle (braidpy.cabling): the
    // braid of the bundles, to make on its own, and what runs inside each.
    ["Cabled", info.cabled && cabledText(info.cabled)],
    ["Outer braid", info.cabled?.outer, { layout: "row", strands: info.cabled?.n }],
    // Its bundles together only read from another point of the braid: the
    // crossings to start after (braidpy.cabling.Cabling.start).
    ["Bundles together once read from", info.cabled?.start || undefined, { layout: "row" }],
    [
      "Inner braids",
      info.cabled && !info.cabled.laid ? info.cabled.inner.map((w) => w || "–").join(" | ") : undefined,
    ],
    ["Word", info.word, { layout: "row" }],
    ["Ring word", info.annular_word, { layout: "ring" }],
    [
      "Closest yarns",
      info.closest_approach === undefined
        ? undefined
        : `${info.closest_approach} for a yarn of ${round(result.yarn_diameter)}`,
    ],
    [
      "Widest across",
      facts ? PENDING : widest && `${round(widest.across)} (${widest.yarns.toFixed(1)} yarns)`,
    ],
    ["Computed in", seconds ? `${seconds.toFixed(1)} s` : undefined],
    ["", seconds === null ? "As laid — tightening…" : undefined],
  ];
  const list = $("info");
  list.replaceChildren();
  for (const [name, value, code] of rows) {
    if (value === undefined || value === null || value === "") continue;
    const term = document.createElement("dt");
    term.textContent = name;
    const detail = document.createElement("dd");
    if (code) {
      const text = String(value);
      const element = document.createElement("code");
      element.textContent = text;
      element.title = text;
      detail.append(element);
      if (code.layout) detail.append(wordActions(text, code.layout, code.strands ?? info.n_strands));
    } else {
      detail.textContent = value;
    }
    if (stale) detail.replaceChildren(PENDING);
    list.append(term, detail);
  }
  if (!facts) showCards(result.planform, result.planform_diagonal);
  const notes = $("notes");
  notes.replaceChildren(
    ...(result.notes ?? []).map((note) => {
      const item = document.createElement("li");
      item.textContent = note;
      return item;
    }),
  );
}

// The braid's kind, worked out after it was drawn (braidpy.apps.web.classify):
// the card described again with it.
export function showKind(kind) {
  // A word's facts are not the braid whose kind this is.
  if (!described || described.facts || !kind) return;
  Object.assign(described.result.info, kind);
  delete described.result.info.kind_later;
  describe(described.result, described.seconds);
}

// The form changed: each value shown "--" until the braid is described
// again.
export function markStale() {
  stale = true;
  if (described) describe(described.result, described.seconds, described.facts);
}

// The braid's kin (braidpy.apps.topology_catalog.for_page): every other way of
// making the same braid, and the braids nearest it, each a button to make
// it.  None: nothing known yet, nothing shown.
export function showKin(kin) {
  const box = $("kin");
  box.replaceChildren();
  if (!kin) return;
  const lists = [
    [
      "Also made as",
      kin.same,
      "The same braid, made another way: nothing measured here tells them apart",
    ],
    [
      "Nearest braids",
      kin.near,
      "Braids of the catalogs most like this one, by their topology — strands, loops, crossings, linking and Alexander polynomial — whatever way each is made",
    ],
  ];
  for (const [heading, methods, about] of lists) {
    if (!methods.length) continue;
    const title = document.createElement("h3");
    title.textContent = heading;
    title.title = about;
    const list = document.createElement("ul");
    for (const method of methods) {
      const item = document.createElement("li");
      const make = makeLink(method.title, method.spec, `Make it: ${method.title}`);
      const from = document.createElement("span");
      from.className = "muted";
      const source = catalog[method.source]?.title ?? method.source;
      from.textContent =
        method.distance === undefined ? ` ${source}` : ` ${source} · ${method.distance}`;
      if (method.distance !== undefined) from.title = "How unlike: 0 the same, up to 5";
      item.append(make, from);
      list.append(item);
    }
    box.append(title, list);
  }
}

// The braid made other ways (braidpy.making): its repeating unit as a
// kumihimo disk's moves, to make here; as a lace machine's punchcard and as
// a hexagonal machine's programme, to make here, copy or download; and,
// when asked, as a sinnet on Ashley's stand, which is searched for unless
// the braid was made as one (making.stand).  None:
// nothing shown.
export function showMaking(making) {
  const box = $("making");
  box.replaceChildren();
  // The braid's own word, to make as a braid word: always there to choose,
  // whatever else it can be made as.
  const info = described?.result?.info;
  const word = info?.word;
  if (!making?.lace && !making?.lace_error && !word) return;
  making = making ?? {};
  const title = document.createElement("h3");
  title.textContent = "Make it as…";
  title.title = "The same braid, made another way: each checked by reading the braid back off what makes it";
  const list = document.createElement("ul");
  const item = (...parts) => {
    const li = document.createElement("li");
    li.append(...parts);
    list.append(li);
    return li;
  };
  const muted = (text) => {
    const span = document.createElement("span");
    span.className = "muted";
    span.textContent = text;
    return span;
  };
  const link = (text, spec) => makeLink(text, spec);
  const small = (text, act) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "small";
    button.textContent = text;
    button.addEventListener("click", () => act(button));
    return button;
  };

  if (word) {
    item(
      link("Braid word", { source: "word", layout: "row", word, n_strands: info.n_strands, repeat: 1 }),
      muted(` ${info.n_strands} strands `),
      small("Copy word", (button) => copyText(word, button)),
    );
  }

  if (making.disk) {
    const moves = making.disk.moves.split(", ").length;
    item(
      link("Kumihimo disk", making.disk.spec),
      muted(` ${making.disk.spec.n_slots} slots, ${moves} moves a repeat `),
      small("Copy moves", (button) => copyText(making.disk.moves, button)),
    );
  }

  // A cable of bundles laid side by side: its outer braid, each bobbin
  // wound with its bundle's yarns together (braidpy.making._bundled).
  if (making.bundled) {
    const bundled = making.bundled;
    const moves = bundled.moves.split(", ").length;
    const yarns = bundled.yarns;
    const alike = yarns.every((k) => k === yarns[0]);
    item(
      link("Kumihimo disk, yarns wound together", bundled.spec),
      muted(
        alike
          ? ` ${yarns.length} bobbins, each wound with ${yarns[0]} yarns, ${moves} moves a repeat `
          : ` ${yarns.length} bobbins, wound with ${yarns.join(" ")} yarns, ${moves} moves a repeat `,
      ),
      small("Copy moves", (button) => copyText(bundled.moves, button)),
    );
  }

  // A braid made as a sinnet is that sinnet on the stand, not searched for.
  const stand = making.stand;
  if (stand) {
    const said = stand.counts ? ` this sinnet: spaces of ${stand.counts}, moves ${stand.moves}` : " this sinnet";
    item(link("Ashley's stand", stand), muted(said));
  }
  const sinnet = stand ? null : item(
    document.createTextNode("Ashley's stand "),
    small("Find a sinnet", (button) => {
      button.disabled = true;
      button.textContent = "Searching…";
      const asked = pending;
      const heard = ({ detail }) => {
        if (detail.id !== asked) return;
        document.removeEventListener("braid-sinnet", heard);
        const found = detail.sinnet;
        sinnet.replaceChildren();
        if (found?.spec) {
          sinnet.append(
            link("Ashley's stand", found.spec),
            muted(` a sinnet: spaces of ${found.spec.counts}, moves ${found.spec.moves}`),
          );
        } else if (found?.exact) {
          // No sinnet of the book's kind: the braid itself, one strand a space.
          const moves = found.exact.moves.split(", ").length;
          sinnet.append(
            link("Ashley's stand", found.exact),
            muted(` one strand a space, ${moves} moves a repeat: no sinnet of the book's kind makes it`),
          );
        } else {
          sinnet.append(muted("Ashley's stand: no sinnet found"));
        }
      };
      document.addEventListener("braid-sinnet", heard);
      worker.postMessage({ type: "sinnet", id: asked });
    }),
  );

  // The gears the card is made for: the fewest that make it, or a machine's:
  // a setting of the visitor's, kept (settings.js).
  const gearsChoice = () => {
    const choose = document.createElement("select");
    choose.className = "small";
    choose.title = "The gears of the lace machine: the fewest that make the card, or the machine you have (kept for next time)";
    choose.append(new Option("Fewest gears", ""));
    for (const gears of GEAR_CHOICES) choose.append(new Option(`${gears} gears`, String(gears)));
    choose.value = String(laceGears() ?? "");
    choose.addEventListener("change", () => setSetting("lace_gears", choose.value));
    return choose;
  };
  const lace = making.lace;
  if (making.lace_error) {
    item(
      document.createTextNode("Lace machine "),
      muted(`${making.lace_error} `),
      gearsChoice(),
    );
  }
  if (lace) {
    const card =
      `Lace machine of ${lace.gears} gears; bobbins in notches ${lace.threading}.\n` +
      "Two lines a step, ● punched: the gears turning anticlockwise ↺, then clockwise ↻.\n" +
      lace.card +
      "\n";
    item(
      lace.spec ? link("Lace machine", lace.spec) : document.createTextNode("Lace machine"),
      muted(
        lace.tube
          ? ` ${lace.gears} gears, ${lace.steps} steps a repeat, made as a tube `
          : ` ${lace.gears} gears, ${lace.steps} steps a repeat `,
      ),
      gearsChoice(),
      small("Copy card", (button) => copyText(card, button)),
      small("Download", () => {
        const file = new Blob([card], { type: "text/plain" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(file);
        a.download = "lace-card.txt";
        a.click();
        URL.revokeObjectURL(a.href);
      }),
    );
  }

  // A hexagonal machine with switches, its bobbins routed across the grid,
  // one to a gear (braidpy.making.hexagonal.routed_program): to make here,
  // copy or download.
  const hexagonal = making.hexagonal;
  if (hexagonal) {
    const program =
      `Hexagonal machine of ${hexagonal.gears} gears, with switches; bobbins at ${hexagonal.threading}.\n` +
      "A line a step: + a gear turning anticlockwise, - clockwise, . not; after |, each rotor, the same.\n" +
      hexagonal.program +
      "\n";
    item(
      link("Hexagonal machine", hexagonal.spec),
      muted(` ${hexagonal.gears} gears, ${hexagonal.steps} steps a repeat, a bobbin a gear `),
      small("Copy programme", (button) => copyText(program, button)),
      small("Download", () => {
        const file = new Blob([program], { type: "text/plain" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(file);
        a.download = "hexagonal-programme.txt";
        a.click();
        URL.revokeObjectURL(a.href);
      }),
    );
  }
  box.append(title, list);
}

// A braid's own word, to make again as a braid word — the same braid — or
// to copy.
// A cable in words: its outer braid's strands, each made of how many,
// side by side or braided inside.
function cabledText({ n, sizes, laid, inside }) {
  const alike = sizes.every((k) => k === sizes[0]);
  const how = { laid: "side by side", twisted: "twisted", braided: "braided" }[inside ?? (laid ? "laid" : "braided")];
  return alike
    ? `${n} strands, each made of ${sizes[0]} ${how}`
    : `${n} strands, made of ${sizes.join(" ")} ${how}`;
}

function wordActions(word, layout, strands) {
  const actions = document.createElement("span");
  actions.className = "actions";
  const make = document.createElement("button");
  make.type = "button";
  make.textContent = "Make from it";
  const kind = { ring: "ring word", band: "band word" }[layout] ?? "braid word";
  make.title = `Make this ${kind} as a braid word, once`;
  make.addEventListener("click", () => {
    // The same yarn, for the same look.
    const yarn = lastResult?.yarn_diameter;
    writeSpec({ source: "word", layout, word, n_strands: strands, repeat: 1 });
    if (yarn) $("yarn_diameter").value = round(yarn);
    submit();
  });
  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "Copy";
  copy.addEventListener("click", () => copyText(word, copy));
  actions.append(make, copy);
  return actions;
}

// Text to the clipboard, said so on the button that asked; where the
// browser will not, the text shown to copy by hand.
export async function copyText(text, button) {
  let copied = false;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.append(area);
    area.select();
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    }
    area.remove();
  }
  if (!copied) {
    window.prompt(tr("Copy it from here:"), text);
    return;
  }
  const was = englishText(button);
  button.textContent = "Copied ✓";
  setTimeout(() => (button.textContent = was), 1500);
}

function times(count, what) {
  return `${count} ${what}${count > 1 ? "s" : ""}`;
}
