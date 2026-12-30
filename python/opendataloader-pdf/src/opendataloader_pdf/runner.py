"""Run local PDF conversion through the native C API."""

import os
import sys
from codecs import getincrementaldecoder
from pathlib import Path

from opendataloader_pdf import _c_api

_LIBRARY_ENV_VAR = "OPENDATALOADER_PDF_LIBRARY"


class ConversionError(RuntimeError):
    """The native PDF conversion returned a failure status."""

    def __init__(self, returncode: int, stdout: str = "", stderr: str = ""):
        super().__init__(f"OpenDataLoader PDF conversion failed (status {returncode})")
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.output = stdout


def _library_path() -> Path:
    override = os.environ.get(_LIBRARY_ENV_VAR)
    if override:
        return Path(override).expanduser().absolute()
    return Path(__file__).with_name("libopendataloader-pdf.so")


def _write_stdout(data: bytes, decoder, *, final: bool = False) -> None:
    if hasattr(sys.stdout, "buffer"):
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
    else:
        sys.stdout.write(decoder.decode(data, final=final))
        sys.stdout.flush()


def run_native(args: list[str], quiet: bool = False, *, relay: bool = True) -> str:
    """Call the library in this process and return its UTF-8 output."""
    library = _library_path()
    stdout = bytearray()
    stderr = bytearray()
    combined = bytearray()
    streaming = relay and not quiet
    decoder = getincrementaldecoder("utf-8")(errors="replace")

    def receive(stream: int, data: bytes) -> None:
        (stdout if stream == 1 else stderr).extend(data)
        if streaming:
            combined.extend(data)
            _write_stdout(data, decoder)

    if not library.is_file():
        raise FileNotFoundError(
            f"Native library not found at {library}. Set {_LIBRARY_ENV_VAR} to its path."
        )
    status = _c_api.convert(library, args, receive)

    output = (combined if streaming else stdout).decode("utf-8", errors="replace")
    if streaming:
        _write_stdout(b"", decoder, final=True)
    if status:
        diagnostics = stderr.decode("utf-8", errors="replace")
        error = ConversionError(status, output, diagnostics)
        if not streaming:
            if output:
                error.add_note(f"Stdout: {output}")
            if diagnostics:
                error.add_note(f"Stderr: {diagnostics}")
        raise error
    if relay and quiet and stdout:
        _write_stdout(bytes(stdout), decoder, final=True)
    return output
