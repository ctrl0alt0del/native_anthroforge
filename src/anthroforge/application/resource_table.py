"""Single-owner mappings sharing immutable dictionary versions across worker handoffs."""

from collections.abc import Iterator, Mapping, MutableMapping


class ResourceTable[T](MutableMapping[str, T]):
    _values: dict[str, T]

    def __init__(self, source: Mapping[str, T]) -> None:
        self.version = 0
        self._shared = isinstance(source, ResourceTable)
        if isinstance(source, ResourceTable):
            source._shared = True
            self._values = source._values
        else:
            self._values = dict(source)

    def __len__(self) -> int:
        return len(self._values)

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __getitem__(self, key: str) -> T:
        return self._values[key]

    def _detach(self) -> None:
        if self._shared:
            self._values = self._values.copy()
            self._shared = False
        self.version += 1

    def __setitem__(self, key: str, value: T) -> None:
        self._detach()
        self._values[key] = value

    def __delitem__(self, key: str) -> None:
        self._detach()
        del self._values[key]

    def copy(self) -> dict[str, T]:
        return self._values.copy()

    def __copy__(self) -> "ResourceTable[T]":
        return ResourceTable(self)

    def clear(self) -> None:
        self._values = {}
        self._shared = False
        self.version += 1
