"""Fiber-only surfaces share the generic Surface geometry and consumer contract."""

from dataclasses import dataclass

from .surfaces import Surface


@dataclass(frozen=True, slots=True)
class Membrane(Surface):
    """A surface defined by Fibers on one layer."""

    support_layer: str = "root"
