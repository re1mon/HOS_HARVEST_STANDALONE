from pathlib import Path

from hos_harvest.config import load_config, save_config
from hos_harvest.models import HarvestConfig


def test_config_round_trip(tmp_path: Path):
    original = HarvestConfig(
        input_dir=tmp_path / "input",
        output_dir=tmp_path / "output",
        output_name="reference",
        scene_threshold=3.5,
        scene_length_seconds=4.0,
        image_scale=0.5,
        png_compression=6,
        frames_per_scene=2,
        min_sharpness=3.0,
        min_contrast=2.0,
        increment=4,
    )
    path = tmp_path / "settings.json"
    save_config(original, path)
    loaded = load_config(path)
    assert loaded == original

