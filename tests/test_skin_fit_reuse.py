"""Bounded reusable poses and strict access to isolated guide optimizations."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import skin_assessment, skin_assets, skin_fit_capture, skin_fit_samples
from anthroforge.application.guide_attachment_transport import temporary_enclosure
from anthroforge.application.guide_material_transfer import fingerprint
from anthroforge.core.skin_fitting import Settings
from anthroforge.core.skin_pipeline import Assessment, Condition, Inputs
from anthroforge.native import skin_fit
from anthroforge.native.mesh import NativeCancellation


def test_only_new_current_final_can_skip_the_explicit_solve(session, monkeypatch):
    ready, stale = Assessment(), Assessment(Condition.STALE)
    skin = session.document.skin
    final = replace(skin.final, revision=8)
    skin = replace(skin, update_mode="FINAL", final=final)
    context = SimpleNamespace(document=replace(session.document, skin=skin), resources=None)
    status = Inputs(ready, ready, ready, ready, True)
    monkeypatch.setattr(skin_assessment, "assess", lambda *_: status)
    assert not skin_fit_capture.fresh_final(context, 8)
    assert skin_fit_capture.fresh_final(context, 7)
    status = replace(status, reference=stale)
    assert not skin_fit_capture.fresh_final(context, 7)
    status = replace(status, reference=ready, final_current=False)
    assert not skin_fit_capture.fresh_final(context, 7)


def captured(session, monkeypatch):
    settings = Settings(0.7, 1.5)
    payload = session.document, session.resources, session.preferences.value, "arm", settings
    values, training = skin_fit.sampling(session.engine, settings)
    arrays = dict(values=values, training=training, targets=np.zeros((len(values), 2, 3)))
    calls = []

    def capture(*args):
        calls.append(args)
        return arrays, 1e-15

    monkeypatch.setattr(skin_fit_capture, "capture", capture)
    return payload, NativeCancellation(session.engine), calls


def test_budget_change_reuses_validated_batch_only(session, monkeypatch):
    payload, token, calls = captured(session, monkeypatch)
    sample = skin_fit_samples.Sampling(None)
    arrays, repeat = sample.obtain(session.engine, payload, token)
    doc = replace(session.document, revision=session.document.revision + 1)
    other = doc, *payload[1:4], replace(payload[-1], bones=6)
    second = skin_fit_samples.Sampling(sample.batch)
    cached, error = second.obtain(session.engine, other, token)
    assert second.reused and len(calls) == 1 and error == repeat
    assert not cached["targets"].flags.writeable
    arrays["targets"][:] = 1
    assert not cached["targets"].any()


def test_incompatible_inputs_recapture_and_honour_cancellation(session, monkeypatch):
    payload, token, calls = captured(session, monkeypatch)
    sample = skin_fit_samples.Sampling(None)
    sample.obtain(session.engine, payload, token)
    doc, resources, prefs, _, settings = payload
    other = replace(settings, minimum=0.6), replace(settings, samples=11)
    changes = [(*payload[:-1], s) for s in other] + [(doc, resources, prefs, "leg", settings)]
    for changed in changes:
        skin_fit_samples.Sampling(sample.batch).obtain(session.engine, changed, token)
    assert len(calls) == 4
    token.set()
    with pytest.raises(ValueError, match="cancelled"):
        skin_fit_samples.Sampling(sample.batch).obtain(session.engine, payload, token)


def test_resource_replacement_or_budget_prevents_reuse(session, monkeypatch):
    payload, token, _ = captured(session, monkeypatch)
    resource = skin_assets.create({}, {})
    store = dict(reference=resource)
    resources = SimpleNamespace(skin=store, required_keys=lambda doc: {"skin": store})
    sample = skin_fit_samples.Sampling(None)
    inputs = payload[0], resources, *payload[2:]
    sample.obtain(session.engine, inputs, token)
    batch = sample.batch
    assert batch.matches(session.engine, batch.key, resources)
    store["reference"] = skin_assets.create({}, {})
    assert not batch.matches(session.engine, batch.key, resources)
    monkeypatch.setattr(skin_fit_samples, "MAX_BYTES", 1)
    sample.obtain(session.engine, inputs, token)
    assert sample.batch is None


def test_only_disposable_unedited_enclosures_can_skip_binding(session):
    data = skin_assets.create(dict(guide_origins=np.zeros(3), guide_edits=fingerprint([])), {})
    session.resources.skin[data.digest] = data
    doc = session.document
    stage = SimpleNamespace(attachment=data.digest)
    work = SimpleNamespace(fit_only=True)
    request = SimpleNamespace(transport=work, checkpoint_stage=stage, support_stage=stage,
                              guide_update="KINETIC", resources=session.resources,
                              document=replace(doc, skin=replace(doc.skin, reference=data.digest)))
    assert temporary_enclosure(request, data)
    work.fit_only = False
    assert not temporary_enclosure(request, data)
    work.fit_only = True
    request.document = SimpleNamespace(objects=("tissue",))
    assert not temporary_enclosure(request, data)
