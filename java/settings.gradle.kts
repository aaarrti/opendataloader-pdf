rootProject.name = "opendataloader-pdf"

include("opendataloader-pdf-core", "opendataloader-pdf-cli", "opendataloader-pdf-c-api")

dependencyResolutionManagement {
    repositories {
        mavenCentral()
        maven("https://artifactory.openpreservation.org/artifactory/vera-dev") {
            mavenContent { releasesOnly() }
            content { includeGroup("org.verapdf") }
        }
    }
}
