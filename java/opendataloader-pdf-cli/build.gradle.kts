plugins {
    java
    id("org.graalvm.buildtools.native") version "1.1.21"
}

dependencies {
    implementation(project(":opendataloader-pdf-core"))
    testImplementation("org.apache.pdfbox:pdfbox:3.0.4")
}

graalvmNative {
    testSupport = false
    binaries.named("main") {
        mainClass = "org.opendataloader.pdf.cli.CLIMain"
        imageName = "opendataloader-pdf"
        buildArgs.add("-Ob")
        javaLauncher = javaToolchains.launcherFor {
            languageVersion = java.toolchain.languageVersion
            nativeImageCapable = true
        }
    }
}
