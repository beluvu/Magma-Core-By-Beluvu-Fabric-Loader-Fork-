# Upstream tracking

| Item | Value |
|------|-------|
| Upstream repository | https://github.com/FabricMC/fabric-loader |
| Base commit | `cb9523bc29ef775c50b6aef5e43bc56927cd8e67` (Revert ASM 9.11 update & bump version (#1184)) |
| Upstream loader version | `0.20.1` (`FabricLoaderImpl.VERSION`, intentionally unchanged) |
| Base branch | `master` |
| Fork branch (stage 1) | `beluvu/stage1-fork` |

## Changes from upstream in stage 1

- `gradle.properties`: Maven `group` changed from `net.fabricmc` to `io.github.beluvu`
  (placeholder; the owner group must be confirmed before first publish). Description updated.
  Added `beluvu_core_version` and `beluvu_upstream_base` properties.
- `settings.gradle`: `rootProject.name` changed to `beluvu-core`.
- `build.gradle`: `archivesName` changed to `beluvu-core`; intermediate and signed jar paths follow it.
- `README.md` rewritten to describe Beluvu Core and attribute Fabric Loader.
- `NOTICE` and `UPSTREAM.md` added.

## Deliberately NOT changed in stage 1

- Java packages (`net.fabricmc.*`) and the mod loading mechanism.
- `FabricLoaderImpl.VERSION` and the artifact version string. The version is embedded in
  `fabric.mod.json` and installer json, which mods observe; changing it is a
  compatibility decision for a later stage.
- Upstream tests (none removed).
- Upstream license, copyright headers and `HEADER`.

## Open items

- Confirm the Maven group (`io.github.beluvu` is a placeholder) and the public repository URL.
- `release.yml` publishes to Fabric infrastructure and `checkVersion` reads `maven.fabricmc.net`.
  Must be disabled or retargeted before any release.
- `manage_issues.yml` uses FabricMC action scripts; review before enabling on the fork.
- The `minecraft/minecraft-test` module targets Minecraft 1.20.2, not 26.2. Compatibility
  with 26.2 is not verified.
