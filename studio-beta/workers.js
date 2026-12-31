// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The two workers: braidpy, through Pyodide, lays the braid (worker.js);
// settle.js settles it, and can be stopped and started afresh.  Braids made
// are kept, a dozen of them, to go back to at once; one being made goes on
// from where it was when more of it is asked for.

import { onChosen, rebase } from "./colours.js?v=a81441b070";
import { showTubeSection } from "./diagram.js?v=a81441b070";
import { describe, markStale, showKin, showKind, showMaking } from "./info.js?v=a81441b070";
import * as THREE from "three";
import { forgetDefaults, guessChoices, showDefaults } from "./defaults.js?v=a81441b070";
import { UNLISTED, catalog, entryDefaults, renderFields, setCatalog } from "./fields.js?v=a81441b070";
import { unpack } from "./frames.js?v=a81441b070";
import { machineShapes, machineWanted } from "./machine.js?v=a81441b070";
import { $ } from "./page.js?v=a81441b070";
import { braid, fit, show, showFrame, shownLaid, topAtFrame } from "./scene.js?v=a81441b070";
import { laceGears } from "./settings.js?v=a81441b070";
import { readSpec, specFromHash, writeSpec } from "./spec.js?v=a81441b070";

// Started by the page itself, before its modules (make.html).
export const worker = window.braidpy.worker;
export let pending = 0;
// How many times the form was changed by hand, and how many times it had
// been when the braid asked for last was asked for.
let changes = 0;
let changesMade = 0;

function setStatus(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}

// The yarns are settled in a worker of their own (settle.js): ended and
// started again, it stops at once whatever it was making.  It keeps the
// braid on its marudai between braids, to make more of it.
let settler = null;
let settling = null; // {id, settle} while it works
// A .b3d asked of the settler, waiting: its id and what to tell.
let b3dAsked = null;
let b3dCount = 0;
// What the status last said of a braid made, and which: said again once
// something loaded after it (worker.js's "loaded").
let said = null;
function startSettler() {
  if (settler) settler.terminate();
  settler = new Worker("settle.js?v=a81441b070");
  settling = null;
  b3dAsked?.reject(new Error("another braid was asked for"));
  b3dAsked = null;
  settler.onmessage = ({ data }) => {
    if (data.type === "b3d") {
      if (b3dAsked?.id !== data.id) return;
      if (data.error) b3dAsked.reject(new Error(data.error));
      else b3dAsked.resolve(data.text);
      b3dAsked = null;
      return;
    }
    if ((data.type === "result" || data.type === "error") && settling?.id === data.id) settling = null;
    heard(data);
  };
}
startSettler();

// The braid as braid3dmin saves it, made on the marudai by the settler
// (b3d.js): a promise of the file's text.
export function b3dOf(result) {
  b3dAsked?.reject(new Error("asked again"));
  return new Promise((resolve, reject) => {
    b3dAsked = { id: ++b3dCount, resolve, reject };
    settler.postMessage({
      type: "b3d",
      id: b3dCount,
      result,
      twist: result.used?.twist,
      d: result.used?.yarn_diameter ?? result.yarn_diameter,
    });
  });
}

// The braids made, by what they were made from: going back to one is then
// instant.
const madeBefore = new Map();
const KEEP = 12;
const keys = new Map(); // id -> what it was made from
// Each braid's kin, by what it was made from, for when it is shown again.
const kinOf = new Map();
// And the braid made other ways.
const makingOf = new Map();
// The gears the visitor wants a lace card made for (settings.js): told to
// braidpy before any braid is asked, and again when it changes, the other ways
// of the braids kept made again.
worker.postMessage({ type: "gears", value: laceGears() });
document.addEventListener("setting", ({ detail }) => {
  if (detail.name !== "lace_gears") return;
  makingOf.clear();
  worker.postMessage({ type: "gears", value: laceGears() });
});

function fromBraidpy({ data }) {
  // Laid by braidpy: shown, and handed on to be settled — stopping what
  // was being settled unless it can go on from it, on the marudai.
  if (data.type === "laid" && "settle" in data) {
    if (data.id !== pending) return;
    if (settling && settling.settle !== "marudai") startSettler();
    settling = { id: data.id, settle: data.settle };
    const { result, job, settle, twist } = data;
    settler.postMessage({ type: "settle", id: data.id, result, job, settle, twist });
    heard({ type: "laid", id: data.id, result });
    return;
  }
  heard(data);
}

// A braid made with the site, shown at once: what Python says as it starts
// follows that, rather than replacing it.
const AT_ONCE = "Made with the site: shown at once.";
let shownAtOnce = 0;

// A braid's kind (braidpy.apps.web.classify), worked out after it was drawn,
// kept by its description as its kin are, and put into its info when it is
// shown again.
const kindOf = new Map();
function withKind(result, key) {
  const found = key && kindOf.get(key);
  if (!found || !result?.info) return;
  Object.assign(result.info, found);
  delete result.info.kind_later;
}

function heard(data) {
  if (data.type === "loaded") {
    // What was loading is loaded: the braid shown is said again, if it is
    // still the braid asked for.
    if (said?.id === pending) setStatus(said.text);
  } else if (data.type === "status") {
    setStatus(shownAtOnce && shownAtOnce === pending ? `${AT_ONCE} ${data.text}` : data.text);
  } else if (data.type === "ready") {
    offer(data.catalog);
    $("build").disabled = false;
    $("build").textContent = "Braid";
    // Unless a braid made with the site is already being shown.
    if (!pending) submit();
    else if (shownAtOnce === pending) setStatus(AT_ONCE);
  } else if (data.type === "making") {
    if (data.id !== pending) return;
    if (keys.has(data.id)) {
      makingOf.set(keys.get(data.id), data.making);
      if (makingOf.size > KEEP) makingOf.delete(makingOf.keys().next().value);
    }
    showMaking(data.making);
  } else if (data.type === "b3d" || data.type === "rewritten") {
    // A braid3d design read, or a braid word rewritten: the form filled
    // with it, and made.  Written to show its tube, the diagram draws where
    // the curve is round in it.
    showTubeSection(data.tube ?? null);
    writeSpec(data.spec);
    submit();
  } else if (data.type === "facts") {
    // What is known of the word typed, as long as nothing was typed since.
    if (data.id === changes && data.facts) describe(data.facts, undefined, true);
  } else if (data.type === "sinnet") {
    document.dispatchEvent(new CustomEvent("braid-sinnet", { detail: data }));
  } else if (data.type === "kind") {
    if (keys.has(data.id)) {
      kindOf.set(keys.get(data.id), data.kind);
      if (kindOf.size > KEEP) kindOf.delete(kindOf.keys().next().value);
    }
    if (data.id === pending) showKind(data.kind);
  } else if (data.type === "kin") {
    if (data.id !== pending) return;
    if (keys.has(data.id)) {
      kinOf.set(keys.get(data.id), data.kin);
      if (kinOf.size > KEEP) kinOf.delete(kinOf.keys().next().value);
    }
    showKin(data.kin);
  } else if (data.type === "turned" || data.type === "origin") {
    // The machine's handle, turned by hand: for machine.js.
    document.dispatchEvent(new CustomEvent(`machine-${data.type}`, { detail: data }));
  } else if (data.type === "geometry") {
    machineShapes.set(data.name, data.shape);
    if (data.name === machineWanted) document.dispatchEvent(new CustomEvent("machine-shape"));
  } else if (data.type === "frame") {
    if (data.id !== pending || !braid) return;
    // The making, as it goes: framed on it from its first moment.
    showFrame(data.frame, data.disk, data.colours);
    if (!braid.framed) {
      braid.framed = true;
      braid.turner.updateMatrixWorld(true);
      braid.box = new THREE.Box3().setFromObject(braid.frame);
      fit();
    }
    topAtFrame(data.frame);
  } else if (data.type === "shape_of") {
    if (data.id !== pending) return;
    // The shape a sinnet is made from, offered beside the form at once.
    document.dispatchEvent(new CustomEvent("braid-shape-of", { detail: data.shape }));
  } else if (data.type === "shape") {
    if (data.id !== pending) return;
    // A sinnet's shape, drawn beside the form before its yarns are laid.
    document.dispatchEvent(new CustomEvent("braid-shape", { detail: data.shape }));
  } else if (data.type === "laid") {
    if (data.id !== pending) return;
    withKind(data.result, keys.get(data.id));
    // For what draws a braid's making beside the form (editor.js).
    document.dispatchEvent(new CustomEvent("braid-laid", { detail: data.result }));
    // Settling sends the braid as it goes: the view stays put.
    if (rebase(data.result)) relink();
    show(data.result, null, shownLaid === data.id);
    if (changes !== changesMade) markStale();
  } else if (data.type === "result") {
    if (data.id !== pending) return;
    // Its kind, if worked out while it was being settled.
    withKind(data.result, keys.get(data.id));
    // Drawn beside the form as when laid (editor.js): a braid made with the
    // site, or made before, comes whole, never laid first.
    document.dispatchEvent(new CustomEvent("braid-laid", { detail: data.result }));
    if (keys.has(data.id) && (data.seconds || data.premade)) {
      madeBefore.set(keys.get(data.id), data.result);
      if (madeBefore.size > KEEP) madeBefore.delete(madeBefore.keys().next().value);
    }
    shownAtOnce = data.premade ? data.id : 0;
    said = {
      id: data.id,
      text: data.premade
        ? AT_ONCE
        : data.seconds
          ? `Made in ${data.seconds.toFixed(1)} s.`
          : "Made before: shown again.",
    };
    setStatus(said.text);
    // The tight braid replaces the laid one where the view already is —
    // unless it was beaten up, much shorter than it was laid.
    if (rebase(data.result)) relink();
    const sideways = data.result.settled === "sideways" || data.result.settled === "endless";
    show(data.result, data.seconds, shownLaid === data.id && sideways);
    if (changes !== changesMade) markStale();
    showDefaults(data.result.used);
    document.dispatchEvent(
      new CustomEvent("machine-met", { detail: data.result.info?.collision?.at ?? [] }),
    );
  } else if (data.type === "error") {
    if (data.id !== undefined && data.id !== pending) return;
    setStatus(data.message, true);
    // For what changed the form from beside it (editor.js), to undo.
    document.dispatchEvent(new CustomEvent("braid-error", { detail: data.message }));
  }
}

// The form, filled with what can be made as soon as that is known: from
// the site (catalog.json), long before braidpy is ready to make any of
// it — or, without it, from braidpy when it is.
let offered = false;
function offer(sources) {
  if (offered || !sources) return;
  offered = true;
  setCatalog(sources);
  const select = $("source");
  const spec = specFromHash() || { source: "word", ...catalog.word.defaults };
  for (const [source, about] of Object.entries(catalog)) {
    // Out of the menu for now, but still made from a link to it.
    if (UNLISTED.has(source) && spec.source !== source) continue;
    select.append(new Option(about.title, source));
  }
  writeSpec(spec);
  // A braid made with the site is shown at once, before Python is ready.
  premadeFor(readSpec()).then((found) => {
    if (found && !pending) submit();
  });
}

// The braids made with the site (web/build.py, braidpy.apps.web.premade): each
// catalogued braid and braid word example as it comes, laid as braidpy lays
// it.  One asked for is shown from there at once, Python or not.
const premadeIndex = fetch("made/index.json")
  .then((response) => (response.ok ? response.json() : []))
  .catch(() => []);
// What only the page does with a braid — how it is settled, its colours —
// and not what braidpy makes.
const PAGE_ONLY = new Set(["settle", "twist", "colours"]);

function same(a, b) {
  if (a === undefined || b === undefined) return a === b;
  const x = Number(a), y = Number(b);
  return String(a).trim() !== "" && Number.isFinite(x) && Number.isFinite(y) ? x === y : String(a) === String(b);
}

// The braid made with the site that is the one asked for: each setting as
// asked, or the source's default where it was not.  Its index entry: the
// file it was laid in, and the one it was settled in, if it was.
async function premadeFor(spec) {
  const defaults = catalog?.[spec.source]?.defaults;
  if (!defaults) return null;
  for (const entry of await premadeIndex) {
    const made = entry.spec;
    if (made.source !== spec.source) continue;
    const settings = new Set([...Object.keys(made), ...Object.keys(spec)].filter((k) => !PAGE_ONLY.has(k)));
    // As asked, else the braid's own, else the source's.
    const as = (from, k) => (k in from ? from[k] : (entryDefaults(spec.source, from.name)[k] ?? defaults[k]));
    if ([...settings].every((k) => same(as(spec, k), as(made, k)))) return entry;
  }
  return null;
}

// Kept gzipped (web/build.py), and unpacked here as they come: gzip's
// own first two bytes say so, in case a server has unpacked one already.
const GZIP_MAGIC = [0x1f, 0x8b];

async function fetched(file) {
  try {
    const response = await fetch(`made/${file}`);
    if (!response.ok) return null;
    const bytes = new Uint8Array(await response.arrayBuffer());
    const packed = GZIP_MAGIC.every((byte, k) => bytes[k] === byte);
    const body = packed ? new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")) : new Blob([bytes]).stream();
    return await new Response(body).json();
  } catch {
    return null;
  }
}

// The braid asked for, made with the site: settled, if it was and is to be
// settled as it comes; laid, for the page to settle, if not.
async function premade(spec) {
  const entry = await premadeFor(spec);
  if (!entry) return null;
  if (entry.settled && !("settle" in spec) && !("twist" in spec)) {
    const settled = await fetched(entry.settled);
    if (settled) return { settled: { ...settled, marudai: unpack(settled.marudai) } };
  }
  const laid = await fetched(entry.file);
  return laid ? { laid } : null;
}
window.braidpy.catalog.then(offer);

// What braidpy said while the page loaded, then the rest as it comes.
worker.onmessage = fromBraidpy;
for (const data of window.braidpy.early.splice(0)) fromBraidpy({ data });

// Published as a beta, it says so.
if (location.pathname.includes("/studio-beta/")) {
  const badge = document.createElement("span");
  badge.className = "beta";
  badge.textContent = "beta";
  badge.title = "Braid Studio as it is being made: it may change, or break";
  document.querySelector("h1").append(" ", badge);
}

// Braid: the braid described — made before, shown again; more of the one
// on the marudai, made on from it; anything else made anew, stopping what
// was being made.
// A braid word rewritten in place, as a button by it asks: braidpy
// rewrites it (braidpy.apps.web.rewritten), and it is made.
export function rewrite(how, after = null) {
  worker.postMessage({ type: "rewrite", how, spec: readSpec(), after });
}

export function submit() {
  const spec = readSpec();
  pending += 1;
  changesMade = changes;
  history.replaceState(null, "", "#" + new URLSearchParams(spec).toString());
  const key = JSON.stringify(spec, Object.keys(spec).sort());
  keys.set(pending, key);
  showKin(kinOf.get(key));
  showMaking(makingOf.get(key));
  if (madeBefore.has(key)) {
    const result = madeBefore.get(key);
    madeBefore.delete(key);
    madeBefore.set(key, result);
    heard({ type: "result", id: pending, result, seconds: 0 });
    return;
  }
  const id = pending;
  premade(spec).then((made) => {
    if (id !== pending) return;
    if (made?.settled) {
      // Shown settled at once; braidpy, when it is ready, finds its kin
      // and other ways from what is known of it.
      heard({ type: "result", id, result: made.settled, seconds: 0, premade: true });
      const stand = made.settled.ashley_shape?.stand;
      worker.postMessage({ type: "build", id, spec, info: made.settled.info, stand });
    } else if (made?.laid) {
      worker.postMessage({ type: "build", id, spec, premade: made.laid });
    } else {
      worker.postMessage({ type: "build", id, spec });
    }
  });
}

// A colour chosen by hand belongs to the braid asked for, so the link keeps
// it — written again without making anything, since nothing has changed but
// what the strands are painted with.
onChosen((saved) => {
  if (saved) relink();
});

// The address written again for the braid asked for, nothing made.
function relink() {
  history.replaceState(null, "", "#" + new URLSearchParams(readSpec()).toString());
}

// Reset: stop whatever is being made, and forget the marudai and the
// braids made, so that the next is made from the start.
$("restart").addEventListener("click", () => {
  pending += 1;
  startSettler();
  madeBefore.clear();
  setStatus("Reset: the next braid is made from the start.");
});

// The form changed: what is known of the braid is to be found again, "--"
// until it is — at once for a word, as it is typed (braidpy.apps.web.facts),
// once typing pauses; for anything else, when it is made.
// How long typing pauses, in milliseconds, before a word's facts are asked.
const FACTS_WAIT_MS = 300;
let factsTimer = 0;
function changed() {
  changes += 1;
  markStale();
  clearTimeout(factsTimer);
  if ($("source").value !== "word") return;
  factsTimer = setTimeout(() => {
    worker.postMessage({ type: "facts", id: changes, spec: readSpec() });
  }, FACTS_WAIT_MS);
}
$("form").addEventListener("input", changed);
// The times it is made, by the button, under the form.
$("times-field").addEventListener("input", changed);

$("form").addEventListener("submit", (event) => {
  event.preventDefault();
  submit();
});

$("source").addEventListener("change", () => {
  renderFields($("source").value);
  forgetDefaults();
  guessChoices($("source").value);
});
