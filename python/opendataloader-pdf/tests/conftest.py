import shutil
from pathlib import Path

import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    skip_hybrid = pytest.mark.skip(reason="Hybrid mode is outside the local test scope")
    for item in items:
        module = item.path.stem
        if (
            module.startswith("test_hybrid_")
            or module == "test_review683_windows_end"
            or (module in {"test_cli_options", "test_native_options"} and "hybrid" in item.name)
        ):
            item.add_marker(skip_hybrid)


@pytest.fixture
def input_pdf():
    return Path(__file__).resolve().parents[3] / "samples" / "pdf" / "1901.03003.pdf"


@pytest.fixture
def output_dir():
    path = (
        Path(__file__).resolve().parents[3]
        / "python"
        / "opendataloader-pdf"
        / "tests"
        / "temp"
    )
    path.mkdir(exist_ok=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)
