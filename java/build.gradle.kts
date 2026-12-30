subprojects {
    plugins.withType<JavaPlugin> {
        extensions.configure<JavaPluginExtension> {
            toolchain.languageVersion = JavaLanguageVersion.of(25)
        }

        tasks.withType<JavaCompile>().configureEach {
            options.release = 25
            options.encoding = "UTF-8"
        }

        tasks.withType<Test>().configureEach {
            useJUnitPlatform()
            // Keep veraPDF's temporary files isolated for the file cleanup tests.
            systemProperty("java.io.tmpdir", temporaryDir.absolutePath)
        }

        configurations.configureEach {
            exclude(group = "org.jacoco", module = "jacoco-maven-plugin")
        }

        dependencies {
            add("implementation", platform("org.verapdf:validation:1.31.250"))
            add("implementation", "org.verapdf:parser")
            add("implementation", "org.verapdf:wcag-algorithms") {
                // wcag-validation declares a range for this dependency.
                version { strictly("1.31.53") }
            }
            add("implementation", "commons-cli:commons-cli:1.11.0")
            add("implementation", "com.fasterxml.jackson.core:jackson-databind:2.22.4")

            add("testImplementation", platform("org.junit:junit-bom:6.1.3"))
            add("testImplementation", "org.junit.jupiter:junit-jupiter")
            add("testImplementation", "org.assertj:assertj-core:3.27.7")
            add("testRuntimeOnly", "org.junit.platform:junit-platform-launcher")
        }
    }
}
