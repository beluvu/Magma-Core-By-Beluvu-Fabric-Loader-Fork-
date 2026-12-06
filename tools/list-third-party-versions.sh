#!/usr/bin/env bash
# Stage 8: prints the versions published for the third-party test mods, read from their Maven metadata.
# Read-only; used to choose exact versions for minecraft-test. Needs network access to the mod repositories.
set -uo pipefail

list() {
	local name="$1" url="$2"
	echo "== $name: $url"
	if curl -sfL "$url" -o "$name-metadata.xml"; then
		grep -o '<version>[^<]*</version>' "$name-metadata.xml" | sed 's/<[^>]*>//g' | tail -n 60
	else
		echo "NOT REACHABLE: $url"
	fi
}

list modmenu "https://maven.terraformersmc.com/releases/com/terraformersmc/modmenu/maven-metadata.xml"
list fabric-language-kotlin "https://maven.fabricmc.net/net/fabricmc/fabric-language-kotlin/maven-metadata.xml"
