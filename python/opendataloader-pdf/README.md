# OpenDataLoader PDF Python wrapper

The wrapper uses Python 3.14 and calls the OpenDataLoader PDF C API on Linux.
The distribution wheel contains `libopendataloader-pdf.so` and the GraalVM
runtime libraries beside the Python source. A source checkout can use an
existing library through `OPENDATALOADER_PDF_LIBRARY`.

From the repository root, run `just capi-compile` to build the library.
`just python-test` runs both Python test suites against that build. Set
`OPENDATALOADER_PDF_LIBRARY` to test a different build.

Run `just python-build` from the repository root after building the C API.
The recipe builds both wheels with `uv build` and writes them to `dist/python`.
