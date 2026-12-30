# OpenDataLoader PDF Python wrapper

The Python wrapper calls the OpenDataLoader PDF C API in-process on Linux. Place
`libopendataloader-pdf.so` beside `opendataloader_pdf/__init__.py` or set
`OPENDATALOADER_PDF_LIBRARY` to its absolute path. Keep the shared libraries
from the native build together in the same directory.

From the repository root, run `just capi-compile` to build the library.
`just python-test` runs both Python test suites against that build. Set
`OPENDATALOADER_PDF_LIBRARY` to test a different build.
