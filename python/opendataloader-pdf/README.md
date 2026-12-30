# OpenDataLoader PDF Python wrapper

The Python wrapper uses the native OpenDataLoader PDF CLI. Place the executable
beside `opendataloader_pdf/__init__.py` as `opendataloader-pdf` on Linux and macOS
or `opendataloader-pdf.exe` on Windows. Alternatively, set
`OPENDATALOADER_PDF_BINARY` to the executable's path. Keep any shared libraries
from the native build beside the executable.

From the repository root, `just test-python` runs both Python test suites using
the CLI in Gradle's `build/native/nativeCompile` output. Set
`OPENDATALOADER_PDF_BINARY` before running the recipe to test a different build.
