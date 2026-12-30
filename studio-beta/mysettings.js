// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "My settings": a dialog to keep the defaults the visitor wants, in their own
// browser (settings.js): what a field starts from when a link does not say.

import { $ } from "./page.js?v=e387586d8e";
import { GEAR_CHOICES, SETTINGS, setSetting, setting } from "./settings.js?v=e387586d8e";

const dialog = $("settings-dialog");
const form = $("settings-form");

// One field a setting, from the list in settings.js, filled with what is kept.
function build() {
  const fields = form.querySelector(".settings-fields");
  fields.replaceChildren();
  for (const about of SETTINGS) {
    const label = document.createElement("label");
    label.className = "field";
    const title = document.createElement("span");
    title.textContent = about.label;
    let input;
    if (about.kind === "gears") {
      input = document.createElement("select");
      input.append(new Option("Fewest gears", ""));
      for (const gears of GEAR_CHOICES) input.append(new Option(`${gears} gears`, String(gears)));
    } else {
      input = document.createElement("input");
      input.type = "number";
      for (const key of ["min", "max", "step"]) if (about[key] !== undefined) input[key] = about[key];
      input.placeholder = "the page's own";
    }
    input.name = about.name;
    input.value = setting(about.name) ?? "";
    input.addEventListener("change", () => setSetting(about.name, input.value));
    label.append(title, input);
    if (about.hint) {
      const hint = document.createElement("small");
      hint.className = "hint";
      hint.textContent = about.hint;
      label.append(hint);
    }
    fields.append(label);
  }
}

$("settings-open").addEventListener("click", () => {
  build();
  dialog.showModal();
});
$("settings-close").addEventListener("click", () => dialog.close());
$("settings-reset").addEventListener("click", () => {
  for (const about of SETTINGS) setSetting(about.name, "");
  build();
});
