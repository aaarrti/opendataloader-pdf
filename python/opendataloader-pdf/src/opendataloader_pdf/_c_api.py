"""Bind the OpenDataLoader PDF C API with ctypes."""

import os
import tempfile
from collections.abc import Callable
from ctypes import CDLL, CFUNCTYPE, POINTER, byref, c_char_p, c_int, c_void_p, string_at
from pathlib import Path

_OutputCallback = CFUNCTYPE(None, c_int, c_void_p, c_int)


def convert(
    library_path: Path,
    args: list[str],
    receive: Callable[[int, bytes], None],
) -> int:
    library = CDLL(str(library_path))
    try:
        call = library.opendataloader_pdf_convert_with_output
        create_isolate = library.graal_create_isolate
        tear_down = library.graal_tear_down_isolate
    except AttributeError as error:
        raise OSError(
            f"{library_path} does not expose the current C API. Rebuild with just capi-compile."
        ) from error

    create_isolate.argtypes = [c_void_p, POINTER(c_void_p), POINTER(c_void_p)]
    create_isolate.restype = c_int
    call.argtypes = [c_void_p, c_int, POINTER(c_char_p), c_char_p, _OutputCallback]
    call.restype = c_int
    tear_down.argtypes = [c_void_p]
    tear_down.restype = c_int

    encoded_args = [os.fsdecode(arg).encode("utf-8") for arg in args]
    if any(b"\0" in arg for arg in encoded_args):
        raise ValueError("Conversion arguments cannot contain NUL bytes")
    argv = (c_char_p * len(encoded_args))(*encoded_args)
    temp_dir = tempfile.gettempdir().encode("utf-8")
    callback_errors: list[BaseException] = []

    @_OutputCallback
    def callback(stream, address, length):
        # ctypes callbacks cannot propagate Python exceptions through C.
        try:
            if not callback_errors:
                receive(stream, string_at(address, length))
        except BaseException as error:
            callback_errors.append(error)

    thread = c_void_p()
    status = create_isolate(None, None, byref(thread))
    if status:
        raise OSError(f"GraalVM could not create the conversion isolate (status {status})")
    try:
        result = call(thread, len(argv), argv, temp_dir, callback)
    finally:
        teardown_status = tear_down(thread)
    if callback_errors:
        raise callback_errors[0]
    if teardown_status:
        raise OSError(f"GraalVM could not release the conversion isolate (status {teardown_status})")
    return result
