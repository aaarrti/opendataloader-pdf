"""An interrupt ends a bounded streaming run at once.

Without a timeout, a KeyboardInterrupt in run_native(quiet=False) ends the call at once. With a
timeout, it must do the same, also while the native process prints nothing: the caller set the bound so that
the call does not hang. A stand-in executable prints one line and then waits, like a stuck JVM.
The interrupt goes to the Python process only, as from `kill -INT` or a signal handler. With a
timeout, also an infinite one, the native process is killed too.
"""

import os
import signal
import subprocess
import sys
import textwrap

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="the CLI stand-in is a shell script"
)

CLI = "#!/usr/bin/env zsh\nprint -r -- 'stand-in started'\nexec sleep 60\n"

CHILD = textwrap.dedent(
    """\
    import sys
    from opendataloader_pdf import runner
    kwargs = {} if sys.argv[1] == "none" else {"timeout": float(sys.argv[1])}
    runner.run_native(["input.pdf"], quiet=False, **kwargs)
    """
)


@pytest.mark.parametrize("timeout", ["none", "60", "inf"])
def test_interrupt_ends_a_streaming_run_at_once(tmp_path, timeout):
    binary = tmp_path / "opendataloader-pdf"
    binary.write_text(CLI)
    binary.chmod(0o755)
    env = dict(os.environ, OPENDATALOADER_PDF_BINARY=str(binary))

    child = subprocess.Popen(
        [sys.executable, "-c", CHILD, timeout],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        first = child.stdout.readline()
        assert b"stand-in started" in first, child.stderr.read().decode(errors="replace")
        os.kill(child.pid, signal.SIGINT)  # the Python process only, not the stand-in
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pytest.fail(f"run_native(timeout={timeout}) did not end within 5 s after SIGINT")
        assert b"KeyboardInterrupt" in child.stderr.read()
        if timeout != "none":
            # The stand-in is gone before the kill below: nothing is left in its group.
            with pytest.raises(ProcessLookupError):
                os.killpg(child.pid, 0)
    finally:
        try:
            os.killpg(child.pid, signal.SIGKILL)  # the stand-in is in the same group
        except ProcessLookupError:
            pass
        child.wait()
