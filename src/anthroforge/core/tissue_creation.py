"""Creation and evaluation share one VCP source policy."""

from . import tissue_policy


def domain(source: object) -> str | None:
    try:
        return tissue_policy.domain(source)
    except ValueError:
        return None


def attached(source: object) -> bool:
    return tissue_policy.guided(source)
