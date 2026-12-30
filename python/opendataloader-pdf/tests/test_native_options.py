"""Verify that the shared library and Python expose the same local options."""

import json

import pytest

from opendataloader_pdf.cli_options_generated import CLI_OPTIONS
from opendataloader_pdf.runner import run_native


@pytest.fixture(scope="module")
def native_option_names():
    exported = json.loads(run_native(["--export-options"], quiet=True))
    return {option["name"] for option in exported["options"]}


def test_native_options_match_python(native_option_names):
    assert native_option_names == {option["name"] for option in CLI_OPTIONS}
