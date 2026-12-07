# Houdini TOP HARVEST source audit

Source inspected: `D:\_Houdini\SIDEFX\IntroToPdg\PySceneDetect_Run\to_share\TOP_HARVEST_portable.hiplc`

Observed pipeline order:

1. PySceneDetect's `detect-adaptive` command generates scene PNGs.
2. OpenCV reads the generated images in grayscale.
3. Sharpness is `cv2.Laplacian(gray, cv2.CV_64F).var()`.
4. Contrast is `gray.std()`.
5. Images pass only when both values meet their thresholds.
6. Increment reduction keeps every Nth remaining image.
7. Images are renamed sequentially and contact sheets are generated with ImageMagick.

Observed control defaults:

| Control | Value |
| --- | ---: |
| Scene length | 4 seconds |
| Scene threshold | 3.5 |
| Image scale | 0.5 |
| Image compression | 6 |
| Images per scene | 1 |
| Sharpness threshold | 3 |
| Contrast threshold | 2 |
| Increment | 4 |
| Board columns | 10 |
| Max width per image | 256 |

The standalone engine uses PySceneDetect's `AdaptiveDetector` equivalent and
reproduces the scoring formulas and staged selection concept. It still needs a
fixture-based comparison of actual frames, file names, and board layouts against
the command-line executable. The threshold is adaptive-detector sensitivity, not
the 0–255 content-detector threshold used by a different PySceneDetect detector.
