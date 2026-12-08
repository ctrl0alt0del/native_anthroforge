import json
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from zipfile import ZipFile

import pytest

from anthroforge.profiling import RuntimeProfiler
from anthroforge.profiling.buffer import EventBuffer, capture_interval
from tests.graph_fixtures import graph_path


def bundle(path):
    with ZipFile(path) as archive:
        return {name: json.loads(archive.read(name)) for name in archive.namelist()}


def event(stamp, duration=0):
    return dict(ts=stamp, dur=duration, cat="test", name="work", ph="X", pid=1, tid=1, args={})


def test_ring_evicts_oldest_and_clips_spans():
    buffer = EventBuffer(seconds=1, byte_limit=2000)
    buffer.append(event(0, 20))
    buffer.append(event(400_000, 1_000_000))
    buffer.append(event(1_800_000))
    events = list(buffer.events())
    assert buffer.evicted == 1
    assert events[0]["ts"] == 800_000
    assert events[0]["dur"] == 600_000
    assert events[0]["args"]["truncated_start"]


def test_ring_bounds_bytes_and_rejects_oversized_events():
    buffer = EventBuffer(byte_limit=1000)
    for i in range(100):
        buffer.append(event(i))
    buffer.append(dict(event(101), args={"large": "x" * 2000}))
    assert buffer.bytes <= 1000 and buffer.evicted > 0
    assert buffer.oversized == 1


def test_delayed_batches_evict_by_timestamp_not_arrival():
    buffer = EventBuffer(seconds=1, byte_limit=2000)
    for stamp in (1_500_000, 0, 800_000, 2_000_000, 200_000):
        buffer.append(event(stamp))
    assert [e["ts"] for e in buffer.events()] == [1_500_000, 2_000_000]
    assert buffer.evicted == 3 and buffer.describe()["retained"] == 2


def test_unfinished_span_metadata_is_bounded(tmp_path):
    profiler = RuntimeProfiler()
    profiler.start(memory_mib=16)
    for _ in range(1000):
        profiler.spans.begin("test", "nested", {"ids": "x" * 1000})
    assert profiler.spans.bytes <= 512 * 1024
    assert profiler.losses["span_capacity"] > 0
    profiler.stop(tmp_path / "bounded.zip", wait=True)
    assert profiler.spans.bytes == 0
    assert not bundle(tmp_path / "bounded.zip")["manifest.json"]["complete"]


def test_late_collector_flush_cannot_extend_recorded_interval():
    assert capture_interval(event(2100), 1000, 2000) is None
    assert capture_interval(event(900), 1000, 2000) is None
    bounded = capture_interval(event(900, 1500), 1000, 2000)
    assert bounded["ts"] == 1000 and bounded["dur"] == 1000
    assert bounded["args"]["truncated_start"] and bounded["args"]["truncated_end"]


def test_disabled_profiler_does_not_collect_or_create_worker():
    profiler = RuntimeProfiler()
    assert profiler.call("test", "sum", sum, [1, 2]) == 3
    assert profiler.worker is None and profiler.buffer is None
    assert not profiler.spans.pending


def test_recording_is_not_a_document_edit_or_calculation(session, tmp_path):
    before, history = session.document, len(session.history.entries)
    session.command("profile.start", memory_mib=16)
    assert session.document is before and not session.scheduler.blocked
    session.command("inspect")
    result = session.command("profile.stop", path=str(tmp_path / "report.zip"), wait=True)
    assert result["state"] == "saved"
    assert session.document is before and len(session.history.entries) == history
    report = bundle(result["path"])
    assert report["manifest.json"]["schema_version"] == 1
    assert not report["manifest.json"]["capabilities"]["qml"]
    assert "command/inspect" in report["summary.json"]["durations"]


def test_capture_native_and_task_stages(session, tmp_path):
    session.command("profile.start", memory_mib=16)
    session.command("import", path=str(graph_path("box")), units=1)
    session.command("wait", timeout=5)
    path = tmp_path / "graph.zip"
    session.command("profile.stop", path=str(path), wait=True)
    events = bundle(path)["trace.json"]["traceEvents"]
    assert {"prepare", "execute", "publish"} <= {e["name"] for e in events if e["cat"] == "task"}
    assert any(e["cat"] == "native" for e in events)
    assert any(e["name"] == "succeeded" for e in events)
    assert not session.profiler.native.originals


def test_export_failure_keeps_capture_for_retry(tmp_path):
    profiler = RuntimeProfiler()
    profiler.start(memory_mib=16)
    profiler.call("test", "sum", sum, [1, 2])
    blocked = tmp_path / "blocked"
    blocked.write_text("file, not directory")
    with pytest.raises(OSError):
        profiler.stop(blocked / "report.zip", wait=True)
    assert profiler.state == "export_failed" and profiler.buffer is not None
    result = profiler.stop(tmp_path / "recovered.zip", wait=True)
    assert result["state"] == "saved"
    assert bundle(result["path"])["summary.json"]["durations"]["test/sum"]["count"] == 1


def test_repeated_recordings_do_not_retain_previous_events(tmp_path):
    profiler = RuntimeProfiler()
    for name in ("first", "second"):
        profiler.start(memory_mib=16)
        profiler.call("test", name, sum, [1])
        profiler.stop(tmp_path / f"{name}.zip", wait=True)
    data = bundle(tmp_path / "second.zip")["summary.json"]["durations"]
    assert "test/first" not in data and "test/second" in data


def test_recording_lifecycle_rejects_overlapping_start(tmp_path):
    profiler = RuntimeProfiler()
    with pytest.raises(ValueError):
        profiler.stop()
    profiler.start(memory_mib=16)
    with pytest.raises(ValueError):
        profiler.start()
    profiler.stop(tmp_path / "done.zip", wait=True)


def test_stop_marks_running_span_and_late_return_does_not_change_report(tmp_path):
    profiler, entered, release = RuntimeProfiler(), Event(), Event()
    profiler.start(memory_mib=16)
    with ThreadPoolExecutor() as pool:
        work = pool.submit(profiler.call, "test", "waiting", blocking, entered, release)
        assert entered.wait(2)
        path = tmp_path / "partial.zip"
        profiler.stop(path, wait=True)
        release.set()
        work.result(timeout=2)
    events = bundle(path)["trace.json"]["traceEvents"]
    assert len(events) == 1 and events[0]["args"]["truncated_end"]


def blocking(entered, release):
    entered.set()
    assert release.wait(5)
