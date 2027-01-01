// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The 3D view: the braid, as laid and as it settles, its making replayed
// by Grow, and the camera.

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { onChosen, paint } from "./colours.js?v=fe4ccf3a13";
import { wholeFrame } from "./frames.js?v=fe4ccf3a13";
import { describe } from "./info.js?v=fe4ccf3a13";
import { drawSection, drawTop } from "./insets.js?v=fe4ccf3a13";
import { $ } from "./page.js?v=fe4ccf3a13";
import { pending } from "./workers.js?v=fe4ccf3a13";

export let lastResult = null;

const viewer = $("viewer");
export const renderer = new THREE.WebGLRenderer({
  antialias: true,
  preserveDrawingBuffer: true,
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
viewer.append(renderer.domElement);

export const scene = new THREE.Scene();
export const camera = new THREE.PerspectiveCamera(35, 1, 0.01, 1000);
camera.up.set(0, 0, 1);
export const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.autoRotateSpeed = 1.5;

scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.6));
const key = new THREE.DirectionalLight(0xffffff, 1.6);
key.position.set(4, -6, 8);
scene.add(key);
const fill = new THREE.DirectionalLight(0xffffff, 0.5);
fill.position.set(-6, 4, -2);
scene.add(fill);

// The slider goes through the making a sub-step at a time: so many
// positions a step of whatever made the braid — a machine's step, a disk's
// move — and at least so many in all, for a braid made in a step or two.
export const SUBSTEPS = 8;
const LEAST_POSITIONS = 1000;
// What a step of it is called, by what made it (its timeline's kind).
const STEP_NAMES = { machine: "Step", disk: "Move" };

// Where the slider is, as a step and a sub-step of whatever made the braid.
function showMade(fraction) {
  const name = STEP_NAMES[braid.timeline?.kind];
  const [first, last] = braid.span;
  const at = first + fraction * (last - first);
  let whole = Math.floor(at);
  let sub = Math.round((at - whole) * SUBSTEPS);
  if (sub === SUBSTEPS) [whole, sub] = [whole + 1, 0];
  $("made-at").textContent = !name ? "" : sub ? `${name} ${whole} · ${sub}/${SUBSTEPS}` : `${name} ${whole}`;
}

// Drawn only while something may have changed: for a while after anything
// is done to the view (wake), and while it spins or grows (controls.js).
// Idle, a braid of many yarns costs nothing to show, and the page stays
// quick to answer a click.
const AWAKE_MS = 1500;
let awakeUntil = 0;
export function wake() {
  awakeUntil = performance.now() + AWAKE_MS;
}
export function awake(now) {
  return now < awakeUntil;
}
controls.addEventListener("change", wake);

function stageColor() {
  return getComputedStyle(document.documentElement)
    .getPropertyValue("--stage")
    .trim();
}
scene.background = new THREE.Color(stageColor());
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  scene.background = new THREE.Color(stageColor());
  wake();
});

function resize() {
  const { clientWidth: width, clientHeight: height } = viewer;
  if (!width || !height) return;
  renderer.setSize(width, height, false);
  renderer.domElement.style.width = width + "px";
  renderer.domElement.style.height = height + "px";
  camera.aspect = width / height;
  clearOfInsets();
  wake();
}
new ResizeObserver(() => {
  resize();
  if (braid) drawTop(currentTime());
  drawSection(lastResult);
}).observe(viewer);

// The cross-section and the view from above lie one above the other over
// the view's right: the braid is drawn in the middle of what they leave
// free, not behind them.  Side by side over its top, on a narrow screen,
// they leave it be.
const insets = document.querySelector(".insets");
function insetsCover() {
  const shown = [...insets.children].some((inset) => !inset.hidden);
  if (!shown || getComputedStyle(insets).flexDirection !== "column") return 0;
  return viewer.getBoundingClientRect().right - insets.getBoundingClientRect().left;
}

function clearOfInsets() {
  const { clientWidth: width, clientHeight: height } = viewer;
  if (!width || !height) return;
  const cover = Math.min(insetsCover(), width / 2);
  if (cover > 0) camera.setViewOffset(width, height, cover / 2, 0, width, height);
  else camera.clearViewOffset();
  camera.updateProjectionMatrix();
}
new ResizeObserver(clearOfInsets).observe(insets);

function currentTime() {
  const [first, last] = braid.span;
  return first + (Number($("made").value) / Number($("made").max)) * (last - first);
}
resize();

// What is drawn: per yarn its tube and its line, each revealed up to how
// much of the braid is made.
export let braid = null;
// How far round the vertical the starting view is turned, per source, so
// the braid's seam — where its numbering round the ring closes, and no
// strand crosses — is away from the viewer.
const VIEW_TURN = { word: Math.PI, kumihimo: Math.PI, sinnet: Math.PI / 2, shape: Math.PI / 2 };

// Where a disk's numbering closes — between its first slot (or space) and
// its last — as an angle seen from above, in the top view's frame.
function seamOf(timeline) {
  if (timeline?.kind !== "disk") return null;
  const named = timeline.slots.filter(([, , name]) => Number.isFinite(Number(name)));
  if (named.length < 2) return null;
  // Numbered from 0 or from 1.
  const first = named.reduce((a, b) => (Number(b[2]) < Number(a[2]) ? b : a));
  const last = named.reduce((a, b) => (Number(b[2]) > Number(a[2]) ? b : a));
  const unit = ([x, y]) => [x / (Math.hypot(x, y) || 1), y / (Math.hypot(x, y) || 1)];
  const [ax, ay] = unit(first);
  const [bx, by] = unit(last);
  return Math.atan2(ay + by, ax + bx);
}

// A disk braid made on a marudai, seen in the top view's frame turned so
// its seam is up, away from the viewer at the bottom: how far to turn the
// 3D braid about the vertical for its carriers to be where the top view
// has them.  Measured where they start: each strand's slot as marudai.js
// takes it, in the 3D view, hanging or not, against where the top view has
// it.  The braid turning as it is made turns both alike.
function alignment() {
  const view = braid.timeline;
  const program = braid.program;
  const sense = program.clockwise ? -1 : 1;
  let sx = 0;
  let sy = 0;
  program.start.forEach((slot, k) => {
    const angle = (sense * 2 * Math.PI * (slot - 1)) / program.n_slots;
    // The page has the braid turned over (y the other way); hanging turns
    // it back.
    const seen = braid.stand.rotation.x ? angle : -angle;
    const [tx, ty] = view.strands[k][0];
    const d = seen - Math.atan2(ty, tx);
    sx += Math.cos(d);
    sy += Math.sin(d);
  });
  return braid.topTurn - Math.atan2(sy, sx);
}

// Whether braids hang from their fell, as from a kumihimo disk or a marudai,
// or rise from it, as from a braiding machine: braids made on a marudai —
// disk braids and words — hang unless asked otherwise, machines' rise.
export const hangs = { disk: true, other: false };

function dispose(object) {
  object.traverse((child) => {
    child.geometry?.dispose();
    child.material?.dispose();
  });
}

export let shownLaid = null;

export function show(result, seconds, keepView = false) {
  wake();
  // One place decides what colour a strand is.
  paint(result);
  shownLaid = seconds === null ? pending : null;
  if (braid) {
    scene.remove(braid.turner);
    dispose(braid.turner);
  }
  lastResult = result;
  const group = new THREE.Group();
  const yarns = [];
  const radius = result.yarn_diameter / 2;
  const times = result.times || result.strands[0].points.map((_, i) => i);
  result.strands.forEach((strand, k) => {
    let laid = strand.points;
    // Made on a marudai: the yarn goes on, one tube, out of the braid at
    // the fell to its carrier over the mirror.
    const tail = result.marudai?.tails[k];
    if (tail) {
      const fell = laid[laid.length - 1][2];
      laid = [...laid, ...tail.filter(([, , z]) => z < fell)];
    }
    const points = laid.map(([x, y, z]) => new THREE.Vector3(x, y, z));
    const pointTimes = points.length > times.length ? [...times, ...Array(points.length - times.length).fill(times[times.length - 1])] : times;
    const curve = new THREE.CatmullRomCurve3(points, false, "centripetal");
    const segments = Math.min(Math.max(points.length * 3, 64), 4000);
    const radial = 10;
    // When each tube segment was laid: tubes are cut evenly along their
    // length, which is not evenly along the points.
    const segmentTimes = new Float64Array(segments + 1);
    for (let i = 0; i <= segments; i++) {
      const along = curve.getUtoTmapping(i / segments) * (points.length - 1);
      segmentTimes[i] = sample(pointTimes, along);
    }
    const geometry = new THREE.TubeGeometry(curve, segments, radius, radial, false);
    if (strand.normals && result.yarn_width) {
      flatten(geometry, curve, strand.normals, radius, result.yarn_width / 2);
    }
    const tube = new THREE.Mesh(
      geometry,
      new THREE.MeshStandardMaterial({
        color: strand.colour,
        roughness: 0.55,
        metalness: 0.05,
        wireframe: $("wireframe").checked,
      }),
    );
    tube.name = strand.name;
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(curve.getSpacedPoints(segments)),
      new THREE.LineBasicMaterial({ color: strand.colour }),
    );
    group.add(tube, line);
    yarns.push({ tube, line, segments, radial, segmentTimes });
  });
  for (const core of result.cores || []) {
    const from = new THREE.Vector3(...core.from);
    const to = new THREE.Vector3(...core.to);
    const length = from.distanceTo(to);
    const mesh = new THREE.Mesh(
      new THREE.CylinderGeometry(core.diameter / 2, core.diameter / 2, length, 16),
      new THREE.MeshStandardMaterial({ color: 0x77736c, roughness: 0.8 }),
    );
    mesh.position.copy(from.clone().add(to).multiplyScalar(0.5));
    mesh.quaternion.setFromUnitVectors(
      new THREE.Vector3(0, 1, 0),
      to.clone().sub(from).normalize(),
    );
    mesh.userData.core = true;
    group.add(mesh);
  }
  // Made on a marudai: the mirror the yarns lie over, seen through.
  const tails = [];
  if (result.marudai) {
    const mirror = mirrorMesh(result.marudai.disk);
    mirror.userData.whole = true;
    group.add(mirror);
  }
  // The braid in the disk's turn, then turned rising from its fell or hanging
  // from it: a half turn about a level axis, so it is still the same braid,
  // not its mirror image.
  const stand = new THREE.Group();
  const turner = new THREE.Group();
  stand.add(group);
  turner.add(stand);
  scene.add(turner);
  const timeline = result.timeline;
  // Made on a marudai — a disk braid, or a word rolled onto one — or not.
  const kind = result.disk ? "disk" : "other";
  $("hanging").checked = hangs[kind];
  const clock = timeline
    ? timeline.clock
    : { source: [times[0], times[times.length - 1]], braid: [times[0], times[times.length - 1]] };
  const span = timeline
    ? [timeline.times[0], timeline.times[timeline.times.length - 1]]
    : [clock.source[0], clock.source[clock.source.length - 1]];
  braid = {
    group,
    stand,
    turner,
    kind,
    yarns,
    tails,
    radius,
    frames: result.marudai?.frames,
    base: result.marudai?.base,
    source: $("source").value,
    disk: result.marudai?.disk,
    steps: result.disk?.steps.length || 1,
    frame: null,
    times,
    heights: result.strands[0].points.map((p) => p[2]),
    clock,
    span,
    timeline,
    colours: result.strands.map((strand) => strand.colour),
    box: null,
  };
  stand.rotation.x = hangs[kind] ? Math.PI : 0;
  // A disk's top view turned so its seam is away from the viewer, and the
  // braid made on a marudai turned to match it.
  const seam = seamOf(timeline);
  braid.topTurn = seam === null ? 0 : Math.PI / 2 - seam;
  braid.program = result.disk;
  const sideways = result.settled === "sideways" || result.settled === "endless";
  braid.aligned = seam !== null && Boolean(result.disk) && !sideways;
  if (braid.aligned) turner.rotation.z = alignment();
  braid.box = new THREE.Box3().setFromObject(turner);
  // The axis its ring word is read round, drawn on request (View › Axis).
  braid.ringCenter = result.info?.ring_center ?? null;
  braid.axis = axisOf(result);
  if (braid.axis) {
    braid.axis.visible = $("showaxis").checked;
    turner.add(braid.axis);
  }
  // Offered only where the braid is read as a ring word, which has one.
  $("axis-check").hidden = !braid.axis;
  // Settled as beads: the beads themselves, to show in place of the braid
  // (Beads), beside it and not moved by Grow, nor framed with it.
  if (result.beads) {
    // A bead's time is its height's, as the tubes' points have it.
    const heights = result.strands[0].points.map((p) => p[2]);
    const up = heights[0] > heights[heights.length - 1];
    const zs = up ? [...heights].reverse() : heights;
    const ts = up ? [...times].reverse() : times;
    braid.beads = beadsShown(result.beads, braid.colours, result.yarn_diameter, (z) => interpolate(zs, ts, z));
    group.add(braid.beads.group);
    stand.add(braid.beads.whole);
    // Made on a marudai: the yarns' beads out over the mirror too, as each
    // moment of the making shows them.
    if (result.marudai) braid.beads.end.add(frameBeads({ yarns: result.marudai.tails.map((t) => t.flat()) }, braid.colours));
  }
  $("beads-check").hidden = !result.beads;
  showTubes($("tubes").checked);
  $("topview").hidden = !timeline || !$("showtop").checked;
  $("section").hidden = !$("showsection").checked;
  drawSection(result);
  // A sub-step at a time through whatever made it.
  $("made").max = String(Math.max(LEAST_POSITIONS, Math.ceil((span[1] - span[0]) * SUBSTEPS)));
  $("made").value = $("made").max;
  made(Number($("made").max));
  if (!keepView) fit();
  describe(result, seconds);
  $("empty").hidden = true;
}

// A marudai's mirror, seen through: a ring from its hole to its edge.
// A flat yarn, as a basket's splint: its tube's every ring made an ellipse,
// ``thick`` across the way ``normals`` give (one per point the curve was
// drawn through) and ``wide`` across that, lying on what it covers.  The
// rings keep their vertices and order, so the tube grows as before.
function flatten(geometry, curve, normals, thick, wide) {
  const position = geometry.attributes.position;
  const normal = geometry.attributes.normal;
  const radial = geometry.parameters.radialSegments;
  const segments = geometry.parameters.tubularSegments;
  const last = normals.length - 1;
  const up = new THREE.Vector3();
  const next = new THREE.Vector3();
  const across = new THREE.Vector3();
  const v = new THREE.Vector3();
  for (let i = 0; i <= segments; i++) {
    const u = i / segments;
    const center = curve.getPointAt(u);
    const tangent = curve.getTangentAt(u);
    const along = curve.getUtoTmapping(u) * last;
    const k = Math.min(Math.floor(along), last - 1);
    up.fromArray(normals[k]).lerp(next.fromArray(normals[k + 1]), along - k);
    // Square to the yarn, however the normals were rounded.
    up.addScaledVector(tangent, -up.dot(tangent)).normalize();
    across.crossVectors(tangent, up);
    for (let j = 0; j <= radial; j++) {
      // As TubeGeometry goes round, so the faces keep facing out.
      const angle = (j / radial) * Math.PI * 2;
      const c = -Math.cos(angle);
      const s = Math.sin(angle);
      const at = i * (radial + 1) + j;
      v.copy(center).addScaledVector(up, c * thick).addScaledVector(across, s * wide);
      position.setXYZ(at, v.x, v.y, v.z);
      v.set(0, 0, 0).addScaledVector(up, c / thick).addScaledVector(across, s / wide).normalize();
      normal.setXYZ(at, v.x, v.y, v.z);
    }
  }
  position.needsUpdate = normal.needsUpdate = true;
  geometry.computeBoundingSphere();
}

function mirrorMesh({ z, radius, hole }) {
  const mirror = new THREE.Mesh(
    new THREE.RingGeometry(hole, radius, 128),
    new THREE.MeshStandardMaterial({
      color: 0xc9bfae,
      roughness: 0.4,
      transparent: true,
      opacity: 0.28,
      side: THREE.DoubleSide,
      depthWrite: false,
    }),
  );
  mirror.position.z = z;
  return mirror;
}

// A moment in the making on a marudai, in place of the braid as made:
// every yarn whole, from the start of the braid out over the mirror to its
// bobbin, one tube each, and the mirror.
export function showFrame(frame, disk, colors) {
  wake();
  if (!braid) return;
  clearFrame();
  const shown = new THREE.Group();
  const tubes = $("tubes").checked;
  frame.yarns.forEach((flat, i) => {
    const points = [];
    for (let k = 0; k < flat.length; k += 3) points.push(new THREE.Vector3(flat[k], flat[k + 1], flat[k + 2]));
    if (points.length < 2) return;
    const curve = new THREE.CatmullRomCurve3(points, false, "centripetal");
    const segments = Math.min(Math.max(points.length * 2, 32), 1500);
    shown.add(
      tubes
        ? new THREE.Mesh(
            new THREE.TubeGeometry(curve, segments, braid.radius, 8, false),
            new THREE.MeshStandardMaterial({
              color: colors[i],
              roughness: 0.55,
              metalness: 0.05,
              wireframe: $("wireframe").checked,
            }),
          )
        : new THREE.Line(
            new THREE.BufferGeometry().setFromPoints(curve.getSpacedPoints(segments)),
            new THREE.LineBasicMaterial({ color: colors[i] }),
          ),
    );
  });
  // Beads asked for: this moment's own, every yarn's, as thick as the yarn.
  if (beadsOn()) shown.add(frameBeads(frame, colors));
  if (disk) shown.add(mirrorMesh(disk));
  for (const child of braid.group.children) child.visible = false;
  braid.group.add(shown);
  braid.frame = shown;
  braid.group.position.z = 0;
  // The braid's own turning is in the moment already.
  braid.turner.rotation.z = braid.aligned ? alignment() : 0;
}

// A moment's beads, one sphere drawn as many times as there are beads,
// each yarn's in its colour.
function frameBeads(frame, colors) {
  const count = frame.yarns.reduce((sum, flat) => sum + flat.length / 3, 0);
  const beads = new THREE.InstancedMesh(
    new THREE.SphereGeometry(BEAD * braid.radius, 12, 8),
    new THREE.MeshStandardMaterial({ roughness: 0.6 }),
    Math.max(1, count),
  );
  const at = new THREE.Matrix4();
  let n = 0;
  frame.yarns.forEach((flat, i) => {
    const color = new THREE.Color(colors[i]);
    for (let k = 0; k < flat.length; k += 3) {
      beads.setMatrixAt(n, at.makeTranslation(flat[k], flat[k + 1], flat[k + 2]));
      beads.setColorAt(n, color);
      n++;
    }
  });
  beads.count = n;
  beads.userData.beads = true;
  return beads;
}

function clearFrame() {
  wake();
  if (!braid?.frame) return;
  braid.group.remove(braid.frame);
  dispose(braid.frame);
  braid.frame = null;
}

export function showTubes(tubes) {
  wake();
  if (!braid) return;
  for (const yarn of [...braid.yarns, ...braid.tails]) {
    yarn.tube.visible = tubes;
    yarn.line.visible = !tubes;
  }
  made(Number($("made").value));
}

// The tubes drawn as wireframes, or solid: wireframes let the beads be
// seen inside them.
export function showWireframe(wireframe) {
  wake();
  if (!braid) return;
  for (const yarn of [...braid.yarns, ...braid.tails]) yarn.tube.material.wireframe = wireframe;
  braid.frame?.traverse((child) => {
    if (child.isMesh && !child.userData.beads) child.material.wireframe = wireframe;
  });
}

// How far the axis runs past the braid's ends, of its length.
const AXIS_OVERSHOOT = 0.1;
// The axis's dash and gap, in yarn diameters, and its colour.
const AXIS_DASH = 4;
const AXIS_GAP = 2;
const AXIS_COLOR = 0xe0457b;

// The axis a ring word is read round: the line along the braid's length
// through the point braidpy looks out from (info.ring_center), where it is
// fixed, not fitted to the strands, which lean as the braid is pulled.
function axisOf(result) {
  const center = result.info?.ring_center;
  if (!center) return null;
  const zs = result.strands.flatMap((strand) => strand.points.map((p) => p[2]));
  const low = Math.min(...zs);
  const high = Math.max(...zs);
  const over = (high - low) * AXIS_OVERSHOOT;
  const geometry = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(center[0], center[1], low - over),
    new THREE.Vector3(center[0], center[1], high + over),
  ]);
  const d = result.yarn_diameter;
  const line = new THREE.Line(
    geometry,
    new THREE.LineDashedMaterial({ color: AXIS_COLOR, dashSize: AXIS_DASH * d, gapSize: AXIS_GAP * d, depthTest: false }),
  );
  line.computeLineDistances();
  // Drawn over the tubes, which would hide it where it runs through them.
  line.renderOrder = 1;
  return line;
}

// The axis shown, or not.
export function showAxis(on) {
  wake();
  if (braid?.axis) braid.axis.visible = on;
}

// Whether the beads are shown, with the braid.
export function beadsOn() {
  return Boolean(braid?.beads) && $("showbeads").checked;
}

// How big a bead is drawn, of a yarn's diameter: as thick as the yarn, as
// the physics has it, so that it fills the tube drawn through it.
const BEAD = 1;
// A carrier drawn as a ball so many yarns across: the deck is hundreds.
const CARRIER = 3;
// A made bead's colour, drawn so much of the way to grey: the braid, as
// against the yarns still settling under it (made by its carriers).
const MADE_GRAY = 0.55;
// The straight runs drawn dashed, a dash and a gap so many yarns long.
const DASH = 2;
const GAP = 1;
// The beads a braid was settled as, as settle.js gives them (onLevels):
// each yarn's, joined up.  Made by its carriers (carriedView), more: the
// made beads greyed, each yarn's straight run dashed down to its carrier,
// the carriers, the deck's gears and the forming ring.
function beadsShown(view, colours, d, timeOf) {
  // What the braid is: its beads, revealed with its tubes as it is made,
  // and moved with them (braid.group).  What only the making has stays
  // put (whole): the deck and the ring always; the beads still settling
  // under the fell, the runs and the carriers, at the end as the making
  // ended, and before, as the moment the slider is at had them.
  const group = new THREE.Group();
  const whole = new THREE.Group();
  const bead = new THREE.SphereGeometry((BEAD * d) / 2, 12, 8);
  const gray = new THREE.Color(0x9a9a9a);
  // Every bead, the braid's, when it was made and where.
  const braidBeads = [];
  const lines = [];
  view.yarns.forEach((flat, k) => {
    const color = new THREE.Color(colours[k]);
    const madeColor = color.clone().lerp(gray, MADE_GRAY);
    const braided = [];
    for (let i = 0; i < flat.length; i += 3) {
      const p = new THREE.Vector3(flat[i], flat[i + 1], flat[i + 2]);
      // Without a made part, every bead is free.
      const free = !view.made || i / 3 >= view.made[k];
      if (p.z >= 0) {
        const time = timeOf(p.z);
        braidBeads.push({ p, time, color: free ? color : madeColor });
        braided.push({ p, time });
      }
    }
    // The yarn joined up through its braid's beads, in the order they were
    // made, to be drawn as far as made.
    braided.sort((a, b) => a.time - b.time);
    const line = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints(braided.map((b) => b.p)),
      new THREE.LineBasicMaterial({ color }),
    );
    lines.push({ line, times: braided.map((b) => b.time) });
    group.add(line);
  });
  // One mesh for every bead of the braid, one sphere drawn many times, in
  // the order they were made: as many drawn as are made.
  braidBeads.sort((a, b) => a.time - b.time);
  const beads = new THREE.InstancedMesh(bead, new THREE.MeshStandardMaterial({ roughness: 0.6 }), Math.max(1, braidBeads.length));
  const at = new THREE.Matrix4();
  braidBeads.forEach(({ p, color }, n) => {
    beads.setMatrixAt(n, at.makeTranslation(p.x, p.y, p.z));
    beads.setColorAt(n, color);
  });
  beads.count = braidBeads.length;
  group.add(beads);
  const around = new THREE.LineBasicMaterial({ color: 0x9a9a9a });
  for (const [x, y, r] of view.gears || []) {
    whole.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(circle(x, y, r, view.deck)), around));
  }
  if (view.ring) {
    const { radius, wire } = view.ring;
    whole.add(
      new THREE.Mesh(
        new THREE.TorusGeometry(radius, wire, 12, 96),
        new THREE.MeshStandardMaterial({ color: 0xb8b8b8, roughness: 0.4, transparent: true, opacity: 0.5 }),
      ),
    );
  }
  // The end of the making, under the fell.
  const end = makingAt(view, colours, d, true);
  whole.add(end);
  return { group, whole, end, beads, lines, times: braidBeads.map((b) => b.time), moments: view.moments, d };
}

// The making by carriers at a moment, as settle.js's carriedMoment gives
// it: the beads, the made ones greyed, each yarn joined up; each yarn's
// straight run dashed down to its carrier; the carriers.  Only the beads
// under the fell, ``under``, where the braid's are drawn as well.
function makingAt(view, colours, d, under = false) {
  const group = new THREE.Group();
  const gray = new THREE.Color(0x9a9a9a);
  const shown = [];
  view.yarns.forEach((flat, k) => {
    const color = new THREE.Color(colours[k]);
    const madeColor = color.clone().lerp(gray, MADE_GRAY);
    const points = [];
    for (let i = 0; i < flat.length; i += 3) {
      const p = new THREE.Vector3(flat[i], flat[i + 1], flat[i + 2]);
      points.push(p);
      if (!under || p.z < 0) {
        const free = !view.made || i / 3 >= view.made[k];
        shown.push({ p, color: free ? color : madeColor });
      }
    }
    const joined = under ? points.filter((p) => p.z < 0) : points;
    if (joined.length) {
      group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(joined), new THREE.LineBasicMaterial({ color })));
    }
    if (!view.eyes || !points.length) return;
    const eye = new THREE.Vector3(...view.eyes[k]);
    const run = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([points[points.length - 1], eye]),
      new THREE.LineDashedMaterial({ color, dashSize: DASH * d, gapSize: GAP * d }),
    );
    run.computeLineDistances();
    const carrier = new THREE.Mesh(
      new THREE.SphereGeometry((CARRIER * d) / 2, 12, 8),
      new THREE.MeshStandardMaterial({ color, roughness: 0.5 }),
    );
    carrier.position.copy(eye);
    group.add(run, carrier);
  });
  if (shown.length) {
    const beads = new THREE.InstancedMesh(
      new THREE.SphereGeometry((BEAD * d) / 2, 12, 8),
      new THREE.MeshStandardMaterial({ roughness: 0.6 }),
      shown.length,
    );
    const at = new THREE.Matrix4();
    shown.forEach(({ p, color }, n) => {
      beads.setMatrixAt(n, at.makeTranslation(p.x, p.y, p.z));
      beads.setColorAt(n, color);
    });
    group.add(beads);
  }
  return group;
}

// The moment of a making by carriers the slider is at, drawn in place of
// the end's: its beads, runs and carriers; none, at the end.
function showMoment(now, atEnd) {
  const kept = braid.beads.moments;
  let index = null;
  if (kept?.length && !atEnd) {
    index = Math.max(0, countUpTo(kept.map((m) => m.step), now) - 1);
  }
  if (braid.beads.momentIndex === index) return;
  if (braid.beads.moment) {
    braid.beads.whole.remove(braid.beads.moment);
    dispose(braid.beads.moment);
    braid.beads.moment = null;
  }
  braid.beads.momentIndex = index;
  if (index === null) return;
  braid.beads.moment = makingAt(kept[index], braid.colours, braid.beads.d);
  braid.beads.whole.add(braid.beads.moment);
}

// Points a gear's rim is drawn through.
const GEAR_POINTS = 64;

// A gear's rim on the deck, as points round it.
function circle(x, y, r, z) {
  const points = [];
  for (let i = 0; i < GEAR_POINTS; i++) {
    const a = (2 * Math.PI * i) / GEAR_POINTS;
    points.push(new THREE.Vector3(x + r * Math.cos(a), y + r * Math.sin(a), z));
  }
  return points;
}

// Show the braid as it was ``value`` thousandths of the way through its
// making, by the clock of whatever made it: the oldest rows first, carried
// up by the take-off, the newest at the fell.  The top view shows what made
// it, at that same instant.
export function made(value) {
  if (!braid) return;
  wake();
  const fraction = value / Number($("made").max);
  showMade(fraction);
  const [first, last] = braid.span;
  // Made on a marudai: the making itself, move by move, until it is made.
  const frames = braid.frames;
  if (frames?.length && fraction < 0.999) {
    const frame = frames[Math.min(frames.length - 1, Math.floor(fraction * frames.length))];
    showFrame(wholeFrame(frame, braid.base), braid.disk, braid.colours);
    topAtFrame(frame);
    return;
  }
  clearFrame();
  const tubesShown = $("tubes").checked;
  for (const yarn of braid.yarns) {
    yarn.tube.visible = tubesShown;
    yarn.line.visible = !tubesShown;
  }
  const now = first + fraction * (last - first);
  const laid = interpolate(braid.clock.source, braid.clock.braid, now);
  for (const yarn of braid.yarns) {
    const shown = Math.max(1, countUpTo(yarn.segmentTimes, laid + 1e-9) - 1);
    yarn.tube.geometry.setDrawRange(0, shown * yarn.radial * 6);
    yarn.line.geometry.setDrawRange(0, shown + 1);
  }
  // The beads, made as far as the tubes, by the same clock; made by
  // carriers, the moment of the making itself, the ring and the deck.
  if (braid.beads) {
    const beads = beadsOn();
    const atEnd = fraction > 0.999;
    if (beads) showMoment(now, atEnd);
    const moment = Boolean(braid.beads.moment);
    braid.beads.group.visible = beads && !moment;
    braid.beads.whole.visible = beads && (atEnd || moment || !braid.beads.moments);
    braid.beads.end.visible = atEnd;
    braid.beads.beads.count = countUpTo(braid.beads.times, laid + 1e-9);
    for (const { line, times } of braid.beads.lines) {
      line.geometry.setDrawRange(0, countUpTo(times, laid + 1e-9));
    }
  }
  const heights = braid.heights;
  const newest = interpolate(braid.times, heights, laid);
  braid.group.position.z = heights[heights.length - 1] - newest;
  // A disk's braid hangs from it and turns with it.
  const timeline = braid.timeline;
  braid.turner.rotation.z = braid.aligned
    ? alignment()
    : timeline?.turn
      ? interpolate(timeline.times, timeline.turn, now)
      : 0;
  // The cores, and a marudai's tails and mirror, once the braid is made.
  const tubes = $("tubes").checked;
  for (const child of braid.group.children) {
    if (child.userData.core) child.visible = fraction > 0.999;
    if (child.userData.whole) {
      const kind = child.isMesh && child.geometry.type === "TubeGeometry" ? tubes : child.isLine ? !tubes : true;
      child.visible = fraction > 0.999 && kind;
    }
  }
  drawTop(now);
}

// The top view at a moment of the making on a marudai: during a move, the
// yarns it has carried so far already where it takes them, the others still
// where they were.
export function topAtFrame(frame) {
  const [first, last] = braid.span;
  const at = (k) => first + Math.max(0, Math.min(1, k / braid.steps)) * (last - first);
  const moved = frame.moved && new Set(frame.moved);
  drawTop(at(frame.step + 1), moved && { before: at(frame.step), moved });
}

// ``ys`` at ``x``, between the samples ``xs`` (ascending), held at the ends.
function interpolate(xs, ys, x) {
  const n = xs.length;
  if (x <= xs[0]) return ys[0];
  if (x >= xs[n - 1]) return ys[n - 1];
  let low = 0;
  let high = n - 1;
  while (high - low > 1) {
    const middle = (low + high) >> 1;
    if (xs[middle] <= x) low = middle;
    else high = middle;
  }
  const span = xs[high] - xs[low];
  const t = span > 0 ? (x - xs[low]) / span : 0;
  return ys[low] + t * (ys[high] - ys[low]);
}

// ``values`` at a fractional index.
function sample(values, at) {
  const low = Math.floor(at);
  const high = Math.min(low + 1, values.length - 1);
  return values[low] + (at - low) * (values[high] - values[low]);
}

// How many of the ascending ``values`` are at most ``limit``.
function countUpTo(values, limit) {
  let low = 0;
  let high = values.length;
  while (low < high) {
    const middle = (low + high) >> 1;
    if (values[middle] <= limit) low = middle + 1;
    else high = middle;
  }
  return low;
}

export function fit(close = false, frame = null) {
  wake();
  if (!braid) return;
  const box = frame ?? braid.box;
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const height = size.z;
  const across = Math.max(size.x, size.y);
  const fov = THREE.MathUtils.degToRad(camera.fov);
  const tall = height / 2 / Math.tan(fov / 2);
  // Wide enough for what the insets leave free; close, for a picture, the
  // whole view.
  const free = close ? 1 : Math.max(0.5, 1 - Math.min(insetsCover(), viewer.clientWidth / 2) / viewer.clientWidth);
  const wide = across / 2 / Math.tan(fov / 2) / Math.max(camera.aspect * free, 0.3);
  // Close, the whole braid in view from any side: its bounding sphere,
  // within the narrower of the view's two angles.
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const narrowest = Math.min(fov, 2 * Math.atan(Math.tan(fov / 2) * camera.aspect));
  const distance = close
    ? (PORTRAIT_MARGIN * sphere.radius) / Math.sin(narrowest / 2)
    : 1.25 * Math.max(tall, wide, across * 2);
  // Seen from the side the strands' seam is not: a disk braid made on a
  // marudai from the top view's bottom, as it is turned; others turned
  // about the vertical as each kind of braid needs it.
  const direction = braid.aligned
    ? new THREE.Vector3(0.2, -1, 0.3).normalize()
    : new THREE.Vector3(1, -0.45, 0.25)
        .normalize()
        .applyAxisAngle(new THREE.Vector3(0, 0, 1), VIEW_TURN[braid.source] ?? 0);
  camera.position.copy(center).addScaledVector(direction, distance);
  camera.near = distance / 100;
  camera.far = distance * 100;
  camera.updateProjectionMatrix();
  controls.target.copy(center);
  controls.update();
}

// How much room a picture leaves round the braid: a twentieth.
const PORTRAIT_MARGIN = 1.05;

// The braid alone, framed close, for its picture on the front page
// (web/snapshots.py): without the yarns going on from the fell to their
// bobbins, nor the marudai's mirror.
export function portrait() {
  if (!lastResult) return;
  const { marudai, ...alone } = lastResult;
  void marudai;
  show(alone, null, true);
  fit(true, middle());
}

// How much of the braid's length a picture frames, about its middle: its
// ends are not yet the braid it settles into — at the fell it is still
// being made, and at the oldest end it is drawn in to where it was held.
const PORTRAIT_MIDDLE = 0.6;

// What of the braid lies in the middle of its length, for a picture.
function middle() {
  const whole = braid.box;
  const cut = ((1 - PORTRAIT_MIDDLE) / 2) * (whole.max.z - whole.min.z);
  const low = whole.min.z + cut;
  const high = whole.max.z - cut;
  const box = new THREE.Box3();
  const point = new THREE.Vector3();
  for (const yarn of braid.yarns) {
    yarn.tube.updateMatrixWorld(true);
    const at = yarn.tube.geometry.attributes.position;
    for (let i = 0; i < at.count; i++) {
      point.fromBufferAttribute(at, i).applyMatrix4(yarn.tube.matrixWorld);
      if (point.z >= low && point.z <= high) box.expandByPoint(point);
    }
  }
  return box.isEmpty() ? whole : box;
}

// Choosing a colour does not remake the braid: the strands are the ones that
// were made, and only what they are painted with changes.
onChosen(() => {
  if (lastResult) show(lastResult, null, true);
});
