<!-- One change: the one the PR is about.  Anything else that rode along
     goes to its own PR. -->

## What changes in the output

<!-- What the page, the catalogue or the library shows differently — or
     "nothing": braidpy's outputs are the same as before. -->

## Before asking for a review

- [ ] Searched braidpy first; what exists was reused, not written again
- [ ] The page's new or changed words, in Python or in JavaScript, have
      their French in `web/locales/fr.toml`
- [ ] `CHANGELOG.md` has an entry
- [ ] Docs and docstrings updated, links not restatements
- [ ] `make lint && make typecheck && make test && make duplicates && make layers` pass
- [ ] Nothing was committed that was not meant to be (`git add` named paths)
