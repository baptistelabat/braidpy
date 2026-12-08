// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Another build of the studio, by a number after the "#": studio-beta/#235
// opens the studio of pull request 235, published beside this one, so the
// same braid is compared across branches by changing only the number.  A
// braid's address is never a bare number (it is "#source=…"), so nothing
// else is taken for one.

// The folder beside the studios where each pull request's is published, as
// .github/workflows/braid_studio.yml publishes it: <folder>/<number>/.
export const PULL_REQUESTS = "studio-pr";

const asked = location.hash.match(/^#(\d+)$/);
if (asked) {
  const here = location.pathname;
  // From a pull request's studio, its neighbour; from any other, the folder
  // beside it.
  const folder = here.includes(`/${PULL_REQUESTS}/`)
    ? here.replace(new RegExp(`/${PULL_REQUESTS}/.*$`), `/${PULL_REQUESTS}/`)
    : here.replace(/\/[^/]*\/[^/]*$/, `/${PULL_REQUESTS}/`);
  location.replace(`${folder}${asked[1]}/`);
}
