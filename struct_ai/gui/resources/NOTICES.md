# Third-party notices and distribution blockers

## OpenSeesPy 3.7.1.2

Read `licenses/OpenSeesPy-LICENSE.md`, copied from the distributed OpenSeesPy native
package. Research, education and internal use are permitted by that notice.
**Commercial redistribution needs a separate licence.** This prototype is not a
commercially redistributable installer until the project owner resolves that licence.
No release or installer is published by the M0b spike.

## Qt for Python / PySide6 Essentials / Shiboken 6.8.3

Used under the LGPL v3 alternative. Licence text is in `licenses/LGPL-3.0-only.txt`;
its referenced GPL v3 text is supplied alongside it. The application uses dynamically
linked Qt libraries in a replaceable onedir distribution. PyQt, GPL-only widget
libraries and QtWebEngine are not used. Verify all applicable LGPL notices, source
availability and relinking/replacement requirements before distribution; this file
is not a legal compliance certification. Source: https://code.qt.io/pyside/pyside-setup.git
and https://github.com/qt/qtbase/tree/v6.8.3 .

## pypdfium2 5.15.2 / PDFium and Pillow 11.3.0

PDF preview uses pypdfium2 and its PDFium binary, plus Pillow for image conversion. Their
installed distribution metadata and licence files are included with the frozen runtime in
`pypdfium2-5.15.2.dist-info/licenses/` and `pillow-11.3.0.dist-info/licenses/` respectively.
The pypdfium2 metadata lists BSD-3-Clause, Apache-2.0 and dependency licences; the Pillow
licence identifies MIT-CMU and includes its bundled library notices. Keep those complete files
with any redistributed runtime. Sources: https://github.com/pypdfium2-team/pypdfium2 and
https://github.com/python-pillow/Pillow . The separate vision model, if explicitly downloaded,
is obtained from Ollama and has its own licence; no model weights are bundled. A full release
licence review remains required.

## Inter

Bundled unmodified from Google Fonts, under SIL Open Font License 1.1. See
`fonts/OFL.txt` and `fonts/SOURCE.json` for source identity and exact content hashes.

## Application icon

The structural line icon is an original asset created for this project, offered under
CC0-1.0 (https://creativecommons.org/publicdomain/zero/1.0/). It is not a safety or
approval mark. This dedication does not license the rest of the application.

## Other dependencies

Pydantic: MIT; pytest: MIT; pytest-qt: MIT; ruff: MIT; PyInstaller: GPL v2 or later
with its bootloader distribution exception. Build/test packages are not application
features. Dependency metadata/licence notices are collected by the packaging spec.
A full dependency/release licence audit remains required before M14 distribution.
