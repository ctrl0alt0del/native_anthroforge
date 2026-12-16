"""Project candidate services own their context teardown."""

from typing import Any

from .assembly_runtime import Assembly
from .guide_move import GuideMove
from .guide_paint_service import GuidePaint
from .membrane_mcs import Review
from .reconstruction_comparison import Comparison
from .service_lifecycle import Event, Service
from .skeleton_runtime import SkeletonUpdate
from .variant_review import VariantReview


def attach(session: Any) -> Service:
    session.membrane_review = Review()
    session.guide_move = GuideMove(session)
    session.guide_paint = GuidePaint(session)
    session.assembly = Assembly(session)
    session.skeleton_update = SkeletonUpdate(session)
    session.variant_review = VariantReview(session)
    session.reconstruction_comparison = Comparison(session)
    cleanup = (session.guide_move.cancel, session.guide_paint.clear, session.assembly.cancel, session.skeleton_update.cancel,
               session.variant_review.cancel, session.reconstruction_comparison.cancel)
    return Service("preparation", tuple((Event.CLOSE, callback) for callback in cleanup))
