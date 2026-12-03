"""Source capabilities select construction behavior; anatomy identity stays unchanged."""

from dataclasses import dataclass
from typing import Any

from . import skin_avbd_settings, skin_tree, tissue_policy
from .entities import SCP
from .tissues import TissueVCP


@dataclass(frozen=True, slots=True)
class Profile:
    phase: str
    roles: tuple[str, ...]
    configurable: bool = False
    inherited: bool = False
    reason: str = ""


PROFILES = {
    "SCP": Profile("ENCLOSURE", ("SCP_GEOMETRY",), True, True),
    "POINT": Profile("DISPLACEMENT", ("TISSUE_FINAL",)),
    "SURFACE": Profile("DISPLACEMENT", ("TISSUE_BASE", "TISSUE_FINAL")),
    "CURVE": Profile("DISPLACEMENT", ("TISSUE_FINAL",)),
}
MODES = (("INHERIT", "Default"), ("FOLLOW", "Follow geometry"), ("FILL", "Fill Region"))


def profile(document: Any, item: Any) -> Profile:
    if isinstance(item, SCP):
        return PROFILES["SCP"]
    if isinstance(item, TissueVCP):
        kind = tissue_policy.domain(document.object(item.source))
        return PROFILES[kind]
    raise ValueError("Draft skin requires an SCP or tissue contributor.")


def resolve(document: Any, owner: str) -> skin_tree.Policy:
    item = document.object(owner)
    selected = profile(document, item)
    if selected.inherited:
        return dict(skin_tree.preorder(document))[owner]
    if not selected.configurable:
        return skin_tree.Policy()
    settings = skin_avbd_settings.settings_for(document.guiding_surface, owner)
    if settings.limb is not None:
        raise ValueError("A limb starts at a child SCP attachment.")
    return skin_tree.override(skin_tree.Policy(), settings)


def route(policy: skin_tree.Policy) -> str:
    if policy.mode == "FILL":
        return "fill"
    return "limb" if policy.limb_owner else "follow"


def validate_settings(document: Any, item: Any, values: dict[str, Any]) -> None:
    selected = profile(document, item)
    if "build_mode" in values and not selected.configurable:
        raise ValueError("Enclosure build mode requires an SCP. Guided tissues use displacement.")
    if "limb" in values and not selected.inherited:
        raise ValueError("A limb starts at a child SCP attachment.")


def choices(selected: Profile) -> list[dict[str, str]]:
    if not selected.configurable:
        return []
    return [
        dict(value=value, label="Inherit" if selected.inherited and value == "INHERIT" else label)
        for value, label in MODES
    ]


def describe(document: Any, item: Any) -> dict[str, Any]:
    selected = profile(document, item)
    policy = resolve(document, item.id)
    return dict(
        phase=selected.phase, configurable=selected.configurable, choices=choices(selected),
        mode=policy.mode, mode_label=dict(MODES)[policy.mode],
        mode_source=document.object(policy.mode_owner).name if policy.mode_owner else "",
        limb_source=document.object(policy.limb_owner).name if policy.limb_owner else "",
        child=selected.inherited and bool(item.parent), reason=selected.reason,
        default_label="root default" if selected.inherited else "source default",
    )
