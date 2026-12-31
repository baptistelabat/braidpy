// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The view's controls: tubes or lines, wireframes, the insets, spin,
// hanging, beads, Grow, sharing and saving; and what the page holds, for its
// tests.

import * as THREE from "three";
import { OBJExporter } from "three/addons/exporters/OBJExporter.js";
import { STLExporter } from "three/addons/exporters/STLExporter.js";
import { copyText } from "./info.js?v=a81441b070";
import { drawSection, section, top } from "./insets.js?v=a81441b070";
import { $ } from "./page.js?v=a81441b070";
import {
  awake,
  braid,
  camera,
  controls,
  fit,
  hangs,
  lastResult,
  beadsOn,
  made,
  portrait,
  renderer,
  SUBSTEPS,
  scene,
  showTubes,
  showAxis,
  showWireframe,
} from "./scene.js?v=a81441b070";
import { b3dOf, worker } from "./workers.js?v=a81441b070";

$("tubes").addEventListener("change", (event) => showTubes(event.target.checked));
$("showsection").addEventListener("change", (event) => {
  section.hidden = !event.target.checked || !lastResult;
  drawSection(lastResult);
});
$("showtop").addEventListener("change", (event) => {
  top.hidden = !event.target.checked || !braid || !braid.timeline;
  made(Number($("made").value));
});
$("spin").addEventListener("change", (event) => {
  controls.autoRotate = event.target.checked;
});
$("hanging").addEventListener("change", (event) => {
  if (!braid) return;
  hangs[braid.kind] = event.target.checked;
  braid.stand.rotation.x = event.target.checked ? Math.PI : 0;
  made(Number($("made").value));
  // Framed on the braid, not on a machine's deck, beads and all.
  const whole = braid.beads?.whole;
  whole?.removeFromParent();
  braid.box = new THREE.Box3().setFromObject(braid.turner);
  if (whole) braid.stand.add(whole);
  drawSection(lastResult);
  fit();
});
// The view stays where it is: beads and wireframes are seen from it.
$("showbeads").addEventListener("change", () => showTubes($("tubes").checked));
$("wireframe").addEventListener("change", (event) => showWireframe(event.target.checked));
$("showaxis").addEventListener("change", (event) => {
  showAxis(event.target.checked);
  // The insets mark the same middle.
  drawSection(lastResult);
  made(Number($("made").value));
});
$("reset").addEventListener("click", fit);
// The cross-section's name is drawn, not written: drawn again in another language.
document.addEventListener("language", () => drawSection(lastResult));
$("made").addEventListener("input", (event) => {
  growing = false;
  $("grow").textContent = "▶ Grow";
  made(Number(event.target.value));
});
// The arrow keys go a sub-step at a time, and with Shift a whole step, by
// the clock of whatever made the braid, from the one it is nearest.
$("made").addEventListener("keydown", (event) => {
  const way = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[event.key];
  if (!way || !braid) return;
  const [first, last] = braid.span;
  const length = last - first;
  // Made in less than a step: the slider's own steps.
  if (!(length >= 1)) return;
  event.preventDefault();
  const slider = $("made");
  const most = Number(slider.max);
  const per = event.shiftKey ? 1 : 1 / SUBSTEPS;
  const at = (Number(slider.value) / most) * length;
  const next = Math.min(length, Math.max(0, (Math.round(at / per) + way) * per));
  slider.value = String(Math.round((next / length) * most));
  slider.dispatchEvent(new Event("input"));
});

// Grow: from nothing to the whole braid in so long.
const GROW_MS = 12000;
let growing = false;
let growFrom = 0;
$("grow").addEventListener("click", () => {
  growing = !growing;
  $("grow").textContent = growing ? "⏸ Pause" : "▶ Grow";
  if (growing) {
    const most = Number($("made").max);
    if (Number($("made").value) >= most) $("made").value = 0;
    growFrom = performance.now() - (Number($("made").value) / most) * GROW_MS;
  }
});

$("share").addEventListener("click", () => copyText(location.href, $("share")));

function fileName(extension) {
  return lastResult.title.replace(/[^\w-]+/g, "_") + "." + extension;
}

function download(name, href) {
  const link = document.createElement("a");
  link.download = name;
  link.href = href;
  link.click();
  if (href.startsWith("blob:")) setTimeout(() => URL.revokeObjectURL(href), 1000);
}

// A design saved by braid3d or braid3dmin, whatever the source shown: read by
// braidpy (braidpy.apps.web.from_b3d) as your own disk braid, the form filled
// with it and made.  The file is no part of a link.
$("import-b3d").addEventListener("click", () => $("import-b3d-file").click());
$("import-b3d-file").addEventListener("change", async (event) => {
  const [file] = event.target.files;
  if (!file) return;
  worker.postMessage({ type: "b3d", text: await file.text() });
  event.target.value = "";
});

// Only a braid with a disk program can be made on braid3dmin's marudai, and
// only a disk's or a sinnet's moves can be saved as a page of them.
for (const asked of ["focus", "pointerdown"]) {
  $("save").addEventListener(asked, () => {
    $("save-b3d").hidden = !lastResult?.disk;
    // A lace machine's card, as the cardboards to cut.
    $("save-planform").hidden = !lastResult?.planform;
    $("save-planform-print").hidden = !lastResult?.planform_print;
    $("save-planform-diagonal").hidden = !lastResult?.planform_diagonal;
    $("save-moves").hidden = !lastResult?.moves_page;
  });
}

// The cardboards of a lace machine's card, saved from Save… or from their tab:
// as an SVG to cut, or as A4 pages to print, flat or on the diagonal.
function savePlanform(what) {
  if (what === "planform") {
    if (!lastResult?.planform) return;
    const blob = new Blob([lastResult.planform], { type: "image/svg+xml" });
    download(fileName("svg"), URL.createObjectURL(blob));
    return;
  }
  const html = what === "planform-print" ? lastResult?.planform_print : lastResult?.planform_diagonal;
  if (!html) return;
  download(fileName("html"), URL.createObjectURL(new Blob([html], { type: "text/html" })));
}
for (const [id, what] of [
  ["cards-save-svg", "planform"],
  ["cards-save-print", "planform-print"],
  ["cards-save-diagonal", "planform-diagonal"],
]) {
  $(id).addEventListener("click", () => savePlanform(what));
}

// The moves page, opened to read or print: from the button by Braid, and
// saved from Save… too.
$("moves").addEventListener("click", () => {
  if (!lastResult?.moves_page) return;
  const page = new Blob([lastResult.moves_page], { type: "text/html" });
  window.open(URL.createObjectURL(page), "_blank");
});

$("save").addEventListener("change", (event) => {
  const what = event.target.value;
  event.target.value = "";
  if (!lastResult || !braid) return;
  if (what === "b3d") {
    if (!lastResult.disk) return;
    const name = fileName("b3d");
    const status = $("status");
    status.textContent = "Making it on the marudai, for Braid 3D…";
    b3dOf(lastResult).then(
      (text) => {
        download(name, URL.createObjectURL(new Blob([text], { type: "text/plain" })));
        status.textContent = `Saved for Braid 3D: ${name}`;
      },
      (error) => {
        status.textContent = `Not saved for Braid 3D: ${error.message}`;
      },
    );
    return;
  }
  if (what.startsWith("planform")) {
    savePlanform(what);
    return;
  }
  if (what === "moves") {
    if (!lastResult.moves_page) return;
    const blob = new Blob([lastResult.moves_page], { type: "text/html" });
    download(fileName("html"), URL.createObjectURL(blob));
    return;
  }
  if (what === "png") {
    download(fileName("png"), renderer.domElement.toDataURL("image/png"));
    return;
  }
  if (what === "json") {
    const blob = new Blob([JSON.stringify(lastResult)], { type: "application/json" });
    download(fileName("json"), URL.createObjectURL(blob));
    return;
  }
  // The whole braid as solid tubes, as made, in the braid's own units.
  const solid = new THREE.Group();
  for (const yarn of braid.yarns) {
    const tube = new THREE.Mesh(yarn.tube.geometry.clone(), yarn.tube.material);
    tube.geometry.setDrawRange(0, Infinity);
    tube.name = yarn.tube.name;
    solid.add(tube);
  }
  for (const child of braid.group.children) {
    if (child.userData.core) solid.add(child.clone());
  }
  solid.updateMatrixWorld(true);
  if (what === "stl") {
    const data = new STLExporter().parse(solid, { binary: true });
    download(fileName("stl"), URL.createObjectURL(new Blob([data])));
  } else if (what === "obj") {
    const text = new OBJExporter().parse(solid);
    download(fileName("obj"), URL.createObjectURL(new Blob([text])));
  }
  solid.traverse((child) => {
    if (child.isMesh && !child.userData.core) child.geometry.dispose();
  });
});

function frame(now) {
  if (growing && braid) {
    const most = Number($("made").max);
    const value = Math.min(most, ((now - growFrom) / GROW_MS) * most);
    $("made").value = value;
    made(value);
    if (value >= most) {
      growing = false;
      $("grow").textContent = "▶ Grow";
    }
  }
  // Drawn while the view moves, spins or grows, or something changed.
  const moved = controls.update();
  if (moved || growing || controls.autoRotate || awake(now)) renderer.render(scene, camera);
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// For tests, and for the front page's pictures: what the page holds, and
// the braid alone, framed close.
window.braidStudio = {
  portrait,
  get result() {
    return lastResult;
  },
  get drawn() {
    return braid ? braid.yarns.length : 0;
  },
  // Settled as beads: whether they are drawn, with the braid.
  beadsShown: () => beadsOn() && braid.beads.group.visible,
  // Made on a marudai, a moment of its making shown: whether its beads are.
  frameBeadsShown: () => Boolean(braid?.frame?.children.some((child) => child.userData.beads)),
};
