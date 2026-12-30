package org.opendataloader.pdf.capi;

import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.logging.ConsoleHandler;
import java.util.logging.Logger;
import org.graalvm.nativeimage.IsolateThread;
import org.graalvm.nativeimage.PinnedObject;
import org.graalvm.nativeimage.c.function.CEntryPoint;
import org.graalvm.nativeimage.c.function.CFunctionPointer;
import org.graalvm.nativeimage.c.function.InvokeCFunctionPointer;
import org.graalvm.nativeimage.c.type.CCharPointer;
import org.graalvm.nativeimage.c.type.CCharPointerPointer;
import org.graalvm.nativeimage.c.type.CTypeConversion;
import org.graalvm.word.Pointer;
import org.graalvm.word.WordFactory;
import org.opendataloader.pdf.cli.CLIMain;

public final class NativeApi {

    private NativeApi() {
    }

    /** Runs local conversion with UTF-8 CLI arguments, excluding the program name. */
    @CEntryPoint(name = "opendataloader_pdf_convert")
    public static int convert(IsolateThread thread, int argc, CCharPointerPointer argv,
                              CCharPointer temporaryDirectory) {
        return run(argc, argv, temporaryDirectory, WordFactory.nullPointer());
    }

    /** Reports UTF-8 output to a caller-supplied callback. */
    @CEntryPoint(name = "opendataloader_pdf_convert_with_output")
    public static int convertWithOutput(IsolateThread thread, int argc, CCharPointerPointer argv,
                                        CCharPointer temporaryDirectory, Pointer callback) {
        return run(argc, argv, temporaryDirectory, WordFactory.pointer(callback.rawValue()));
    }

    private static synchronized int run(int argc, CCharPointerPointer argv,
                                        CCharPointer temporaryDirectory, OutputCallback callback) {
        if (callback.isNull()) {
            return convertArguments(argc, argv, temporaryDirectory);
        }

        var originalOut = System.out;
        var originalErr = System.err;
        var rootLogger = Logger.getLogger("");
        var originalHandlers = rootLogger.getHandlers();
        ConsoleHandler diagnostics = null;
        try (var stdout = new PrintStream(new CallbackStream(callback, 1), true, StandardCharsets.UTF_8);
             var stderr = new PrintStream(new CallbackStream(callback, 2), true, StandardCharsets.UTF_8)) {
            System.setOut(stdout);
            System.setErr(stderr);
            for (var handler : originalHandlers) {
                rootLogger.removeHandler(handler);
            }
            diagnostics = new ConsoleHandler();
            rootLogger.addHandler(diagnostics);
            return convertArguments(argc, argv, temporaryDirectory);
        } catch (Throwable failure) {
            originalErr.println("OpenDataLoader PDF output setup failed: " + failure);
            return 3;
        } finally {
            if (diagnostics != null) {
                rootLogger.removeHandler(diagnostics);
                diagnostics.close();
            }
            for (var handler : originalHandlers) {
                rootLogger.addHandler(handler);
            }
            System.setOut(originalOut);
            System.setErr(originalErr);
        }
    }

    private static int convertArguments(int argc, CCharPointerPointer argv,
                                        CCharPointer temporaryDirectory) {
        try {
            if (argc < 0 || (argc > 0 && argv.isNull())) {
                System.err.println("Invalid argument array.");
                return 2;
            }
            var args = new String[argc];
            for (int i = 0; i < argc; i++) {
                var argument = argv.read(i);
                if (argument.isNull()) {
                    System.err.println("Null argument at index " + i + ".");
                    return 2;
                }
                args[i] = CTypeConversion.utf8ToJavaString(argument);
            }
            var tempDir = temporaryDirectory.isNull() ? null
                : CTypeConversion.utf8ToJavaString(temporaryDirectory);
            return CLIMain.runLocal(args, tempDir);
        } catch (Throwable failure) {
            // A Java exception must not escape through the C boundary.
            System.err.println("OpenDataLoader PDF failed: " + failure);
            return 3;
        } finally {
            System.out.flush();
            System.err.flush();
        }
    }

    private interface OutputCallback extends CFunctionPointer {
        @InvokeCFunctionPointer
        void write(int stream, CCharPointer bytes, int length);
    }

    private static final class CallbackStream extends OutputStream {
        private final OutputCallback callback;
        private final int stream;

        private CallbackStream(OutputCallback callback, int stream) {
            this.callback = callback;
            this.stream = stream;
        }

        @Override
        public void write(int value) {
            write(new byte[] {(byte) value}, 0, 1);
        }

        @Override
        public void write(byte[] bytes, int offset, int length) {
            if (length == 0) {
                return;
            }
            try (var pin = PinnedObject.create(bytes)) {
                callback.write(stream, pin.addressOfArrayElement(offset), length);
            }
        }
    }
}
