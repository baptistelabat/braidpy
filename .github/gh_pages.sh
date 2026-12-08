#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Put a folder, or a file, on the gh-pages branch under a path, replacing
# whatever is there; or, given nothing to put, take that path down.
#
#   gh_pages.sh <path on gh-pages> <folder or file, or ""> <commit message>
#
# Several builds publish at once (the studios of develop and of each pull
# request, the documentation of develop and of each pull request, by
# docs.yml), each to a path of its own: a push that finds gh-pages moved
# on is made again on top of it, rather than queued behind the others,
# where GitHub would drop all but the latest.  Needs GITHUB_TOKEN and
# GITHUB_REPOSITORY, as a workflow has them.
set -euo pipefail

path="$1"
source="${2:-}"
message="$3"
# How many times a push is tried, gh-pages having moved on in between.
ATTEMPTS=5

# Only a path under one of the studios' folders, develop's documentation or
# a pull request's: never a release's documentation, nor the branch's root.
if ! [[ "$path" =~ ^(develop|docs-pr/[A-Za-z0-9._-]+|studio(-[a-z]+)?(/[A-Za-z0-9._-]+)*)$ ]]; then
  echo "Not a studio's path, nor develop's or a pull request's documentation: $path" >&2
  exit 1
fi
if [ -n "$source" ]; then
  source="$(realpath "$source")"
fi

work="$(mktemp -d)"
git clone --quiet --depth 1 --branch gh-pages \
  "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "$work"
cd "$work"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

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
