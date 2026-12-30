"""The library returns stdout and the Python CLI relays it (issue #572)."""

import os

import pytest

from opendataloader_pdf import ConversionError, convert, runner, wrapper

LOG = "log line of the stand-in"
RESULT = "result line of the stand-in"


@pytest.fixture
def stand_in(monkeypatch, tmp_path):
    library = tmp_path / "libopendataloader-pdf.so"
    library.touch()
    monkeypatch.setenv("OPENDATALOADER_PDF_LIBRARY", str(library))
    monkeypatch.delenv("ODL_TEST_EXIT_CODE", raising=False)

    def invoke(library_path, args, receive):
        assert library_path == library
        receive(2, f"{LOG}\n".encode())
        receive(1, f"{RESULT}\n".encode())
        return int(os.environ.get("ODL_TEST_EXIT_CODE", "0"))

    monkeypatch.setattr(runner._c_api, "convert", invoke)


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_returns_the_cli_stdout(stand_in, capfd, quiet):
    returned = convert(input_path="doc.pdf", quiet=quiet)
    capfd.readouterr()
    assert (
        returned == RESULT + "\n"
    ), f"convert() did not return the CLI's stdout (quiet={quiet}): {returned!r}"


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_writes_nothing_to_the_console(stand_in, capfd, quiet):
    convert(input_path="doc.pdf", quiet=quiet)
    captured = capfd.readouterr()
    assert (captured.out, captured.err) == ("", ""), (
        f"convert() wrote to the console (quiet={quiet}): "
        f"stdout={captured.out!r} stderr={captured.err!r}"
    )


def test_cli_with_quiet_prints_the_cli_stdout_once(stand_in, capfd):
    assert wrapper.main(["doc.pdf", "--quiet"]) is None
    captured = capfd.readouterr()
    assert captured.out == RESULT + "\n"
    assert captured.err == ""


def test_cli_without_quiet_prints_the_cli_output_once(stand_in, capfd):
    assert wrapper.main(["doc.pdf"]) is None
    captured = capfd.readouterr()
    assert captured.out.count(RESULT) == 1
    assert captured.out.count(LOG) == 1


@pytest.mark.parametrize("quiet", [True, False])
def test_cli_propagates_the_conversion_error(stand_in, capfd, monkeypatch, quiet):
    monkeypatch.setenv("ODL_TEST_EXIT_CODE", "3")
    argv = ["doc.pdf", "--quiet"] if quiet else ["doc.pdf"]
    with pytest.raises(ConversionError, match="status 3") as raised:
        wrapper.main(argv)
    assert raised.value.returncode == 3
    assert LOG in raised.value.stderr
    assert capfd.readouterr().err == ""


def test_deprecated_run_with_debug_prints_the_cli_output(stand_in, capfd):
    with pytest.warns(DeprecationWarning):
        wrapper.run("doc.pdf", debug=True)
    captured = capfd.readouterr()
    assert captured.out.count(RESULT) == 1
    assert captured.out.count(LOG) == 1


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_failure_raises_with_the_cli_stdout(stand_in, monkeypatch, quiet):
    monkeypatch.setenv("ODL_TEST_EXIT_CODE", "3")
    with pytest.raises(ConversionError) as raised:
        convert(input_path="doc.pdf", quiet=quiet)
    assert raised.value.returncode == 3
    assert RESULT in raised.value.output


@pytest.fixture(params=["exit-code", "missing-library"])
def failure(request, stand_in, monkeypatch, tmp_path):
    if request.param == "exit-code":
        monkeypatch.setenv("ODL_TEST_EXIT_CODE", "3")
        return ConversionError, ("status 3", LOG)
    monkeypatch.setenv("OPENDATALOADER_PDF_LIBRARY", str(tmp_path / "missing"))
    return FileNotFoundError, ("Native library not found",)


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_failure_writes_nothing_to_the_console(failure, capfd, quiet):
    error_type, _texts = failure
    with pytest.raises(error_type):
        convert(input_path="doc.pdf", quiet=quiet)
    captured = capfd.readouterr()
    assert (captured.out, captured.err) == ("", ""), (
        f"convert() wrote to the console on a failure (quiet={quiet}): "
        f"stdout={captured.out!r} stderr={captured.err!r}"
    )


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_failure_keeps_the_message_in_the_error(failure, capfd, quiet):
    error_type, texts = failure
    with pytest.raises(error_type) as raised:
        convert(input_path="doc.pdf", quiet=quiet)
    capfd.readouterr()
    diagnostic = "\n".join([str(raised.value), *getattr(raised.value, "__notes__", [])])
    missing = [text for text in texts if text not in diagnostic]
    assert not missing, (
        f"the error of convert() does not have the failure message (quiet={quiet}): "
        f"missing={missing!r} diagnostic={diagnostic!r}"
    )


@pytest.mark.parametrize("quiet", [True, False])
def test_cli_propagates_the_missing_library_error(capfd, monkeypatch, tmp_path, quiet):
    monkeypatch.setenv("OPENDATALOADER_PDF_LIBRARY", str(tmp_path / "missing"))
    argv = ["doc.pdf", "--quiet"] if quiet else ["doc.pdf"]
    with pytest.raises(FileNotFoundError, match="Native library not found"):
        wrapper.main(argv)
    assert capfd.readouterr().err == ""
