"""Pending shortcut edit intent; portable bindings, never native caches or UI gestures."""

from dataclasses import dataclass, field
from uuid import uuid4

from .entities import Attachment


@dataclass(frozen=True, slots=True)
class OverrideBinding:
    """The attachment one controlled SCP had when the edit began."""

    target: str
    attachment: Attachment


@dataclass(frozen=True, slots=True)
class ShortcutEdit:
    """One shortcut gesture's retained bindings (CH-067), ready as soon as it opens."""

    shortcut: str
    owner: str
    targets: tuple[str, ...]
    id: str = field(default_factory=lambda: str(uuid4()))
    bindings: tuple[OverrideBinding, ...] = ()

    def __post_init__(self) -> None:
        if not self.shortcut:
            raise ValueError("Invalid pending shortcut edit context.")
