"""The library API returns the CLI output; only the bundled CLI writes it to the console.

Issue #572: run_native both returned the CLI's stdout and wrote it to the console,
and convert() used it, so a library call wrote to the caller's console and
returned None. convert() now returns the CLI's stdout and writes nothing to
the console, with or without quiet, as convert() of the Node package does. On
a failure, the message goes into the notes of the raised error. The bundled
CLI and the deprecated run() keep their console output.

A stand-in executable writes one log line to stderr and one result line to
stdout, as the CLI does. capfd checks the file descriptors, so a write by the
child process to the console is found too.
"""

import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest

from opendataloader_pdf import convert, wrapper

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="the CLI stand-in is a shell script"
)

LOG = "log line of the stand-in"
RESULT = "result line of the stand-in"

CLI = textwrap.dedent(f"""\
    #!/usr/bin/env zsh
    echo '{LOG}' >&2
    echo '{RESULT}'
    exit "${{ODL_TEST_EXIT_CODE:-0}}"
    """)


@pytest.fixture
def stand_in(monkeypatch, tmp_path):
    binary = tmp_path / "opendataloader-pdf"
    binary.write_text(CLI)
    binary.chmod(0o755)
    monkeypatch.setenv("OPENDATALOADER_PDF_BINARY", str(binary))
    monkeypatch.delenv("ODL_TEST_EXIT_CODE", raising=False)
    return binary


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
    assert wrapper.main(["doc.pdf", "--quiet"]) == 0
    captured = capfd.readouterr()
    assert captured.out == RESULT + "\n"
    assert captured.err == ""


def test_cli_without_quiet_prints_the_cli_output_once(stand_in, capfd):
    assert wrapper.main(["doc.pdf"]) == 0
    captured = capfd.readouterr()
    assert captured.out.count(RESULT) == 1
    assert captured.out.count(LOG) == 1


@pytest.mark.parametrize("quiet", [True, False])
def test_cli_returns_the_exit_code_of_the_cli(stand_in, capfd, monkeypatch, quiet):
    monkeypatch.setenv("ODL_TEST_EXIT_CODE", "3")
    argv = ["doc.pdf", "--quiet"] if quiet else ["doc.pdf"]
    assert wrapper.main(argv) == 3
    assert "Error running opendataloader-pdf CLI." in capfd.readouterr().err


def test_deprecated_run_with_debug_prints_the_cli_output(stand_in, capfd):
    with pytest.warns(DeprecationWarning):
        wrapper.run("doc.pdf", debug=True)
    captured = capfd.readouterr()
    assert captured.out.count(RESULT) == 1
    assert captured.out.count(LOG) == 1


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_failure_raises_with_the_cli_stdout(stand_in, monkeypatch, quiet):
    monkeypatch.setenv("ODL_TEST_EXIT_CODE", "3")
    with pytest.raises(subprocess.CalledProcessError) as raised:
        convert(input_path="doc.pdf", quiet=quiet)
    assert raised.value.returncode == 3
    assert RESULT in raised.value.output


SLEEPING_CLI = "#!/usr/bin/env zsh\nexec sleep 30\n"


@pytest.fixture(params=["exit-code", "missing-binary", "timeout"])
def failure(request, stand_in, monkeypatch, tmp_path):
    """A convert() call that fails: the CLI exits with code 3, the executable is missing,
    or the CLI does not end before the timeout.

    Returns the kind, the error type, the extra options of convert(), and the
    texts that the failure message contains.
    """
    kind = request.param
    if kind == "exit-code":
        monkeypatch.setenv("ODL_TEST_EXIT_CODE", "3")
        return (
            kind,
            subprocess.CalledProcessError,
            {},
            (
                "Error running opendataloader-pdf CLI.",
                "Return code: 3",
                LOG,
            ),
        )
    if kind == "missing-binary":
        monkeypatch.setenv("OPENDATALOADER_PDF_BINARY", str(tmp_path / "missing"))
        return kind, FileNotFoundError, {}, ("Native CLI executable not found",)
    stand_in.write_text(SLEEPING_CLI)
    return kind, subprocess.TimeoutExpired, {"timeout": 0.5}, ("timed out after 0.5s",)


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_failure_writes_nothing_to_the_console(failure, capfd, quiet):
    kind, error_type, options, _texts = failure
    with pytest.raises(error_type):
        convert(input_path="doc.pdf", quiet=quiet, **options)
    captured = capfd.readouterr()
    assert (captured.out, captured.err) == ("", ""), (
        f"convert() wrote to the console on a failure ({kind}, quiet={quiet}): "
        f"stdout={captured.out!r} stderr={captured.err!r}"
    )


@pytest.mark.parametrize("quiet", [True, False])
def test_convert_failure_keeps_the_message_in_the_error(failure, capfd, quiet):
    kind, error_type, options, texts = failure
    with pytest.raises(error_type) as raised:
        convert(input_path="doc.pdf", quiet=quiet, **options)
    capfd.readouterr()
    notes = "\n".join(getattr(raised.value, "__notes__", []))
    missing = [text for text in texts if text not in notes]
    assert not missing, (
        f"the error of convert() does not have the failure message ({kind}, quiet={quiet}): "
        f"missing={missing!r} notes={notes!r}"
    )


@pytest.mark.parametrize("quiet", [True, False])
def test_cli_without_binary_prints_the_message(capfd, monkeypatch, tmp_path, quiet):
    monkeypatch.setenv("OPENDATALOADER_PDF_BINARY", str(tmp_path / "missing"))
    argv = ["doc.pdf", "--quiet"] if quiet else ["doc.pdf"]
    assert wrapper.main(argv) == 1
    assert "Native CLI executable not found" in capfd.readouterr().err


WAITING_CLI = '#!/usr/bin/env zsh\n: > "$ODL_TEST_READY"\nexec sleep 60\n'

CHILD = textwrap.dedent("""\
    import sys
    from opendataloader_pdf import convert
    convert(input_path="doc.pdf", timeout=float(sys.argv[1]))
    """)


@pytest.mark.parametrize("timeout", ["60", "inf"])
def test_an_interrupt_ends_convert_and_the_cli(tmp_path, timeout):
    """A JVM that prints nothing and waits: an interrupt of the Python process
    ends convert() at once, and the native process does not stay."""
    binary = tmp_path / "opendataloader-pdf"
    binary.write_text(WAITING_CLI)
    binary.chmod(0o755)
    ready = tmp_path / "ready"
    env = dict(os.environ, OPENDATALOADER_PDF_BINARY=str(binary), ODL_TEST_READY=str(ready))

    child = subprocess.Popen(
        [sys.executable, "-c", CHILD, timeout],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        deadline = time.monotonic() + 10
        while not ready.exists():
            if child.poll() is not None or time.monotonic() > deadline:
                pytest.fail(
                    "the CLI stand-in did not start: "
                    + child.stderr.read().decode(errors="replace")
                )
            time.sleep(0.05)
        os.kill(child.pid, signal.SIGINT)  # the Python process only, not the stand-in
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pytest.fail(f"convert(timeout={timeout}) did not end within 5 s after SIGINT")
        assert b"KeyboardInterrupt" in child.stderr.read()
        with pytest.raises(ProcessLookupError):
            os.killpg(child.pid, 0)  # nothing is left in the group of the child
    finally:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait()
