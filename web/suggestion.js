// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// A braid suggested for the catalog: what is sent, and the other way to send
// it, a prefilled GitHub issue.  Plain functions, no page: suggest.js has the
// dialog, tests/test_suggestion_js.py these.

// Web3Forms (web3forms.com) mails what the page posts to its access key's
// owner, who is not named in the page.  The key is public by design: it can
// only send to that owner.
export const FORM_URL = "https://api.web3forms.com/submit";
export const FORM_KEY = "b8bc4b80-dfac-4f94-8596-5949c5bae9d0";

// Where a suggestion can also be made, as an issue of braidpy's.
export const ISSUES_URL = "https://github.com/baptistelabat/braidpy/issues/new";
export const ISSUE_TEMPLATE = "feature_request.yml";

// The most a field is sent as, in characters: what the form takes, kept short
// of its own limit and of a link's.
export const MOST_CHARACTERS = 2000;
export const MOST_ISSUE_CHARACTERS = 1500;

function clipped(text, most = MOST_CHARACTERS) {
  return String(text ?? "").trim().slice(0, most);
}

// What the person wrote, as one text to read: the braid's link first.
export function suggestionText({ link, name, credit, contact, picture }) {
  return [
    `Braid: ${clipped(name) || "(no name given)"}`,
    `Link: ${clipped(link)}`,
    `Picture or photo: ${clipped(picture) || "(none)"}`,
    `Where it comes from, and who to credit:\n${clipped(credit) || "(not said)"}`,
    `Contact: ${clipped(contact) || "(none)"}`,
    "The sender agreed that it may be published in the catalog, with its credit.",
  ].join("\n\n");
}

// The body posted to the form.  ``botcheck`` is the form's honeypot: a box no
// person sees, which a robot filling every field ticks, and the form drops
// what ticks it.  A contact that is an address is where an answer goes.
export function suggestionBody(fields, botcheck = false) {
  const body = {
    access_key: FORM_KEY,
    subject: `Braid suggested for the catalog: ${clipped(fields.name, 80) || "no name"}`,
    from_name: "Braid Studio",
    message: suggestionText(fields),
    botcheck,
  };
  const contact = clipped(fields.contact, 200);
  if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contact)) body.email = contact;
  return body;
}

// A prefilled issue, for whoever has a GitHub account and would rather the
// suggestion were public.
export function issueAddress({ link, name, credit, picture }) {
  const query = new URLSearchParams({
    template: ISSUE_TEMPLATE,
    title: `Catalog: ${clipped(name, 80) || "a braid"}`,
    question: [
      `Please add this braid to the catalog: ${clipped(link, MOST_ISSUE_CHARACTERS)}`,
      clipped(credit, MOST_ISSUE_CHARACTERS) && `From: ${clipped(credit, MOST_ISSUE_CHARACTERS)}`,
      clipped(picture, MOST_ISSUE_CHARACTERS) && `Picture: ${clipped(picture, MOST_ISSUE_CHARACTERS)}`,
    ]
      .filter(Boolean)
      .join("\n\n"),
  });
  return `${ISSUES_URL}?${query}`;
}
