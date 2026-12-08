"""Author synthetic tissues through the same JSON operations shipped with the app."""

import json
from pathlib import Path

from anthroforge.authoring import dispatch
from tests.graph_fixtures import graph_path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def tissues(session, stop="guides"):
    results = {}
    for request in json.loads((EXAMPLES / "tissues.json").read_text()):
        if request.get("id") == stop:
            break
        if request["operation"] == "import":
            request["arguments"]["path"] = str(graph_path("box"))
        dispatch(session, request, results)
    session.wait()
    return results
