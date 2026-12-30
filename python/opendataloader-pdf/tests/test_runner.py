"""Exercise the direct native binding and the Python output adapter."""

import threading
from ctypes import POINTER, c_void_p, cast, create_string_buffer
from unittest.mock import MagicMock

import pytest

from opendataloader_pdf import ConversionError, runner


@pytest.fixture
def library_path(monkeypatch, tmp_path):
    library = tmp_path / "libopendataloader-pdf.so"
    library.touch()
    monkeypatch.setenv("OPENDATALOADER_PDF_LIBRARY", str(library))
    return library


def test_runs_export_on_calling_thread_and_releases_isolate(monkeypatch, library_path, tmp_path):
    caller = threading.get_ident()
    functions = MagicMock()
    monkeypatch.setattr(runner._c_api, "CDLL", lambda path: functions)
    monkeypatch.setattr(runner._c_api.tempfile, "gettempdir", lambda: str(tmp_path))

    def create_isolate(params, isolate, thread):
        assert params is None and isolate is None
        cast(thread, POINTER(c_void_p))[0] = 123
        return 0

    def convert(thread, argc, argv, temp_dir, receive):
        assert threading.get_ident() == caller
        assert thread.value == 123
        assert argc == 1 and argv[0] == "έγγραφο.pdf".encode()
        assert temp_dir == str(tmp_path).encode()
        data = create_string_buffer(b"native PDF output\n")
        receive(1, cast(data, c_void_p), len(data.value))
        return 0

    functions.graal_create_isolate.side_effect = create_isolate
    functions.opendataloader_pdf_convert_with_output.side_effect = convert
    functions.graal_tear_down_isolate.return_value = 0

    assert runner.run_native(["έγγραφο.pdf"], relay=False) == "native PDF output\n"
    functions.graal_tear_down_isolate.assert_called_once()
    assert functions.graal_tear_down_isolate.call_args.args[0].value == 123


def test_unicode_streaming_handles_split_bytes(monkeypatch, library_path, capsys):
    def convert(library, args, receive):
        for chunk in (b"\xc3", b"\xa9", b"\n"):
            receive(1, chunk)
        receive(2, b"diagnostic\n")
        return 0

    monkeypatch.setattr(runner._c_api, "convert", convert)
    assert runner.run_native(["test.pdf"]) == "é\ndiagnostic\n"
    assert capsys.readouterr().out == "é\ndiagnostic\n"


def test_streamed_failure_does_not_repeat_output(monkeypatch, library_path, capsys):
    def convert(library, args, receive):
        receive(2, b"diagnostic\n")
        return 2

    monkeypatch.setattr(runner._c_api, "convert", convert)
    with pytest.raises(ConversionError, match="status 2"):
        runner.run_native(["test.pdf"])
    printed = capsys.readouterr()
    assert printed.out == "diagnostic\n"
    assert printed.err == ""


def test_relay_exception_propagates_after_isolate_cleanup(monkeypatch, library_path):
    functions = MagicMock()
    monkeypatch.setattr(runner._c_api, "CDLL", lambda path: functions)
    functions.graal_create_isolate.return_value = 0
    functions.graal_tear_down_isolate.return_value = 0

    def convert(thread, argc, argv, temp_dir, receive):
        data = create_string_buffer(b"output")
        receive(1, cast(data, c_void_p), len(data.value))
        return 0

    def broken_stdout(*args):
        raise BrokenPipeError("pipe closed")

    functions.opendataloader_pdf_convert_with_output.side_effect = convert
    monkeypatch.setattr(runner, "_write_stdout", broken_stdout)
    with pytest.raises(BrokenPipeError, match="pipe closed"):
        runner.run_native(["test.pdf"])
    functions.graal_tear_down_isolate.assert_called_once()


def test_finds_library_beside_module(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENDATALOADER_PDF_LIBRARY", raising=False)
    monkeypatch.setattr(runner, "__file__", str(tmp_path / "runner.py"))

    assert runner._library_path() == tmp_path / "libopendataloader-pdf.so"


def test_resolves_relative_library_path_with_spaces_and_unicode(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENDATALOADER_PDF_LIBRARY", "Στράτος folder/libopendataloader-pdf.so")

    assert runner._library_path() == tmp_path / "Στράτος folder" / "libopendataloader-pdf.so"
