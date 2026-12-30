# Agent instructions

This repository is a private derivative for local use. It has no CI. Run verification locally.

The folder [.agents/maintainer/](.agents/maintainer/README.md) has the rules and tools of this repository for maintenance work: upgrades of dependencies, fixes of issues, and reviews of pull requests. Use them only when the user asks for that work. Do not start that work yourself, and do not follow those files without that request.

## Java builds

Only the user runs GraalVM Native Image builds. Agents must never invoke `native-image`, Gradle's `nativeCompile` task, or any task or script that triggers native compilation. Use Gradle's JVM `test` task for JUnit verification.
