"""Identity of a rebuilt physical tissue instance in its supporting guide revision."""

from uuid import NAMESPACE_URL, uuid5

from anthroforge.core import guide_support
from anthroforge.core.entities import IDENTITY
from anthroforge.core.mirroring import MirrorInstance

from .object_frames import Frames


def identity(engine, doc, owner, instance):
    item = doc.object(owner)
    rule = doc.mirrors.plane(MirrorInstance(owner, instance))
    support = doc.guiding_surface.layer(guide_support.support(doc, item)).stage.asset
    frame = Frames(engine, doc).world(owner)
    return repr(("reflected-nearest-v2", owner, instance, rule.axis, rule.shift, support,
                 item.base_result, item.final_result, frame))


def key(signature, role):
    return uuid5(NAMESPACE_URL, signature + "/" + role).hex


def provider(engine, doc, meshes, ref, result):
    from .surface_providers import SurfaceProvider
    from anthroforge.core import anatomical_surfaces

    asset = key(identity(engine, doc, ref.target, ref.instance), ref.role)
    if asset not in meshes:
        raise ValueError(f"{doc.object(ref.target).name}: mirrored tissue awaits a placeable guide footprint.")
    return SurfaceProvider(ref, meshes[asset], IDENTITY, result, anatomical_surfaces.port(ref), asset)
