# OpenDataLoader PDF C API

Run `just capi-compile` from the repository root with GraalVM 25 on Linux.
Gradle writes `libopendataloader-pdf.so`, its C headers, and any runtime
libraries to `java/opendataloader-pdf-c-api/build/native/nativeCompile/`.

Create an isolate with `graal_create_isolate` and pass its attached thread to
`opendataloader_pdf_convert`. Pass `argc` UTF-8 argument strings in `argv`,
starting with the first conversion argument. Pass a UTF-8 directory path in
`temporaryDirectory`, or `NULL` to use the isolate's default. Conversion
accepts the local CLI options. `--export-options` prints the supported options
as JSON. Output and diagnostics go to the process's standard streams.

The function returns `0` on success, `1` when a conversion fails, `2` for
invalid arguments, or `3` for an environment or runtime failure. Finish with
`graal_tear_down_isolate` on the attached thread. Keep the argument strings
valid until the conversion call returns.

Use `opendataloader_pdf_convert_with_output` to receive output through a
callback. Pass the address of a `void callback(int stream, const char *bytes,
int length)` function as the final parameter. Stream `1` carries standard
output and stream `2` carries diagnostics. Copy the `length` UTF-8 bytes before
the callback returns. The bytes are valid only during the call.
