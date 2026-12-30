"""Verify that the native CLI accepts the hybrid flags exposed by Python."""

import json

import pytest

from opendataloader_pdf.cli_options_generated import CLI_OPTIONS
from opendataloader_pdf.runner import run_native


@pytest.fixture(scope="module")
def native_option_names():
    exported = json.loads(run_native(["--export-options"], quiet=True))
    return {option["name"] for option in exported["options"]}


def test_native_cli_exports_all_hybrid_options(native_option_names):
    hybrid_options = {option["name"] for option in CLI_OPTIONS if option["name"].startswith("hybrid")}
    assert hybrid_options - native_option_names == set()
