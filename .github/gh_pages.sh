#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Put a folder, or a file, on the gh-pages branch under a path, replacing
# whatever is there; or, given nothing to put, take that path down.  The
# site's front page, listing everything gh-pages holds, is written again
# each time (pages_index.py).
#
#   gh_pages.sh <path on gh-pages> <folder or file, or ""> <commit message>
#
# Several builds publish at once (the studios of develop and of each pull
# request, the documentation of develop and of each pull request, by
# docs.yml), each to a path of its own: a push that finds gh-pages moved
# on is made again on top of it, rather than queued behind the others,
# where GitHub would drop all but the latest.  In a workflow it pushes with
# GITHUB_TOKEN to GITHUB_REPOSITORY; run by hand (make doc-deploy), to the
# checkout's own remote.
set -euo pipefail

path="$1"
source="${2:-}"
message="$3"
# How many times a push is tried, gh-pages having moved on in between.
ATTEMPTS=5

# Only a studio's folder, or a documentation's (a release's, develop's or a
# pull request's): never the branch's root, whose page is written below.
if ! [[ "$path" =~ ^([0-9]+\.[0-9]+\.[0-9]+|develop|docs-pr/[A-Za-z0-9._-]+|studio(-[a-z]+)?(/[A-Za-z0-9._-]+)*)$ ]]; then
  echo "Not a studio's path, nor a documentation's: $path" >&2
  exit 1
fi
if [ -n "$source" ]; then
  source="$(realpath "$source")"
fi
# The front page, listing all gh-pages holds, is written by this script's
# neighbour each time.
index="$(dirname "$(realpath "$0")")/pages_index.py"

# In a workflow, the repository by its token; by hand, by the checkout's own
# remote and its owner's credentials.
if [ -n "${GITHUB_TOKEN:-}" ]; then
  remote="https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
else
  remote="$(git remote get-url origin)"
fi
work="$(mktemp -d)"
git clone --quiet --depth 1 --branch gh-pages "$remote" "$work"
cd "$work"
if [ -n "${GITHUB_TOKEN:-}" ]; then
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
fi

for attempt in $(seq "$ATTEMPTS"); do
  git fetch --quiet --depth 1 origin gh-pages
  git reset --quiet --hard FETCH_HEAD
  rm -rf "$path"
  if [ -d "$source" ]; then
    mkdir -p "$path"
    cp -a "$source/." "$path/"
  elif [ -f "$source" ]; then
    mkdir -p "$(dirname "$path")"
    cp "$source" "$path"
  fi
  python3 "$index" .
  git add -A .
  if git diff --cached --quiet; then
    echo "gh-pages already has $path as it is."
    exit 0
  fi
  git commit --quiet -m "$message"
  if git push --quiet origin HEAD:gh-pages; then
    echo "Published $path."
    exit 0
  fi
  echo "gh-pages moved on; trying again ($attempt of $ATTEMPTS)."
  sleep $((attempt * 5))
done
echo "Could not publish $path." >&2
exit 1
