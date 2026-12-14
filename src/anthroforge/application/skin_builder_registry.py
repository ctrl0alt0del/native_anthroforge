"""The single composition point for interchangeable draft builders."""

from anthroforge.core import skin_avbd_settings
from anthroforge.core.skin_draft import BuilderConfiguration

from . import skin_avbd, skin_avbd_capture
from . import skin_avbd_configuration as avbd
from .skin_draft_build import BuilderSettingsPolicy, DraftBuilder


def no_resources(record: BuilderConfiguration) -> set[str]:
    return set()


AVBD_SETTINGS = BuilderSettingsPolicy(
    skin_avbd_settings.decode,
    skin_avbd_settings.encode,
    avbd.configure,
    avbd.contributor,
    avbd.configure_contributor,
    avbd.FIELDS,
    avbd.effective,
    no_resources,
)
BUILDERS = {
    "AVBD": DraftBuilder(
        8,
        skin_avbd.build,
        AVBD_SETTINGS,
        avbd.inputs,
        skin_avbd_capture.capture,
        avbd.reason,
        avbd.signature,
        worker_threads=0,
    ),
}
