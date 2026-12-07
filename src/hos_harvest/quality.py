from __future__ import annotations

from .models import FrameScore


def score_frame(frame) -> FrameScore:
    """Return Laplacian variance (sharpness) and grayscale standard deviation."""
    import cv2

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    contrast = float(gray.std())
    return FrameScore(sharpness=sharpness, contrast=contrast)

