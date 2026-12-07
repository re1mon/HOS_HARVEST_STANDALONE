from __future__ import annotations

from pathlib import Path


def save_frame(frame, path: Path, compression: int, scale: float = 1.0) -> None:
    import cv2

    path.parent.mkdir(parents=True, exist_ok=True)
    if scale != 1.0:
        height, width = frame.shape[:2]
        frame = cv2.resize(frame, (max(1, int(width * scale)), max(1, int(height * scale))), interpolation=cv2.INTER_AREA)
    ok = cv2.imwrite(str(path), frame, [cv2.IMWRITE_PNG_COMPRESSION, compression])
    if not ok:
        raise OSError(f"Could not write image: {path}")


def make_contact_sheet(paths: list[Path], output: Path, columns: int, width: int) -> None:
    from PIL import Image

    if not paths:
        return
    thumb_width = max(1, width)
    thumbs = []
    for path in paths:
        with Image.open(path) as image:
            image = image.convert("RGB")
            scale = min(thumb_width / image.width, thumb_width / image.height)
            size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
            thumbs.append(image.resize(size, Image.Resampling.LANCZOS))

    rows = [thumbs[index:index + columns] for index in range(0, len(thumbs), columns)]
    row_heights = [max(thumb.height for thumb in row) for row in rows]
    sheet = Image.new("RGB", (thumb_width * columns, sum(row_heights)), "#0d0f12")
    y = 0
    for row, row_height in zip(rows, row_heights):
        for column, thumb in enumerate(row):
            sheet.paste(thumb, (column * thumb_width, y))
        y += row_height
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, format="JPEG", quality=92, optimize=True)

