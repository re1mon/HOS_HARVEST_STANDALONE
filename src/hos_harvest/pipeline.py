from __future__ import annotations

import json
from pathlib import Path
from threading import Event
from uuid import uuid4

from .detect import SceneDetectionCancelled, detect_scenes
from .imaging import make_contact_sheet, save_frame
from .models import FrameScore, HarvestConfig, HarvestItem, HarvestResult, ProgressCallback
from .pureref import export_scene
from .quality import score_frame


COMPLETION_FILE = ".hos_harvest_complete.json"
PROCESSING_SETTINGS = (
    "scene_threshold",
    "scene_length_seconds",
    "image_scale",
    "png_compression",
    "frames_per_scene",
    "min_sharpness",
    "min_contrast",
    "increment",
)
OUTPUT_SETTINGS = ("board_columns", "max_image_width", "generate_board", "export_pureref")


def _completion_data(video_path: Path, config: HarvestConfig) -> dict:
    stat = video_path.stat()
    return {
        "version": 2,
        "source": {
            "name": video_path.name,
            "size": stat.st_size,
            "modified_ns": stat.st_mtime_ns,
        },
        "processing_settings": {name: getattr(config, name) for name in PROCESSING_SETTINGS},
        "output_settings": {name: getattr(config, name) for name in OUTPUT_SETTINGS},
    }


def _read_completion_marker(output_dir: Path) -> dict | None:
    marker = output_dir / COMPLETION_FILE
    if not marker.is_file():
        return None
    try:
        return json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _source_matches(video_path: Path, marker_data: dict) -> bool:
    stat = video_path.stat()
    return marker_data.get("source") == {
        "name": video_path.name,
        "size": stat.st_size,
        "modified_ns": stat.st_mtime_ns,
    }


def _processing_matches(video_path: Path, marker_data: dict, config: HarvestConfig) -> bool:
    if not _source_matches(video_path, marker_data):
        return False
    settings = marker_data.get("processing_settings", {}) if marker_data.get("version") == 2 else marker_data.get("settings", {})
    return all(settings.get(name) == getattr(config, name) for name in PROCESSING_SETTINGS)


def _is_completed(video_path: Path, output_dir: Path, config: HarvestConfig) -> bool:
    marker_data = _read_completion_marker(output_dir)
    if marker_data == _completion_data(video_path, config):
        return True
    if marker_data is None or marker_data.get("version") != 1 or not _source_matches(video_path, marker_data):
        return False
    legacy_settings = marker_data.get("settings", {})
    return all(
        legacy_settings.get(name) == getattr(config, name)
        for name in (*PROCESSING_SETTINGS, *OUTPUT_SETTINGS)
    )


def _write_completion_marker(video_path: Path, output_dir: Path, config: HarvestConfig) -> None:
    marker = output_dir / COMPLETION_FILE
    marker.write_text(json.dumps(_completion_data(video_path, config), indent=2) + "\n", encoding="utf-8")


def _existing_items(video_path: Path, output_dir: Path) -> list[HarvestItem]:
    return [
        HarvestItem(video_path, 0, 0, 0.0, path, FrameScore(0.0, 0.0))
        for path in sorted(output_dir.glob("frame_*.png"))
        if path.is_file()
    ]


def _renumber_items(items: list[HarvestItem]) -> None:
    """Rename retained frames into a gap-free, stable sequence."""
    if not items:
        return
    temporary_paths = []
    for index, item in enumerate(items, start=1):
        temporary_path = item.output_path.with_name(f".hos_harvest_rename_{uuid4().hex}.tmp")
        item.output_path.rename(temporary_path)
        temporary_paths.append((item, temporary_path, item.output_path.with_name(f"frame_{index:05d}.png")))
    for item, temporary_path, final_path in temporary_paths:
        temporary_path.rename(final_path)
        item.output_path = final_path


def _regenerate_outputs(
    video_path: Path,
    output_dir: Path,
    config: HarvestConfig,
    result: HarvestResult,
    cancel: Event,
    progress: ProgressCallback | None,
) -> HarvestResult:
    result.items = _existing_items(video_path, output_dir)
    if not result.items:
        return result
    result.reused = True
    if not config.dry_run:
        _renumber_items(result.items)
    if config.generate_board and not cancel.is_set() and not config.dry_run:
        if progress:
            progress(f"{video_path.name} — regenerating contact sheet", 0, 0)
        result.board_path = output_dir / "contact_sheet.jpg"
        make_contact_sheet([item.output_path for item in result.items], result.board_path, config.board_columns, config.max_image_width)
    if config.export_pureref and not cancel.is_set() and not config.dry_run:
        if progress:
            progress(f"{video_path.name} — exporting PureRef scene", 0, 0)
        try:
            result.pureref_path = export_scene(
                [item.output_path for item in result.items],
                output_dir / f"{video_path.stem}_harvest.pur",
                config.pureref_path,
            )
        except Exception as exc:  # noqa: BLE001 - optional integration must not lose harvested images
            result.errors.append(f"PureRef export failed: {exc}")
    if not config.dry_run and not cancel.is_set() and not result.errors:
        _write_completion_marker(video_path, output_dir, config)
    return result


def harvest_video(
    video_path: Path,
    config: HarvestConfig,
    cancel: Event | None = None,
    progress: ProgressCallback | None = None,
) -> HarvestResult:
    import cv2

    cancel = cancel or Event()
    output_dir = config.output_dir / video_path.stem
    result = HarvestResult(video_path, output_dir)
    if cancel.is_set():
        result.cancelled = True
        return result
    if config.skip_completed:
        marker_data = _read_completion_marker(output_dir)
        if marker_data is not None and _is_completed(video_path, output_dir, config):
            result.skipped = True
            if progress:
                progress(f"{video_path.name} — skipped (already completed)", 1, 1)
            return result
        if marker_data is not None and _processing_matches(video_path, marker_data, config):
            reused = _regenerate_outputs(video_path, output_dir, config, result, cancel, progress)
            if reused.reused:
                return reused
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise OSError(f"Could not open video: {video_path}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 30.0
    min_scene_len_frames = max(1, int(round(config.scene_length_seconds * fps)))
    if progress:
        progress(f"{video_path.name} — detecting scenes", 0, 0)
    try:
        scenes = detect_scenes(video_path, config.scene_threshold, min_scene_len_frames, cancel)
    except SceneDetectionCancelled:
        result.cancelled = True
        capture.release()
        return result
    if cancel.is_set():
        result.cancelled = True
        capture.release()
        return result
    try:
        total = len(scenes)
        samples_total = max(1, total * max(1, config.frames_per_scene))
        samples_done = 0
        if progress:
            progress(f"{video_path.name} — extracting images", 0, samples_total)
        for scene_index, (start, end) in enumerate(scenes):
            if cancel.is_set():
                break
            start_frame = start.get_frames()
            end_frame = max(start_frame, end.get_frames() - 1)
            count = max(1, config.frames_per_scene)
            if count == 1:
                frame_numbers = [start_frame + max(0, (end_frame - start_frame) // 2)]
            else:
                span = max(1, end_frame - start_frame)
                frame_numbers = [start_frame + round(span * i / (count - 1)) for i in range(count)]
            for frame_number in frame_numbers:
                if cancel.is_set():
                    break
                capture.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                ok, frame = capture.read()
                samples_done += 1
                if progress:
                    progress(f"{video_path.name} — extracting images", samples_done, samples_total)
                if not ok:
                    continue
                score = score_frame(frame)
                if score.sharpness < config.min_sharpness or score.contrast < config.min_contrast:
                    continue
                output_path = output_dir / f"frame_{len(result.items) + 1:05d}.png"
                if not config.dry_run:
                    save_frame(frame, output_path, config.png_compression, config.image_scale)
                result.items.append(HarvestItem(video_path, scene_index, frame_number, frame_number / fps, output_path, score))
        if not config.dry_run and config.increment > 1:
            if progress:
                progress(f"{video_path.name} — filtering images", 0, 0)
            kept = result.items[::config.increment]
            kept_ids = {id(item) for item in kept}
            for item in result.items:
                if id(item) not in kept_ids:
                    item.output_path.unlink(missing_ok=True)
            result.items = kept
        if not config.dry_run:
            _renumber_items(result.items)
        if cancel.is_set():
            result.cancelled = True
            return result
        if config.generate_board and result.items and not cancel.is_set() and not config.dry_run:
            if progress:
                progress(f"{video_path.name} — generating contact sheet", 0, 0)
            result.board_path = output_dir / "contact_sheet.jpg"
            make_contact_sheet([item.output_path for item in result.items], result.board_path, config.board_columns, config.max_image_width)
        if config.export_pureref and result.items and not cancel.is_set() and not config.dry_run:
            if progress:
                progress(f"{video_path.name} — exporting PureRef scene", 0, 0)
            try:
                result.pureref_path = export_scene(
                    [item.output_path for item in result.items],
                    output_dir / f"{video_path.stem}_harvest.pur",
                    config.pureref_path,
                )
            except Exception as exc:  # noqa: BLE001 - optional integration must not lose harvested images
                result.errors.append(f"PureRef export failed: {exc}")
        if not config.dry_run and not cancel.is_set() and not result.errors:
            _write_completion_marker(video_path, output_dir, config)
    finally:
        capture.release()
    return result


def harvest_folder(config: HarvestConfig, cancel: Event | None = None, progress: ProgressCallback | None = None) -> list[HarvestResult]:
    extensions = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
    videos = sorted(path for path in config.input_dir.iterdir() if path.suffix.lower() in extensions)
    cancel = cancel or Event()
    results = []
    for path in videos:
        if cancel.is_set():
            break
        results.append(harvest_video(path, config, cancel, progress))
        if cancel.is_set():
            break
    return results

