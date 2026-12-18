"""One validated, immutable batch per document session. No persistent pose cache."""

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any
from weakref import ref

import numpy as np

from anthroforge.native import skin_fit

from . import skin_assets, skin_fit_capture

MAX_BYTES = 32 * 1024**2


def inputs(document, settings, preferences, shortcut):
    # Appending an independent fitted result changes only fits and revision.
    anatomy = replace(document, revision=0, skin=replace(document.skin, fits=()))
    return anatomy, replace(settings, bones=1), preferences, shortcut


def dependencies(resources, document):
    """Compare immutable resource identities without keeping native allocations alive."""
    result = []
    for kind, keys in resources.required_keys(document).items():
        for key in keys:
            value = getattr(resources, kind).get(key)
            try:
                result.append((kind, key, ref(value)))
            except TypeError:
                # Missing or non-weak-referenceable resources cannot establish identity.
                return None
    return tuple(result)


@dataclass(frozen=True)
class Batch:
    key: tuple
    assets: tuple
    arrays: Any
    repeat: float
    revision: int

    def matches(self, engine, key, resources):
        if self.key != key:
            return False
        for kind, name, prior in self.assets:
            current = getattr(resources, kind).get(name)
            if current is None or current is not prior():
                return False
        values, mask = skin_fit.sampling(engine, key[1])
        same_grid = np.array_equal(values, self.arrays["values"])
        return same_grid and np.array_equal(mask, self.arrays["training"])


def retained(key, resources, arrays, repeat, revision):
    if sum(value.nbytes for value in arrays.values()) > MAX_BYTES or not np.isfinite(repeat):
        return None
    assets = dependencies(resources, key[0])
    if assets is None:
        return None
    owned = {name: skin_assets.immutable(value) for name, value in arrays.items()}
    return Batch(key, assets, MappingProxyType(owned), repeat, revision)


@dataclass
class Sampling:
    """Private to this worker. Only the successful publication installs its batch."""

    batch: Batch | None
    reused: bool = False

    def obtain(self, engine, payload, cancel):
        if cancel.is_set():
            raise ValueError("Calculation cancelled.")
        document, resources, preferences, shortcut, settings = payload
        key = inputs(document, settings, preferences, shortcut)
        if self.batch is not None and self.batch.matches(engine, key, resources):
            self.reused = True
            return self.batch.arrays, self.batch.repeat
        arrays, repeat = skin_fit_capture.capture(*payload, cancel)
        self.batch = retained(key, resources, arrays, repeat, document.revision)
        return arrays, repeat
