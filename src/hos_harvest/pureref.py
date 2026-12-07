from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

MAX_COMMAND_CHARS = 24000


def find_pureref() -> Path | None:
    candidates: list[Path] = []
    on_path = shutil.which("PureRef.exe") or shutil.which("PureRef")
    if on_path:
        candidates.append(Path(on_path))

    for variable in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.environ.get(variable)
        if root:
            base = Path(root)
            candidates.extend((
                base / "PureRef" / "PureRef.exe",
                base / "Programs" / "PureRef" / "PureRef.exe",
            ))

    seen: set[Path] = set()
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.is_file():
            return candidate
    return None


def export_scene(image_paths: list[Path], scene_path: Path, executable: Path | None = None) -> Path:
    executable = executable or find_pureref()
    if executable is None:
        raise FileNotFoundError("PureRef.exe was not found. Install PureRef or add it to PATH.")
    if not image_paths:
        raise ValueError("No images were available for the PureRef scene.")

    def command_path(path: Path) -> str:
        return str(path).replace(",", ",,")

    scene_path.parent.mkdir(parents=True, exist_ok=True)

    encoded_paths = [command_path(path) for path in image_paths]
    batches: list[list[str]] = []
    current: list[str] = []
    current_length = 0
    for encoded_path in encoded_paths:
        added_length = len(encoded_path) + (1 if current else 0)
        if current and current_length + added_length > MAX_COMMAND_CHARS:
            batches.append(current)
            current = []
            current_length = 0
        current.append(encoded_path)
        current_length += len(encoded_path) + (1 if len(current) > 1 else 0)
    if current:
        batches.append(current)

    scene_arg = command_path(scene_path)
    for batch_index, batch in enumerate(batches):
        commands = []
        if batch_index > 0:
            commands.extend(("-c", f"load;{scene_arg}"))
        commands.extend(("-c", f"load;{','.join(batch)}"))
        commands.extend(("-c", f"save;{scene_arg}", "-c", "exit"))
        subprocess.run([str(executable), *commands], check=True, timeout=120)
    return scene_path
