// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// braidpy, in the browser: Pyodide runs braidpy itself, in this worker, so
// the page stays responsive while a braid is laid and tightened.
//
// Messages in:   {type: "init", pyodideUrl}
//                {type: "build", id, spec, premade?, info?, stand?}
//                  premade: the braid as the site was built with it, for a
//                  catalog braid as it comes (web/build.py): laid at
//                  once, without waiting for Python; info: what is known
//                  of one the page already shows settled, for its kin
//                {type: "geometry", name}
//                {type: "sinnet", id}
//                {type: "turn", id, name, loading, time}
//                {type: "origin", name, place, time}
//                {type: "rewrite", how, spec, after}
//                  a braid word rewritten in place, as a button by it asks
//                {type: "b3d", text}
//                  a design saved by braid3d, to read as your own mobidai
// Messages out:  {type: "status", text}
//                {type: "ready", catalog, version}
//                {type: "shape", id, shape}  a sinnet's shape, as Ashley
//                  draws it, before its yarns are laid (web.shape_drawing)
//                {type: "shape_of", id, shape}  the shape a sinnet is made
//                  from, or null, before its yarns are laid (web.shape_of)
//                {type: "laid", id, result, job, settle, twist}
//                  the braid as laid, for settle.js to settle
//                {type: "kin", id, kin}
//                {type: "kind", id, kind}
//                {type: "making", id, making}
//                  the braid made other ways: a kumihimo disk's moves and a
//                  lace machine's punchcard (braidpy.apps.web.making.for_page)
//                {type: "sinnet", id, sinnet}
//                  a sinnet on Ashley's stand, searched for when asked
//                  the braid's other ways of being made, and the braids
//                  nearest it (braidpy.apps.topology_catalog.for_page)
//                {type: "geometry", name, shape}
//                {type: "b3d", spec}
//                  the design read, as a description to make
//                {type: "rewritten", spec, tube}
//                  the word rewritten (web.rewritten), as a description to make
//                {type: "turned", id, turned}
//                  a machine's handle turned by hand (web.machine_turned)
//                {type: "origin", origin}
//                  where a carrier put on it then goes in its loading
//                {type: "loaded"}
//                  networkx loaded: the status said so, and may say the
//                  braid again
//                {type: "error", id?, message}

// The yarns are settled in a worker of their own: see settle.js.

let pyodide = null;
let machinesReady = false;
// How many geometry asks have come: a queued one that a later ask has
// superseded is skipped, for each ask has the whole machine laid out again.
let geometryAsked = 0;
// The catalog of braids by topology, made with the site: without it, no
// kin are found.
let topologies = false;

function status(text) {
  self.postMessage({ type: "status", text });
}

// Fetched for the browser to keep, nothing more: Pyodide, asking for it
// later, finds it in the browser's cache, or on its way there.
function prefetch(url) {
  return fetch(url)
    .then((response) => response.arrayBuffer())
    .catch(() => {});
}

async function init(pyodideUrl) {
  // What braidpy needs is fetched while Python starts, rather than after:
  // numpy, braidpy's wheels and the catalog by topology.
  const base = new URL("wheels/", self.location.href);
  // Asked afresh every time: it names the wheels of this build, each under
  // its own fingerprint (build.py), never an old one the browser kept.
  const manifest = fetch(new URL("manifest.json", base), { cache: "no-cache" }).then((r) =>
    r.json(),
  );
  manifest.then((m) => m.wheels.forEach((wheel) => prefetch(new URL(wheel, base))));
  fetch(pyodideUrl + "pyodide-lock.json")
    .then((r) => r.json())
    .then((lock) => prefetch(pyodideUrl + lock.packages.numpy.file_name))
    .catch(() => {});
  const topologiesFound = fetch(new URL("topologies.json", self.location.href), {
    cache: "no-cache",
  }).catch(() => null);
  // What can be made, made with the site: the page fills its form from it
  // (make.html), and braidpy need not work it out again — a second or more
  // of every visit.  Only a site without it is offered braidpy's.
  const catalogMade = fetch(new URL("catalog.json", self.location.href), { cache: "no-cache" })
    .then((response) => response.ok)
    .catch(() => false);

  status("Loading Python…");
  importScripts(pyodideUrl + "pyodide.js");
  pyodide = await loadPyodide({ indexURL: pyodideUrl });

  status("Loading the braid engine…");
  // Installed as they are, without resolving what they ask for: braidpy's
  // other dependencies are for drawing, which the page does itself, or for
  // what the page does not ask of it (sympy, for Burau matrices).
  const { wheels } = await manifest;
  await pyodide.loadPackage(
    ["numpy", ...wheels.map((wheel) => new URL(wheel, base).href)],
    { messageCallback: () => {} },
  );

  await pyodide.runPythonAsync(`
import warnings
warnings.filterwarnings("ignore", category=SyntaxWarning)
import json
from braidpy.apps import web
`);
  const catalog = (await catalogMade)
    ? null
    : JSON.parse(await pyodide.runPythonAsync("json.dumps(web.catalog())"));
  try {
    const found = await topologiesFound;
    if (found?.ok) {
      pyodide.globals.set("topologies_json", await found.text());
      await pyodide.runPythonAsync(`
from braidpy.apps import topology_catalog
topologies = topology_catalog.load(json.loads(topologies_json))
del topologies_json
`);
      topologies = true;
    }
  } catch {
    topologies = false;
  }
  self.postMessage({ type: "ready", catalog, version: (await manifest).version });
}

// The newest braid asked for: one asked for before it is not laid.
let latest = 0;

async function build(id, spec) {
  if (id !== latest) return;
  if (["machine", "lace", "hexagonal"].includes(spec.source)) await machinery();
  status("Laying the yarns…");
  pyodide.globals.set("spec_json", JSON.stringify(spec));
  // A sinnet from a shape is drawn at once (editor.js), before its yarns
  // are laid, which takes many times longer.
  if (spec.source === "shape") {
    try {
      const shape = await pyodide.runPythonAsync("json.dumps(web.shape_drawing(json.loads(spec_json)))");
      self.postMessage({ type: "shape", id, shape: JSON.parse(shape) });
    } catch {
      // The build below says what is wrong.
    }
  }
  // A sinnet's shape, if a shape makes it, from its moves alone: offered
  // at once (editor.js), not once the yarns are laid.
  if (spec.source === "sinnet") {
    try {
      const found = await pyodide.runPythonAsync("json.dumps(web.shape_of(json.loads(spec_json)))");
      self.postMessage({ type: "shape_of", id, shape: JSON.parse(found) });
    } catch {
      // The build below says what is wrong.
    }
  }
  let result;
  try {
    // braidpy lays the yarns and says how to tighten them; the tightening
    // itself, the slow part, is done in settle.js.
    const text = await pyodide.runPythonAsync(
      "json.dumps(web.build(json.loads(spec_json), tighten=False, kind_now=False))",
    );
    result = JSON.parse(text);
  } catch (error) {
    self.postMessage({ type: "error", id, message: pythonMessage(error) });
    return;
  }
  laid(id, spec, result);
  await kin(id, result.info, spec);
  await making(id, result.info, standOf(spec, result.ashley_shape?.stand));
  await kind(id, result.info);
}

// Which of periodic, reducible or pseudo-Anosov the braid is, once it is
// drawn: seconds for some braids of a few dozen crossings, a minute here.
async function kind(id, info) {
  if (!info.kind_later || id !== latest) return;
  pyodide.globals.set("info_json", JSON.stringify(info));
  try {
    const text = await pyodide.runPythonAsync("json.dumps(web.classify(json.loads(info_json)))");
    self.postMessage({ type: "kind", id, kind: JSON.parse(text) });
  } catch {
    // Nothing shown.
  }
}

// The braid as braidpy laid it — here, or when the site was built — handed
// on to be settled.
function laid(id, spec, result) {
  const job = result.tighten;
  delete result.tighten;
  // Automatic: a braid whose moves are known — a disk braid, or a word
  // rolled onto a ring — is made on a marudai, the closest to a real braid;
  // any other is tightened sideways.
  let settle = (spec.settle ?? "auto") === "auto" ? (result.disk ? "marudai" : "sideways") : spec.settle;
  // By physics, every yarn is a yarn: a rigid core is not held rigid.
  const rigid = job?.rigid?.some(Boolean);
  if (
    job &&
    settle !== "sideways" &&
    settle !== "endless" &&
    (settle === "marudai" ? !result.disk : settle === "carriers" ? !result.carriers : rigid)
  ) {
    result.notes = [
      ...(result.notes || []),
      settle === "marudai"
        ? "Only disk braids and braid words are made on a marudai for now: these yarns were tightened sideways."
        : settle === "carriers"
          ? "Only a machine's braid is made by its carriers, and not yet round a core: these yarns were tightened sideways."
          : "Settled by physics, a rigid core would bend as a yarn does: these yarns were tightened sideways.",
    ];
    settle = "sideways";
  }
  // Shown as laid straight away; settled in settle.js.
  self.postMessage({ type: "laid", id, result, job: job ?? null, settle, twist: spec.twist });
}

// A braid made as a sinnet already, from a shape or on Ashley's stand: that
// sinnet, as Braid Studio makes it on the stand, so that it need not be
// searched for: a shape's is its drawing's (the page hands it on for a
// braid it shows settled). None for any other braid.
function standOf(spec, shapeStand) {
  return spec.source === "sinnet" ? spec : (shapeStand ?? null);
}

// The braid made other ways (braidpy.making): cheap, worked out for every
// braid; a sinnet on Ashley's stand is searched for only when asked, unless
// the braid was made as one (standOf).
// The gears the page wants the lace card made for (a setting of the visitor's):
// None, the fewest that make it.
let laceGears = null;
let lastInfo = null;
let lastStand = null;
async function making(id, info, stand = null) {
  if (id !== latest) return;
  lastInfo = info;
  lastStand = stand;
  pyodide.globals.set("info_json", JSON.stringify(info));
  try {
    const text = await pyodide.runPythonAsync(`
from braidpy.apps.web import making as _making
json.dumps(_making.for_page(json.loads(info_json), ${Number.isInteger(laceGears) ? laceGears : "None"}))
`);
    self.postMessage({ type: "making", id, making: { ...JSON.parse(text), stand } });
  } catch {
    // Nothing shown.
  }
}

// The gears asked for the lace card changed: the braid's other ways made again
// for them, if there is a braid.
async function gears(value) {
  laceGears = Number.isInteger(value) && value > 0 ? value : null;
  if (lastInfo) await making(latest, lastInfo, lastStand);
}

async function sinnet(id) {
  if (!lastInfo) return;
  pyodide.globals.set("info_json", JSON.stringify(lastInfo));
  let found = null;
  try {
    found = JSON.parse(
      await pyodide.runPythonAsync(`
from braidpy.apps.web import making as _making
json.dumps(_making.sinnet_for_page(json.loads(info_json)))
`),
    );
  } catch {
    found = null;
  }
  self.postMessage({ type: "sinnet", id, sinnet: found });
}

// The braid's kin, once it is on its way: what it costs is the braid's
// fingerprint, milliseconds.  Not finding them is no error worth showing.
async function kin(id, info, spec) {
  if (!topologies || id !== latest) return;
  // Said again here: a braid made with the site is not built, so no other
  // step has put its description there.
  pyodide.globals.set("spec_json", JSON.stringify(spec));
  pyodide.globals.set("info_json", JSON.stringify(info));
  try {
    const text = await pyodide.runPythonAsync(
      "json.dumps(topology_catalog.for_page(json.loads(spec_json), json.loads(info_json), topologies))",
    );
    self.postMessage({ type: "kin", id, kin: JSON.parse(text) });
  } catch {
    // Nothing shown.
  }
}

// The last line of a Python traceback is what went wrong.
function pythonMessage(error) {
  const text = String(error && error.message ? error.message : error);
  const lines = text.trim().split("\n").filter((line) => line.trim());
  const last = lines[lines.length - 1] || text;
  return last.replace(/^[\w.]*(Error|Exception):\s*/, "");
}

let queue = Promise.resolve();
// A machine from above, for the page to load it by hand.
async function geometry(name) {
  await machinery();
  pyodide.globals.set("machine_name", name);
  // A card of your own that cannot drive the machine says why, in the panel.
  let shape;
  try {
    shape = JSON.parse(await pyodide.runPythonAsync("json.dumps(web.machine_geometry(machine_name))"));
  } catch (error) {
    shape = { error: pythonMessage(error) };
  }
  self.postMessage({ type: "geometry", name, shape });
}

// A machine's handle turned by hand, and where a carrier put on it at a
// later step goes in its loading: see braidpy.making.horn_gear.handle.
async function turn(message) {
  await machinery();
  pyodide.globals.set("turn_job", JSON.stringify(message));
  // Not turned — a loading braidpy cannot read — is no error worth
  // showing: the machine is drawn as loaded.
  let turned = null;
  try {
    turned = JSON.parse(
      await pyodide.runPythonAsync(`
job = json.loads(turn_job)
json.dumps(web.machine_turned(job["name"], job["loading"], job["time"]))
`),
    );
  } catch {
    turned = null;
  }
  self.postMessage({ type: "turned", id: message.id, turned });
}

// A braid word rewritten in place, as the buttons by it ask
// (braidpy.apps.web.rewritten): mirrored, flipped, without its handles…
async function rewrite(message) {
  pyodide.globals.set("rewrite_job", JSON.stringify(message));
  try {
    const spec = JSON.parse(
      await pyodide.runPythonAsync(`
job = json.loads(rewrite_job)
json.dumps(web.rewritten(job["spec"], job["how"], job.get("after")))
`),
    );
    // Written to show its tube, or its bundles: where they are in the word, to draw.
    const shows = { tube: "tube_section", bundles: "bundle_section" }[message.how];
    const tube = shows
      ? JSON.parse(
          await pyodide.runPythonAsync(
            `job = json.loads(rewrite_job)\njson.dumps(web.${shows}(job["spec"]${message.how === "tube" ? ', job.get("after")' : ""}))`,
          ),
        )
      : null;
    self.postMessage({ type: "rewritten", spec, tube });
  } catch (error) {
    self.postMessage({ type: "error", message: pythonMessage(error) });
  }
}

// A design saved by braid3d, as your own mobidai braid (braidpy.apps.web.from_b3d).
async function b3d(text) {
  pyodide.globals.set("b3d_text", text);
  const spec = JSON.parse(await pyodide.runPythonAsync("json.dumps(web.from_b3d(b3d_text))"));
  self.postMessage({ type: "b3d", spec });
}

async function origin(message) {
  await machinery();
  pyodide.globals.set("origin_job", JSON.stringify(message));
  let found = null;
  try {
    found = JSON.parse(
      await pyodide.runPythonAsync(`
job = json.loads(origin_job)
json.dumps(web.machine_origin(job["name"], job["place"], job["time"]))
`),
    );
  } catch {
    found = null;
  }
  self.postMessage({ type: "origin", origin: found });
}

async function machinery() {
  if (machinesReady) return;
  status("Loading networkx, for the machines…");
  await pyodide.loadPackage(["networkx"], { messageCallback: () => {} });
  machinesReady = true;
  // Loaded after the braid was shown — for the machine drawn in the form,
  // its kin — the page puts back what it said of the braid.
  self.postMessage({ type: "loaded" });
}

// What is known of a word before its yarns are laid (braidpy.apps.web.facts),
// asked as it is typed: only the newest asked is answered, and a word that
// cannot be read yet has none.
let factsAsked = 0;
async function facts(message) {
  if (message.asked !== factsAsked) return;
  pyodide.globals.set("facts_spec", JSON.stringify(message.spec));
  let found = null;
  try {
    found = JSON.parse(
      await pyodide.runPythonAsync("json.dumps(web.facts(json.loads(facts_spec)))"),
    );
  } catch {
    found = null;
  }
  self.postMessage({ type: "facts", id: message.id, facts: found });
}

self.onmessage = (event) => {
  const message = event.data;
  if (message.type === "build") latest = message.id;
  if (message.type === "facts") message.asked = ++factsAsked;
  if (message.type === "geometry") message.asked = ++geometryAsked;
  // A catalog braid made with the site is laid at once, Python or not:
  // only what is found from it — its kin, its other ways — waits for Python.
  if (message.type === "build" && (message.premade || message.info)) {
    const { id, spec, premade, stand } = message;
    // Laid at once for the page to settle — or already shown settled.
    if (premade) laid(id, spec, premade);
    const info = premade ? premade.info : message.info;
    queue = queue.then(async () => {
      if (id !== latest) return;
      await kin(id, info, spec);
      await making(id, info, standOf(spec, premade ? premade.ashley_shape?.stand : stand));
    });
    return;
  }
  queue = queue.then(async () => {
    try {
      if (message.type === "init") await init(message.pyodideUrl);
      else if (message.type === "build") await build(message.id, message.spec);
      else if (message.type === "geometry") {
        // No longer the machine wanted: the page has moved on, and the
        // newest ask is answered in this one's place.
        if (message.asked === geometryAsked) await geometry(message.name);
      }
      else if (message.type === "turn") await turn(message);
      else if (message.type === "sinnet") await sinnet(message.id);
      else if (message.type === "gears") await gears(message.value);
      else if (message.type === "origin") await origin(message);
      else if (message.type === "b3d") await b3d(message.text);
      else if (message.type === "rewrite") await rewrite(message);
      else if (message.type === "facts") await facts(message);
    } catch (error) {
      self.postMessage({
        type: "error",
        id: message.id,
        message: pythonMessage(error),
      });
    }
  });
};
