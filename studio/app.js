// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Braid Studio: describe a braid, and braidpy — running in a worker through
// Pyodide — lays and tightens it; three.js draws it here.
//
// The page is in modules, each one part of it:
//
//   fields.js    the form: what each source asks for, and its examples
//   diagram.js   a braid word drawn as it is typed, on a grid to click
//   word.js      a braid word read in steps, and written back
//   machine.js   a machine from above, loaded by hand
//   editor.js    a disk or sinnet's moves, typed in or clicked
//   spec.js      the braid asked for, in the form and in the address
//   workers.js   braidpy and the settling, each in a worker of its own
//   defaults.js  settings left empty and choices not made: the braid's own
//   scene.js     the 3D view: the braid, as laid, as settled, as made
//   frames.js    a marudai's moments, kept short for Grow and put back
//   insets.js    the cross-section and the view from above
//   info.js      the card: what is known of the braid
//   links.js     a link that makes another braid, to open here or in a new tab
//   controls.js  the view's controls, sharing and saving
//   mysettings.js the visitor's own defaults, kept in the browser (settings.js)
//   suggest.js   suggest the braid for the catalog (suggestion.js: what is sent)
//   page.js      what they all share
//   i18n.js      the page in the site's language
//   elsewhere.js another build of the studio, by a number after "#", first
//
// Each sets itself up as it loads, in this order.

import "./elsewhere.js?v=fe4ccf3a13";
import "./i18n.js?v=fe4ccf3a13";
import "./fields.js?v=fe4ccf3a13";
import "./diagram.js?v=fe4ccf3a13";
import "./machine.js?v=fe4ccf3a13";
import "./editor.js?v=fe4ccf3a13";
import "./spec.js?v=fe4ccf3a13";
import "./workers.js?v=fe4ccf3a13";
import "./defaults.js?v=fe4ccf3a13";
import "./scene.js?v=fe4ccf3a13";
import "./insets.js?v=fe4ccf3a13";
import "./info.js?v=fe4ccf3a13";
import "./colours.js?v=fe4ccf3a13";
import "./controls.js?v=fe4ccf3a13";
import "./mysettings.js?v=fe4ccf3a13";
import "./suggest.js?v=fe4ccf3a13";
