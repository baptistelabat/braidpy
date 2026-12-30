// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A loop braid's track plan, drawn under its fields: the picture is
// braidpy's (braidpy.making.loop_plan.loop_plan_svg), each track a colour with
// a strand going round it; this only shows it when the braid is laid.

export function attachLoopPlan(holder) {
  const box = document.createElement("div");
  box.className = "loop-plan";
  const caption = document.createElement("small");
  caption.className = "hint";
  caption.textContent =
    "The track plan: each track a colour, its strand going round it; the numbers are the sinnet's spaces.";
  const picture = document.createElement("div");
  picture.className = "loop-plan-picture";
  box.append(picture, caption);
  holder.append(box);
  document.addEventListener("braid-laid", ({ detail }) => {
    if (!detail?.loop_plan || !box.isConnected) return;
    // braidpy's own SVG, read as one rather than set as the page's markup.
    const drawn = new DOMParser().parseFromString(detail.loop_plan, "image/svg+xml").documentElement;
    if (drawn.nodeName !== "svg") return;
    picture.replaceChildren(document.importNode(drawn, true));
  });
}
