# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""web/suggestion.js, what Braid Studio sends when a braid is suggested for
the catalog, and the prefilled issue that is the other way to send it."""

import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

CASES = Path(__file__).parent / "js" / "suggestion_cases.mjs"
LINK = "https://baptistelabat.github.io/braidpy/studio/#source=word&word=1+2"


def made(fields, botcheck=False):
    run = subprocess.run(
        ["node", str(CASES)],
        input=json.dumps({"fields": fields, "botcheck": botcheck}),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(run.stdout)


def test_the_body_carries_the_link_the_credit_and_the_agreement():
    out = made({"link": LINK, "name": "My braid", "credit": "Ana, 2020", "contact": ""})
    body = out["body"]
    assert body["access_key"] == out["key"]
    assert LINK in body["message"] and "Ana, 2020" in body["message"]
    assert "published in the catalog" in body["message"]
    assert body["subject"].endswith("My braid")
    assert body["botcheck"] is False


def test_a_picture_is_carried_in_the_message_and_the_issue():
    fields = {"link": LINK, "name": "x", "picture": "https://example.org/b.jpg"}
    out = made(fields)
    assert "Picture or photo: https://example.org/b.jpg" in out["body"]["message"]
    assert (
        "Picture: https://example.org/b.jpg"
        in parse_qs(urlparse(out["issue"]).query)["question"][0]
    )
    assert "Picture or photo: (none)" in made({"link": LINK})["body"]["message"]


def test_a_contact_that_is_an_address_is_where_an_answer_goes():
    assert made({"link": LINK, "contact": "ana@example.org"})["body"]["email"] == (
        "ana@example.org"
    )
    assert "email" not in made({"link": LINK, "contact": "ana on a forum"})["body"]


def test_a_ticked_honeypot_is_passed_on_for_the_form_to_drop():
    assert made({"link": LINK}, botcheck=True)["body"]["botcheck"] is True


def test_what_is_long_is_cut_short():
    body = made({"link": LINK, "name": "x" * 500, "credit": "y" * 9000})["body"]
    assert len(body["subject"]) < 120 and len(body["message"]) < 5000


def test_the_prefilled_issue_has_the_braid_and_its_credit():
    issue = made({"link": LINK, "name": "My braid", "credit": "Ana"})["issue"]
    url = urlparse(issue)
    assert url.path == "/baptistelabat/braidpy/issues/new"
    query = parse_qs(url.query)
    assert query["template"] == ["feature_request.yml"]
    assert query["title"] == ["Catalog: My braid"]
    assert LINK in query["question"][0] and "From: Ana" in query["question"][0]
