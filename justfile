set shell := ["zsh", "-cu"]

# Run the Java JUnit tests on the JVM.
test *args:
    ./java/gradlew -p java test {{args}}

# Build the native CLI with GraalVM 25. Run this recipe yourself.
native-compile *args:
    ./java/gradlew -p java :opendataloader-pdf-cli:nativeCompile {{args}}
