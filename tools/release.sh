#!/usr/bin/env bash
# Builds the package of a release in dist/: the archive that people download and its checksum.
# BLOOD names the compiler when it is not `blood`.
set -euo pipefail
cd "$(dirname "$0")/.."
name=lowtide-linux-x86_64.tar.gz
# If anything fails, no older package may pass for this one.
mkdir -p dist
rm -f "dist/$name" dist/SHA256SUMS
changes=$(git status --porcelain)
[ -z "$changes" ] || { echo "there are changes without a commit" >&2; exit 1; }
date=$(git log -1 --format=%ct)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/lowtide"
"${BLOOD:-blood}" build linux.main -o "$stage/lowtide/lowtide"
strings "$stage/lowtide/lowtide" > "$stage/strings"
if grep -F "$HOME" "$stage/strings"; then echo "the program contains paths of this computer" >&2; exit 1; fi
"$stage/lowtide/lowtide" --version
cp -R install.sh assets/lowtide.svg LICENSE THIRD-PARTY-NOTICES.md licenses "$stage/lowtide/"
# The same sources give the same archive.
tar -C "$stage" --sort=name --owner=0 --group=0 --numeric-owner --mode=u=rwX,go=rX --mtime="@$date" -cf - lowtide | gzip -n > "dist/$name"
(cd dist && sha256sum "$name" | tee SHA256SUMS)
