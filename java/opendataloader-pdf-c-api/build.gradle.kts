plugins {
    java
    id("org.graalvm.buildtools.native") version "1.1.21"
}

dependencies {
    implementation(project(":opendataloader-pdf-cli"))
    compileOnly("org.graalvm.sdk:nativeimage:25.0.2")
}

graalvmNative {
    testSupport = false
    binaries.named("main") {
        sharedLibrary = true
        imageName = "libopendataloader-pdf"
        buildArgs.addAll("-Ob", "-Djava.awt.headless=true")
        javaLauncher = javaToolchains.launcherFor {
            languageVersion = java.toolchain.languageVersion
            nativeImageCapable = true
        }
    }
}
