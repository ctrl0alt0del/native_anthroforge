"""Keep native exit codes authoritative when a short-lived helper exits before RSS sampling."""

from functools import cache, wraps

from . import worker


def observer(sample, missing):
    @wraps(sample)
    def observed(process, *timeout):
        try:
            return sample(process, *timeout)
        except missing:
            process.wait(timeout=timeout[0] if timeout else None)
            return 0.0

    return observed


@cache
def configure():
    maps = worker.module("surface_maps_run")
    maps.monitor = observer(maps.monitor, maps.psutil.NoSuchProcess)
    quality = worker.module("quality_mesh_trial")
    quality.wait_process = observer(quality.wait_process, quality.psutil.NoSuchProcess)
