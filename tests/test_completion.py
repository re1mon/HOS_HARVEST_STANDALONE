from pathlib import Path

from hos_harvest.models import HarvestConfig
from hos_harvest.pipeline import _is_completed, _write_completion_marker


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
