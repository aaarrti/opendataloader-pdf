set shell := ["zsh", "-cu"]

# Run the Java JUnit tests on the JVM.
test *args:
    ./java/gradlew -p java test {{args}}

# Build the native CLI with GraalVM 25. Run this recipe yourself.
native-compile *args:
    ./java/gradlew -p java :opendataloader-pdf-cli:nativeCompile {{args}}

# Run both Python suites against the existing native CLI.
[script("zsh")]
python-test *args:
    binary=${OPENDATALOADER_PDF_BINARY:-$PWD/java/opendataloader-pdf-cli/build/native/nativeCompile/opendataloader-pdf{{ if os() == "windows" { ".exe" } else { "" } }}}
    export OPENDATALOADER_PDF_BINARY=${binary:a}
    if [[ ! -x "$OPENDATALOADER_PDF_BINARY" ]]; then
        print -u2 -r -- "Native CLI executable not found or not executable at $OPENDATALOADER_PDF_BINARY. Run just native-compile or set OPENDATALOADER_PDF_BINARY."
        exit 1
    fi

    result=0
    uv run --locked --directory python/opendataloader-pdf pytest tests {{args}} || result=$?
    uv run --locked --directory python/opendataloader-pdf-mcp pytest tests {{args}} || result=$?
    exit "$result"
