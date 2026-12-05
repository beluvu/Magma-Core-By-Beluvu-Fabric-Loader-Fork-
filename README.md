# Beluvu Core

Beluvu Core is a fork of the [Fabric Loader](https://github.com/FabricMC/fabric-loader)
mod loading component, maintained as part of the Beluvu project.

**Status: stage 1 (fork bootstrap).** This stage only renames the build identity
(Maven group `io.github.beluvu`, artifact `beluvu-core`) and adds project
documentation and CI wiring. The mod loading mechanism, the `net.fabricmc.*`
Java packages and runtime compatibility with existing Fabric mods are
unchanged. No compatibility is claimed until it has been verified.

## Upstream

- Upstream project: <https://github.com/FabricMC/fabric-loader>
- Upstream license: Apache License 2.0 (see [LICENSE](LICENSE))
- Base revision: `cb9523bc29ef775c50b6aef5e43bc56927cd8e67`
  (`Revert ASM 9.11 update & bump version (#1184)`), recorded in [UPSTREAM.md](UPSTREAM.md)
- Git history from upstream is preserved in this repository.

Fabric Loader is the work of the FabricMC contributors. Beluvu Core is a derivative
work and does not claim to be an original implementation. Copyright notices and
attribution in the source files are retained as they are; see [NOTICE](NOTICE).

## Build

Requires JDK 21+ to run Gradle (the build compiles Java 8 classes for the main
artifact and uses a JDK 21/25 toolchain elsewhere).

```
./gradlew build
```

Artifacts are written to `build/libs/`, for example `beluvu-core-<version>.jar`.

## Coordinates

| Field          | Value                                   |
|----------------|-----------------------------------------|
| Maven group    | `io.github.beluvu` (placeholder, see UPSTREAM.md) |
| Artifact       | `beluvu-core`                           |
| Version        | `0.20.1-beluvu.1` (planned; see UPSTREAM.md) |

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).
