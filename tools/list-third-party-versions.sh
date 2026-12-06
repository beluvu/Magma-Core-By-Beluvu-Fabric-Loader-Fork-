#!/usr/bin/env bash
# Stage 8: for each candidate third-party mod, reads the published versions from Maven metadata, downloads the
# jars of the matching lines and prints fabric.mod.json facts (id, version, license, depends, suggests).
# Read-only; used to choose exact versions for minecraft-test. Needs network access to the mod repositories.
set -uo pipefail

WORK="$(mktemp -d)"

inspect() {
	local label="$1" repo="$2" group_path="$3" artifact="$4" pattern="$5"
	local meta="$WORK/$artifact-metadata.xml"
	echo "== $label ($repo/$group_path/$artifact)"

	if ! curl -sfL "$repo/$group_path/$artifact/maven-metadata.xml" -o "$meta"; then
		echo "NOT REACHABLE: metadata"
		return
	fi

	grep -o '<version>[^<]*</version>' "$meta" | sed 's/<[^>]*>//g' | grep -E "$pattern" | while read -r v; do
		local jar="$WORK/$artifact-$v.jar"

		if ! curl -sfL "$repo/$group_path/$artifact/$v/$artifact-$v.jar" -o "$jar"; then
			echo "$v: jar not downloadable"
			continue
		fi

		python3 -I - "$jar" "$v" <<'PY'
import sys, json, zipfile
jar, version = sys.argv[1], sys.argv[2]
try:
    with zipfile.ZipFile(jar) as z:
        meta = json.loads(z.read("fabric.mod.json").decode("utf-8"))
except KeyError:
    print(f"{version}: no fabric.mod.json (not a Fabric mod)")
    sys.exit(0)
depends = meta.get("depends", {})
suggests = meta.get("suggests", {})
print(f"{version}: id={meta.get('id')} version={meta.get('version')} license={meta.get('license')} "
      f"schema={meta.get('schemaVersion')} depends={json.dumps(depends)} suggests={json.dumps(suggests)}")
PY
	done
}

inspect "Mod Menu" "https://maven.terraformersmc.com/releases" "com/terraformersmc" "modmenu" '^7\.'
inspect "fabric-language-kotlin" "https://maven.fabricmc.net" "net/fabricmc" "fabric-language-kotlin" '^1\.10\.'

rm -rf "$WORK"
