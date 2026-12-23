#!/usr/bin/env bash
# Builds the package of a release in dist/: the archive that people download and its checksum.
# BLOOD names the compiler when it is not `blood`.
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p dist "$stage/lowtide"
"${BLOOD:-blood}" build linux.main -o "$stage/lowtide/lowtide"
if strings "$stage/lowtide/lowtide" | grep -F "$HOME"; then echo "the program contains paths of this computer" >&2; exit 1; fi
cp -R install.sh assets/lowtide.svg LICENSE THIRD-PARTY-NOTICES.md licenses "$stage/lowtide/"
name=lowtide-linux-x86_64.tar.gz
# The same sources give the same archive.
tar -C "$stage" --sort=name --owner=0 --group=0 --numeric-owner --mtime="@$(git log -1 --format=%ct)" -cf - lowtide | gzip -n > "dist/$name"
(cd dist && sha256sum "$name" | tee SHA256SUMS)
"$stage/lowtide/lowtide" --version
