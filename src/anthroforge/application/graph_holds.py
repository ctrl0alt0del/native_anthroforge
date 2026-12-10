"""Bones held by the graph editor (specification_052 §4, Q18; architecture_052 A6).

While the editor holds a document bone, commands that edit it from elsewhere are refused, so
Apply never overwrites a viewport edit made meanwhile. Apply and release are the editor's own.
"""

from typing import Any

OWN = ("graph.apply", "graph.replace.assess", "graph.release")


def require(session: Any, name: str, arguments: dict[str, Any], subjects: tuple[str, ...]) -> None:
    holds = session.graph_holds
    if not holds or name in OWN:
        return
    for subject in subjects:
        value = arguments.get(subject)
        if isinstance(value, str) and value in holds:
            bone = session.document.entity(value).name
            raise ValueError(f"{bone} is open in the graph editor; apply or close it there first.")
