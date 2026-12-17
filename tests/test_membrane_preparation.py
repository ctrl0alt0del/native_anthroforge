"""Per-evaluation sharing, cancellation and failure contracts for Direct Membrane."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from anthroforge.application import membrane_field
from anthroforge.application.membrane_inflation import height
from anthroforge.application.membrane_preparation import Prepared
from anthroforge.core.tissue_settings import TissueInflation, TissueSide
from anthroforge.native import membrane_laws as laws
from anthroforge.native.mesh import NativeCancellation
from tests.test_membrane_laws import grid


def sheet(clearance=0, cancel=0):
    points, faces = grid()
    mesh = SimpleNamespace(counts=(len(points),), array={0: points, 3: faces}.__getitem__)
    source = SimpleNamespace(clearance_mm=clearance)
    return Prepared(source, mesh, None, mesh, None, None, cancel)


def side(mode, **options):
    return TissueSide(TissueInflation(mode=mode, **options))


def test_topology_is_shared_and_rim_retains_direction():
    _, faces = grid()
    (a, b), rim = laws.sheet_edges(faces.astype(np.uint32))
    pairs = np.stack((faces, np.roll(faces, -1, axis=1)), axis=-1).reshape(-1, 2)
    unique, indices, counts = np.unique(
        np.sort(pairs, axis=1), axis=0, return_index=True, return_counts=True
    )
    np.testing.assert_array_equal(np.column_stack((a, b)), unique)
    np.testing.assert_array_equal(rim, pairs[indices[counts == 1]])
    with pytest.raises(ValueError, match="manifold boundary"):
        laws.sheet_edges(np.repeat(faces[:1], 3, axis=0))


def test_two_screened_sides_share_only_the_unshaped_field(monkeypatch):
    solve = Mock(wraps=laws.solve)
    monkeypatch.setattr(laws, "solve", solve)
    domain = sheet()
    a = height(domain, side("SCREENED_POISSON", amount=1))
    b = height(domain, side("SCREENED_POISSON", amount=2, power=2))
    np.testing.assert_allclose(b, 2 * a**2)
    assert solve.call_count == 1
    height(domain, side("SCREENED_POISSON", screen_length=0.003))
    height(sheet(), side("SCREENED_POISSON"))
    assert solve.call_count == 3
    assert "links" not in vars(domain)
    assert "progress" not in vars(domain)


def test_beta_shares_progress_and_clearance_shares_connectivity(monkeypatch):
    domain = sheet(clearance=2)
    trace = Mock(return_value=np.linspace(0, 1, domain.base.counts[0]))
    edges = Mock(wraps=laws.sheet_edges)
    monkeypatch.setattr(membrane_field, "require_arrows", lambda _: None)
    monkeypatch.setattr(membrane_field, "longitudinal", trace)
    monkeypatch.setattr(laws, "sheet_edges", edges)
    height(domain, side("EDGE_BAND"))
    assert not trace.called
    a = height(domain, side("BETA"))
    b = height(domain, side("BETA", peak=0.2))
    assert not np.allclose(a, b)
    assert trace.call_count == edges.call_count == 1


def test_cancel_before_assembly_and_after_solver(session, monkeypatch):
    token = NativeCancellation(session.engine)
    domain = sheet(cancel=token.handle)

    def cancel_after_solve(*args):
        result = laws.spsolve(*args)
        token.set()
        return result

    monkeypatch.setattr(laws, "solve", cancel_after_solve)
    with pytest.raises(ValueError, match="Cancelled"):
        height(domain, side("SCREENED_POISSON"))
    with pytest.raises(ValueError, match="Cancelled"):
        height(domain, side("EDGE_BAND"))
    assert "distance" not in vars(domain)


def test_failed_screen_does_not_initialize_the_cache(monkeypatch):
    domain = sheet()
    screen = side("SCREENED_POISSON")
    with monkeypatch.context() as patch:
        patch.setattr(laws, "spsolve", lambda m, rhs: np.zeros_like(rhs))
        with pytest.raises(ValueError, match="failed to converge"):
            height(domain, screen)
    result = height(domain, screen)
    assert result.max() > 0
    smoothed = replace(screen, smoothing=replace(screen.smoothing, mode="HEIGHT"))
    assert height(domain, smoothed).max() < result.max()
    np.testing.assert_array_equal(height(domain, screen), result)
