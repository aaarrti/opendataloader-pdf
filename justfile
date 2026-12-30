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



[script("zsh")]
python-init:
    cd python/opendataloader-pdf
    uv sync --dev
    cd ../..
    cd python/opendataloader-pdf-mcp
    uv sync --dev
    cd
    
    

# Build Python wheels with the existing Linux C API library.
[positional-arguments]
[script("zsh", "-eu")]
python-build output="dist/python":
    project="$PWD/python/opendataloader-pdf"
    mcp_project="$PWD/python/opendataloader-pdf-mcp"
    library=${OPENDATALOADER_PDF_LIBRARY:-$PWD/java/opendataloader-pdf-c-api/build/native/nativeCompile/libopendataloader-pdf.so}
    library=${library:a}
    output=${1:a}
    if [[ $OSTYPE != linux* || ! -f "$library" ]]; then
        print -u2 -r -- "A Linux C API library is required at $library. Run just capi-compile or set OPENDATALOADER_PDF_LIBRARY."
        exit 1
    fi

    staging=$(mktemp -d)
    trap 'rm -rf -- "$staging"' EXIT
    stage_project="$staging/project"
    for source in "$project/pyproject.toml" "$project/README.md" "$project/LICENSE" "$project/NOTICE" "$project"/THIRD_PARTY/**/*(-.N) "$project"/src/**/*(-.N); do
        case ${source:t} in
            (*.so | *.so.*) continue ;;
        esac
        target="$stage_project/${source#"$project"/}"
        mkdir -p -- "${target:h}"
        ln -s -- "${source:A}" "$target"
    done

    module="$stage_project/src/opendataloader_pdf"
    ln -s -- "${library:A}" "$module/libopendataloader-pdf.so"
    for runtime in "${library:h}"/*.so*(-.N); do
        [[ "$runtime" == "$library" || ${runtime:t} == libopendataloader-pdf.so ]] && continue
        ln -s -- "${runtime:A}" "$module/${runtime:t}"
    done

    wheels="$staging/wheels"
    uv build --wheel --out-dir "$wheels" "$stage_project"
    uv build --wheel --out-dir "$wheels" "$mcp_project"
    uv run --locked --isolated --only-group build --directory "$project" wheel tags \
        --remove --platform-tag="linux_$(uname -m)" "$wheels"/*.whl
    mkdir -p -- "$output"
    mv -- "$wheels"/*.whl "$output/"
    print -r -- "Python wheels written to $output"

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

# Remove repository-local build outputs, Python environments, and caches.
[script("zsh", "-eu")]
clean:
    rm -rf -- build dist tmp temp pytest-of-*(N)
    rm -rf -- .gradle .cache .uv-cache .pytest_cache .mypy_cache .ruff_cache __pycache__ htmlcov
    rm -f -- .coverage .coverage.*(N)
    rm -rf -- java/{build,target,.gradle} java/opendataloader-pdf-{cli,core,c-api}/{build,target,.gradle}

    for project in python/opendataloader-pdf python/opendataloader-pdf-mcp; do
        rm -rf -- "$project"/{build,dist,tmp,temp,.venv,.cache,.uv-cache,.eggs,htmlcov}
        rm -rf -- "$project"/**/{__pycache__,.pytest_cache,.mypy_cache,.ruff_cache,pytest-of-*,*.egg-info}(N)
        rm -f -- "$project"/**/{*.py[co],.coverage,.coverage.*}(N)
    done

    rm -f -- python/opendataloader-pdf/src/opendataloader_pdf/{*.so,*.so.*}(N)
