#!/bin/sh
set -eu
scripts=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cache=${BUILD_ROOT:?Set BUILD_ROOT to an isolated Linux build directory}/downloads
mkdir -p "$cache"
cd "$cache"
fetch() {
    version=$1 target=$2 archive=$3 digest=$4
    if ! printf '%s  %s\n' "$digest" "$archive" | sha256sum --status -c 2>/dev/null; then
        curl --fail --location --silent --show-error --retry 3 --connect-timeout 20 --max-time 360 \
            "https://downloads.openwrt.org/releases/$version/targets/$target/$archive" -o "$archive.part"
        printf '%s  %s\n' "$digest" "$archive.part" | sha256sum -c
        mv "$archive.part" "$archive"
    fi
}
jobs=''
while read -r version target arch format archive digest; do
    case "$version" in ''|'#'*) continue;; esac
    (fetch "$version" "$target" "$archive" "$digest") &
    jobs="$jobs $!"
done < "$scripts/release-targets.tsv"
failed=0
for job in $jobs; do wait "$job" || failed=1; done
exit "$failed"
