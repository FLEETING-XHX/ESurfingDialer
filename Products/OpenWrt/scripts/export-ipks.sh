#!/bin/sh
# Export only the versions declared by the source package Makefiles.
set -eu
REPO_DIR=${REPO_DIR:-/workspace}
SDK_DIR=${SDK_DIR:?Set SDK_DIR}
version() {
    awk -F':=' '{sub(/\r$/,"")} /^PKG_VERSION:=/{v=$2} /^PKG_RELEASE:=/{r=$2} END{if(v==""||r=="")exit 1;print v "-r" r}' "$REPO_DIR/Products/OpenWrt/package/$1/Makefile"
}
core=$(version esurfingdialer)
luci=$(version luci-app-esurfingdialer)
case "$core:$luci" in *[!0-9.r:-]*) echo 'Invalid package version' >&2; exit 1;; esac
OUT=${OUT:-"$REPO_DIR/artifacts/packages/OpenWrt/24.10.8-x86_64/core-$core-luci-$luci"}
core_name="esurfingdialer_${core}_x86_64.ipk"
luci_name="luci-app-esurfingdialer_${luci}_all.ipk"
# Fixed architecture/feed location; never collect stale versions from a glob.
base="$SDK_DIR/bin/packages/x86_64/base"
test -f "$base/$core_name"
test -f "$base/$luci_name"
mkdir -p "$OUT"
# Refuse mixed outputs rather than deleting previous deliverables.
for file in "$OUT"/*.ipk; do
    [ -e "$file" ] || continue
    case "${file##*/}" in "$core_name"|"$luci_name") ;; *) echo "Mixed package versions in $OUT" >&2; exit 1;; esac
done
cp "$base/$core_name" "$OUT/$core_name"
cp "$base/$luci_name" "$OUT/$luci_name"
(cd "$OUT"; sha256sum "$core_name" "$luci_name" > SHA256SUMS; cat SHA256SUMS)
