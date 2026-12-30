plugins {
    `java-library`
}

dependencies {
    implementation("org.verapdf:validation-model:1.31.250") {
        exclude(group = "org.verapdf", module = "feature-reporting")
    }
    implementation("org.verapdf:wcag-validation:1.31.250")
    implementation("org.verapdf:core")
    implementation("org.verapdf:verapdf-xmp-core")
    implementation("org.apache.pdfbox:pdfbox") {
        // Match the PDFBox version used to build wcag-algorithms.
        version { strictly("3.0.4") }
    }
    implementation("com.fasterxml.jackson.core:jackson-core:2.22.4")
    implementation("com.fasterxml.jackson.core:jackson-annotations:2.22")
    implementation(platform("com.squareup.okhttp3:okhttp-bom:5.5.0"))
    implementation("com.squareup.okhttp3:okhttp-jvm")
    implementation("org.jetbrains.kotlin:kotlin-stdlib:2.4.21")

    testImplementation("com.squareup.okhttp3:mockwebserver3")
}

tasks.processResources {
    from(rootDir.parentFile) {
        include("LICENSE", "NOTICE")
        into("META-INF")
    }
    from(rootDir.resolve("../THIRD_PARTY")) {
        into("META-INF/THIRD_PARTY")
    }
}
