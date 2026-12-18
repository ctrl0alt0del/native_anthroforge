"""Select a single guide operation. Only an addressed user request grants replacement."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Facts:
    mode: str
    built: bool
    compatible: bool
    migrated: bool
    target: str = ""
    current: bool = False
    tissue: bool = False
    fitting: bool = False


@dataclass(frozen=True, slots=True)
class Decision:
    operation: str
    reason: str = ""
    target: str = ""


def decide(facts: Facts) -> Decision:
    if facts.target:
        return Decision("full", target=facts.target)
    if facts.current:
        return Decision("reuse")
    if facts.tissue:
        return Decision("displacement")
    if not facts.built and not facts.fitting:
        return Decision("initial")
    if not facts.compatible:
        return Decision("blocked", "Full rebuild required. Guide reference or recipe changed.")
    if facts.mode == "FULL" and not facts.fitting:
        return Decision("blocked", "Full rebuild required. Select Rebuild on the guide checkpoint.")
    return Decision("rigidrbf" if facts.migrated and not facts.fitting else "legacy")
