# HOS HARVEST third-party notices

HOS HARVEST application code is released under the MIT License in `LICENSE`.
Third-party components remain under their own licenses. The exact versions
used for the v1.0.2 Windows build are recorded in
`licenses/DEPENDENCY_VERSIONS.txt`.

HOS HARVEST bundles third-party components when packaged with PyInstaller. Keep
this notice and the `licenses/` directory beside the portable application.

| Component | Purpose | License / source |
| --- | --- | --- |
| PySide6 / Qt for Python 6.12.1 | Desktop interface | LGPL/GPL or commercial Qt terms — see `licenses/Qt-LICENSE-NOTICE.txt` and https://www.qt.io/licensing/ |
| OpenCV / opencv-python 5.1.0.95 | Video decoding and image metrics | Apache 2.0 / bundled third-party notices — see the package notices and https://opencv.org/license/ |
| PySceneDetect 0.7.4 | Adaptive scene detection | BSD 3-Clause — see `licenses/PySceneDetect-BSD-3-Clause.txt` and https://www.scenedetect.com/copyright/ |
| Pillow 12.3.0 | Contact-sheet image processing | MIT-CMU — https://github.com/python-pillow/Pillow/blob/main/LICENSE |
| NumPy 2.2.6 | Numeric dependency of media stack | BSD 3-Clause — see the NumPy license text and https://numpy.org/doc/stable/license.html |
| PyInstaller 6.22.3 | Windows packaging only | GPL with exception — https://pyinstaller.org/en/stable/license.html |

The Windows ZIP includes this notice and the `licenses/` directory. OpenCV and
NumPy package license files are copied from the build environment; Qt/PySide6
licensing is documented with the official Qt source links above.

