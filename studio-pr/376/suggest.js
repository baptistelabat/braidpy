// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "Suggest for the catalog": a button and a small dialog, so that anybody, with
// no account, can send a braid to be added.  It goes to the form's owner
// (suggestion.js), nothing is published by itself, and nobody's address is in
// the page.

import { $ } from "./page.js?v=e003f7428d";
import { FORM_URL, issueAddress, suggestionBody } from "./suggestion.js?v=e003f7428d";

// Only braidpy's own site has the button (make.html): another's has none.
if (document.getElementById("suggest")) wire();

function wire() {
  const dialog = $("suggest-dialog");
  const form = $("suggest-form");
  const status = $("suggest-status");

  // What is typed, with the braid shown: the address bar describes it.
  function fields() {
    const data = new FormData(form);
    return {
      link: location.href,
      name: data.get("name"),
      credit: data.get("credit"),
    picture: data.get("picture"),
      contact: data.get("contact"),
    };
  }

  function say(text, failed = false) {
    status.textContent = text;
    status.classList.toggle("failed", failed);
  }

  $("suggest").addEventListener("click", () => {
    say("");
    form.classList.remove("sent");
    $("suggest-send").disabled = false;
    $("suggest-link").textContent = location.href;
    $("suggest-issue").href = issueAddress(fields());
    dialog.showModal();
  });

  // The issue's address follows what is typed.
  form.addEventListener("input", () => {
    $("suggest-issue").href = issueAddress(fields());
  });

  $("suggest-cancel").addEventListener("click", () => dialog.close());

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    $("suggest-send").disabled = true;
    say("Sending…");
    try {
      const response = await fetch(FORM_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(suggestionBody(fields(), data.get("botcheck") === "on")),
      });
      const answer = await response.json();
      if (!response.ok || !answer.success) throw new Error(answer.message || response.statusText);
      form.reset();
      // The fields go, so that it is plain it was sent: a thank you, and Close.
      form.classList.add("sent");
      say("Sent: thank you. It is read by hand, and added if it fits.");
      $("suggest-cancel").focus();
    } catch (error) {
      $("suggest-send").disabled = false;
      say(`Not sent (${error.message}). You can open it as an issue on GitHub instead.`, true);
    }
  });
}
