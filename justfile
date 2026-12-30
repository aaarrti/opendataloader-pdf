set shell := ["zsh", "-cu"]

# Run the core and CLI JUnit tests on the JVM.
test *args:
    ./java/gradlew -p java --exclude-task :opendataloader-pdf-c-api:test test {{args}}

# Build the native CLI with GraalVM 25. Run this recipe yourself.
native-compile *args:
    ./java/gradlew -p java :opendataloader-pdf-cli:nativeCompile {{args}}

# Build the Linux C API shared library with GraalVM 25. Run this recipe yourself.
[positional-arguments]
capi-compile *args:
    ./java/gradlew -p java :opendataloader-pdf-c-api:nativeCompile "$@"




# Run both Python suites against the existing C API shared library.
[positional-arguments]
[script("zsh")]
python-test *args:
    library=${OPENDATALOADER_PDF_LIBRARY:-$PWD/java/opendataloader-pdf-c-api/build/native/nativeCompile/libopendataloader-pdf.so}
    export OPENDATALOADER_PDF_LIBRARY=${library:a}
    if [[ ! -f "$OPENDATALOADER_PDF_LIBRARY" ]]; then
        print -u2 -r -- "Shared library not found at $OPENDATALOADER_PDF_LIBRARY. Run just capi-compile or set OPENDATALOADER_PDF_LIBRARY."
        exit 1
    fi

    result=0
    uv run --locked --directory python/opendataloader-pdf pytest tests "$@"
    uv run --locked --directory python/opendataloader-pdf-mcp pytest tests "$@"
