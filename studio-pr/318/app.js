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
//   controls.js  the view's controls, sharing and saving
//   page.js      what they all share
//   i18n.js      the page in the site's language
//   elsewhere.js another build of the studio, by a number after "#", first
//
// Each sets itself up as it loads, in this order.

import "./elsewhere.js?v=ed36c511dd";
import "./i18n.js?v=ed36c511dd";
import "./fields.js?v=ed36c511dd";
import "./diagram.js?v=ed36c511dd";
import "./machine.js?v=ed36c511dd";
import "./editor.js?v=ed36c511dd";
import "./spec.js?v=ed36c511dd";
import "./workers.js?v=ed36c511dd";
import "./defaults.js?v=ed36c511dd";
import "./scene.js?v=ed36c511dd";
import "./insets.js?v=ed36c511dd";
import "./info.js?v=ed36c511dd";
import "./colours.js?v=ed36c511dd";
import "./controls.js?v=ed36c511dd";
