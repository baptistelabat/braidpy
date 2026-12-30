// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The front page: every braid the studio offers as it comes, in a table to
// filter by what the braid is.  braidpy says it all when the site is built
// (braids.json, braidpy.apps.web.braids); this only shows it.  Each braid opens
// in the studio (make.html), made with the site, so shown at once.

import "./elsewhere.js?v=1a5ecd951d";
import { tr } from "./i18n.js?v=1a5ecd951d";

const $ = (id) => document.getElementById(id);

// What each kind of link is called beside it.
const KIND = { book: "Book", article: "Article", video: "Video", page: "Page", post: "Post" };

// Each braid's picture, settled, taken when the site was built
// (web/snapshots.py); a braid without one shows none.
const picture = (key) => `snapshots/${key}.webp`;

const loading = (name, fallback) =>
  fetch(name, { cache: "no-cache" })
    .then((response) =>
      response.ok || !fallback ? response : fetch(fallback, { cache: "no-cache" })
    )
    .then((response) => (response.ok ? response.json() : null))
    .catch(() => null);

const [braids, catalog] = await Promise.all([
  loading("braids.json"),
  loading("catalog.json", "catalogue.json"),
]);
const rows = (braids ?? []).map((braid) => ({ ...braid, n_loops: braid.loops?.length }));

// The sources, by the names the studio gives them.
const sourceName = (source) => catalog?.[source]?.title ?? source;
for (const source of [...new Set(rows.map((row) => row.source))]) {
  $("source").append(new Option(sourceName(source), source));
}

function element(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null && child !== undefined));
  return node;
}

const dash = () => element("span", { className: "muted", title: "Not known yet" }, "—");

function studio(spec) {
  return "make.html#" + new URLSearchParams(Object.entries(spec).map(([k, v]) => [k, String(v)]));
}

// The loops' sizes, largest first, a size repeated written once with how
// many there are: 2 · 1×2.
function loopSizes(loops) {
  const counts = new Map();
  for (const size of loops) counts.set(size, (counts.get(size) ?? 0) + 1);
  return [...counts].map(([size, count]) => (count > 1 ? `${size}×${count}` : `${size}`)).join(" · ");
}

// A picture that grows: at its native size beside the pointer while it is over
// (where there is a pointer to hover with), and in a window of its own when it
// is clicked, until closed.  The picture is taken twice the size it is shown
// (web/snapshots.py), so the first is sharp.
const HOVER_GAP_PX = 12;
const ENLARGED = 2.5;

let hovered = null;
function hoverZoom(image, name) {
  hovered?.remove();
  const [wide, high] = [image.naturalWidth, image.naturalHeight];
  const big = element(
    "figure",
    { className: "zoom-hover" },
    element("img", { src: image.src, alt: "", width: wide, height: high }),
    element("figcaption", {}, name ?? ""),
  );
  big.style.width = `${wide}px`;
  document.body.append(big);
  const box = image.getBoundingClientRect();
  const tall = big.offsetHeight;
  const room = window.innerWidth - box.right;
  const left = room > wide + 2 * HOVER_GAP_PX ? box.right + HOVER_GAP_PX : box.left - wide - HOVER_GAP_PX;
  big.style.left = `${Math.max(HOVER_GAP_PX, left)}px`;
  const centered = box.top - (tall - box.height) / 2;
  big.style.top = `${Math.min(Math.max(HOVER_GAP_PX, centered), window.innerHeight - tall - HOVER_GAP_PX)}px`;
  hovered = big;
}
const unhover = () => {
  hovered?.remove();
  hovered = null;
};

// The picture enlarged over the page: closed by its button, Escape, or a
// click outside it, the focus going back to where it was.
function enlarge(image, name) {
  unhover();
  const before = document.activeElement;
  const close = element("button", { className: "zoom-close", type: "button", ariaLabel: tr("Close") }, "×");
  const big = element("img", { src: image.src, alt: name ?? "" });
  const figure = element("figure", {}, big, element("figcaption", {}, name ?? ""));
  const shut = () => {
    window.removeEventListener("keydown", keys, true);
    overlay.remove();
    before?.focus?.();
  };
  const keys = (event) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      shut();
    }
  };
  const overlay = element("div", { className: "zoom-overlay", role: "dialog", ariaModal: "true", ariaLabel: name }, figure, close);
  overlay.addEventListener("click", (event) => {
    if (event.target !== big) shut();
  });
  window.addEventListener("keydown", keys, true);
  document.body.append(overlay);
  big.style.width = `${image.width * ENLARGED}px`;
  close.focus();
}

function zoomable(image, name) {
  const frame = element("span", { className: "zoomable", tabIndex: 0, role: "button", ariaLabel: name }, image);
  // A braid without a picture shows none, and has nothing to enlarge.
  image.addEventListener("error", () => {
    unhover();
    frame.replaceWith(element("span", { className: "no-picture" }));
  });
  frame.addEventListener("click", () => enlarge(image, name));
  frame.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      enlarge(image, name);
    }
  });
  if (window.matchMedia("(hover: hover)").matches) {
    frame.addEventListener("mouseenter", () => image.complete && image.naturalWidth && hoverZoom(image, name));
    frame.addEventListener("mouseleave", unhover);
  }
  return frame;
}

function row(braid) {
  const open = studio(braid.spec);
  const image = element("img", {
    src: picture(braid.key),
    alt: "",
    loading: "lazy",
    width: 96,
    height: 128,
  });
  const links = braid.links.length
    ? element(
        "ul",
        { className: "links" },
        ...braid.links.map((link) =>
          element(
            "li",
            {},
            element("span", { className: `kind kind-${link.kind}` }, KIND[link.kind] ?? link.kind),
            " ",
            // A book's or a page's own title, in its own language.
            link.url
              ? element("a", { href: link.url, rel: "noopener", target: "_blank", translate: false }, link.title)
              : element("span", { translate: false }, link.title),
          ),
        ),
      )
    : dash();
  const loops = braid.loops
    ? element(
        "span",
        { title: braid.loops.length === braid.n_strands ? "A loop per strand: pure" : "" },
        loopSizes(braid.loops),
      )
    : dash();
  const line = element(
    "tr",
    { className: "openable" },
    element("td", { className: "pic" }, zoomable(image, braid.title)),
    element(
      "td",
      {},
      element("a", { href: open, className: "title" }, braid.title),
      element("div", { className: "muted" }, sourceName(braid.source)),
    ),
    element("td", { className: "num" }, braid.n_strands ?? dash()),
    element("td", { className: "num" }, loops),
    element("td", { className: "num" }, braid.writhe ?? dash()),
    element(
      "td",
      { className: "same" },
      // Each name a text of its own, to be shown in the site's language.
      ...(braid.same?.length ? braid.same.flatMap((name, i) => (i ? ["; ", name] : [name])) : [dash()]),
    ),
    element("td", {}, links),
  );
  // The whole line opens the braid, as its title does; a link inside it, the
  // picture and a selection of its text keep their own meaning.
  line.addEventListener("click", (event) => {
    if (event.defaultPrevented || event.target.closest("a, button, .zoomable")) return;
    if (window.getSelection()?.toString()) return;
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.button) window.open(open, "_blank", "noopener");
    else location.href = open;
  });
  return line;
}

const number = (id) => {
  const value = $(id).value.trim();
  return value === "" ? null : Number(value);
};

// A braid the filter asks a figure of, and that has none, is left out.
function within(value, low, high) {
  if (low === null && high === null) return true;
  if (value === undefined || value === null) return false;
  return (low === null || value >= low) && (high === null || value <= high);
}

function kept(braid) {
  const words = $("search").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  // Its names as written and as shown, in the site's language.
  const names = [braid.title, sourceName(braid.source), ...(braid.same ?? [])];
  const text = [...names, ...names.map(tr), ...braid.links.map((l) => l.title)]
    .join(" ")
    .toLowerCase();
  if (!words.every((word) => text.includes(word))) return false;
  if ($("source").value && braid.source !== $("source").value) return false;
  if (!within(braid.n_strands, number("strands_min"), number("strands_max"))) return false;
  if (!within(braid.writhe, number("writhe_min"), number("writhe_max"))) return false;
  const loops = $("loops").value;
  if (loops) {
    if (!braid.loops) return false;
    if (loops === "one" && braid.n_loops !== 1) return false;
    if (loops === "several" && braid.n_loops < 2) return false;
    if (loops === "pure" && braid.n_loops !== braid.n_strands) return false;
  }
  if ($("linked").checked && !braid.links.some((link) => link.url)) return false;
  return true;
}

// Sorted by a column clicked, again the other way; in the studio's order
// to start with.
let sort = null;
function ordered(list) {
  if (!sort) return list;
  const { key, way } = sort;
  return [...list].sort((a, b) => {
    const x = a[key];
    const y = b[key];
    if (x === undefined || x === null) return 1;
    if (y === undefined || y === null) return -1;
    return (typeof x === "string" ? x.localeCompare(y) : x - y) * way;
  });
}

function show() {
  const list = ordered(rows.filter(kept));
  $("braids").tBodies[0].replaceChildren(...list.map(row));
  $("count").textContent = braids
    ? `${list.length} of ${rows.length} braids`
    : "The list of braids could not be loaded.";
}

for (const header of document.querySelectorAll("th[data-sort]")) {
  header.tabIndex = 0;
  const choose = () => {
    const key = header.dataset.sort;
    sort = sort?.key === key ? { key, way: -sort.way } : { key, way: 1 };
    for (const other of document.querySelectorAll("th[data-sort]")) other.removeAttribute("aria-sort");
    header.setAttribute("aria-sort", sort.way > 0 ? "ascending" : "descending");
    show();
  };
  header.addEventListener("click", choose);
  header.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      choose();
    }
  });
}

$("filters").addEventListener("input", show);
$("filters").addEventListener("reset", () => setTimeout(show));
show();
