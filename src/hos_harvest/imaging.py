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
    from PIL import Image, ImageOps, ImageDraw

    if not paths:
        return
    thumb_width = max(1, width)
    thumbs = []
    for path in paths:
        with Image.open(path) as image:
            image = ImageOps.contain(image.convert("RGB"), (thumb_width, thumb_width))
            canvas = Image.new("RGB", (thumb_width, thumb_width), "#17191d")
            canvas.paste(image, ((thumb_width - image.width) // 2, (thumb_width - image.height) // 2))
            thumbs.append(canvas)
    rows = (len(thumbs) + columns - 1) // columns
    sheet = Image.new("RGB", (thumb_width * columns, thumb_width * rows), "#0d0f12")
    for index, thumb in enumerate(thumbs):
        sheet.paste(thumb, ((index % columns) * thumb_width, (index // columns) * thumb_width))
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, format="JPEG", quality=92, optimize=True)

