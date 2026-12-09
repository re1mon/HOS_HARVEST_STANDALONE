import json
from pathlib import Path
from threading import Event

from PIL import Image

import hos_harvest.pipeline as pipeline
from hos_harvest.models import HarvestConfig, HarvestResult
from hos_harvest.pipeline import _is_completed, _renumber_items, _write_completion_marker, harvest_video


def test_completion_marker_matches_source_and_settings(tmp_path: Path):
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"video")
    output_dir = tmp_path / "output"
    marker_dir = output_dir / source.stem
    marker_dir.mkdir(parents=True)
    config = HarvestConfig(tmp_path, output_dir)

    assert not _is_completed(source, marker_dir, config)
    _write_completion_marker(source, marker_dir, config)
    assert _is_completed(source, marker_dir, config)

    config.increment = 5
    assert not _is_completed(source, marker_dir, config)


def test_output_settings_reuse_existing_frames(tmp_path: Path):
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"video")
    output_dir = tmp_path / "output"
    marker_dir = output_dir / source.stem
    marker_dir.mkdir(parents=True)
    Image.new("RGB", (32, 18), "white").save(marker_dir / "frame_00001.png")
    config = HarvestConfig(tmp_path, output_dir)
    _write_completion_marker(source, marker_dir, config)

    config.board_columns = 4
    result = harvest_video(source, config)

    assert result.reused
    assert len(result.items) == 1
    assert result.board_path == marker_dir / "contact_sheet.jpg"
    assert result.board_path.is_file()


def test_folder_stops_after_cancellation(monkeypatch, tmp_path: Path):
    (tmp_path / "a.mp4").write_bytes(b"video")
    (tmp_path / "b.mp4").write_bytes(b"video")
    cancel = Event()
    calls = []

    def fake_harvest(video_path, config, cancel, progress):
        calls.append(video_path)
        cancel.set()
        return HarvestResult(video_path, config.output_dir / video_path.stem, cancelled=True)

    monkeypatch.setattr(pipeline, "harvest_video", fake_harvest)
    results = pipeline.harvest_folder(HarvestConfig(tmp_path, tmp_path / "output"), cancel)

    assert len(results) == 1
    assert calls == [tmp_path / "a.mp4"]


def test_legacy_completion_marker_still_skips(tmp_path: Path):
    source = tmp_path / "clip.mp4"
    source.write_bytes(b"video")
    output_dir = tmp_path / "output"
    marker_dir = output_dir / source.stem
    marker_dir.mkdir(parents=True)
    config = HarvestConfig(tmp_path, output_dir)
    marker = pipeline._completion_data(source, config)
    marker["version"] = 1
    marker["settings"] = {
        **marker.pop("processing_settings"),
        **marker.pop("output_settings"),
    }
    (marker_dir / pipeline.COMPLETION_FILE).write_text(json.dumps(marker), encoding="utf-8")

    assert _is_completed(source, marker_dir, config)


def test_retained_frames_are_renumbered_without_gaps(tmp_path: Path):
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    first = output_dir / "frame_00001.png"
    second = output_dir / "frame_00005.png"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    items = [
        pipeline.HarvestItem(tmp_path / "clip.mp4", 0, 0, 0.0, first, pipeline.FrameScore(0.0, 0.0)),
        pipeline.HarvestItem(tmp_path / "clip.mp4", 1, 0, 0.0, second, pipeline.FrameScore(0.0, 0.0)),
    ]

    _renumber_items(items)

    assert [item.output_path.name for item in items] == ["frame_00001.png", "frame_00002.png"]
    assert (output_dir / "frame_00001.png").read_bytes() == b"first"
    assert (output_dir / "frame_00002.png").read_bytes() == b"second"
