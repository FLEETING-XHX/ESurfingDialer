#!/bin/sh
# Build and stage one release pair using the package manager in its official SDK.
set -eu
export LC_ALL=C
export FORCE_UNSAFE_CONFIGURE=1
unset LD_LIBRARY_PATH LD_PRELOAD
scripts=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
repo=$(CDPATH='' cd -- "$scripts/../../.." && pwd)
build_root=${BUILD_ROOT:?Set BUILD_ROOT to a dedicated Linux build directory}
version=${1:?OpenWrt version required}
arch=${2:?OpenWrt package architecture required}
set -- $(awk -v release="$version" -v architecture="$arch" \
    '$1==release && $3==architecture {print $2,$4,$5,$6; found++} END {if(found!=1) exit 1}' \
    "$scripts/release-targets.tsv")
test "$#" -eq 4
target=$1 format=$2 archive=$3 digest=$4
cache=$build_root/downloads
sdk=$build_root/sdk-$version-$arch
feeds=$build_root/feeds-$version
logs=$repo/artifacts/build/OpenWrt/release/$version-$arch
output=$repo/artifacts/packages/OpenWrt/release-v3.0.1/$version-$arch
mkdir -p "$logs" "$feeds" "$build_root/dl"
printf '%s  %s\n' "$digest" "$cache/$archive" | sha256sum -c > "$logs/sdk-checksum.txt"
if [ ! -f "$sdk/.archive-sha256" ]; then
    mkdir -p "$sdk"
    tar --zstd -xf "$cache/$archive" -C "$sdk" --strip-components=1
    printf '%s\n' "$digest" > "$sdk/.archive-sha256"
fi
test "$(cat "$sdk/.archive-sha256")" = "$digest"
(
    flock 9
    case "$version" in
        24.10.8)
            packages=23abaa6f3b0fdfd76b570031107e5718476ff0c8
            luci=cac97ed67cfbcad90db49f5f3b1245c2c4cbfae5 ;;
        25.12.6)
            packages=093d551675b1119a06ef224d419905e8d6b2af1a
            luci=75a306df84a020c57a631ef5b4c02ace56d93387 ;;
        *) exit 1 ;;
    esac
    for entry in "base openwrt v$version" "packages packages $packages" "luci luci $luci"; do
        set -- $entry
        if [ ! -s "$cache/$1-$version.tar.gz" ]; then
            curl --fail --location --silent --show-error --retry 3 --max-time 120 \
                "https://codeload.github.com/openwrt/$2/tar.gz/$3" -o "$cache/$1-$version.tar.gz.part"
            tar -tzf "$cache/$1-$version.tar.gz.part" >/dev/null
            mv "$cache/$1-$version.tar.gz.part" "$cache/$1-$version.tar.gz"
        fi
        if [ ! -f "$feeds/$1/.revision" ]; then
            mkdir -p "$feeds/$1"
            tar -xzf "$cache/$1-$version.tar.gz" -C "$feeds/$1" --strip-components=1
            printf '%s\n' "$3" > "$feeds/$1/.revision"
        fi
        test "$(cat "$feeds/$1/.revision")" = "$3"
    done
) 9>"$feeds/.lock"

cd "$sdk"
cat > feeds.conf <<EOF
src-link base $feeds/base/package
src-link packages $feeds/packages
src-link luci $feeds/luci
EOF
for package in esurfing-libiconv esurfing-libxml2 esurfingdialer luci-app-esurfingdialer; do
    mkdir -p "package/$package"
    cp -R "$repo/Products/OpenWrt/package/$package/." "package/$package/"
done
./scripts/feeds update -a > "$logs/feeds.log" 2>&1
./scripts/feeds install libcurl liblzma libopenssl ca-bundle luci-base rpcd jshn jsonfilter >> "$logs/feeds.log" 2>&1
cat >> .config <<EOF
CONFIG_ALL_NONSHARED=n
CONFIG_ALL_KMODS=n
CONFIG_ALL=n
CONFIG_AUTOREMOVE=n
CONFIG_BUILD_NLS=y
CONFIG_PACKAGE_esurfingdialer=m
CONFIG_PACKAGE_luci-app-esurfingdialer=m
CONFIG_PACKAGE_esurfing-libiconv=m
CONFIG_PACKAGE_esurfing-libxml2=m
CONFIG_LIBCURL_OPENSSL=y
EOF
make defconfig > "$logs/defconfig.log" 2>&1
grep -Fx "CONFIG_TARGET_ARCH_PACKAGES=\"$arch\"" .config
case "$format" in
    apk) grep -Fx 'CONFIG_USE_APK=y' .config ;;
    ipk) if grep -qx 'CONFIG_USE_APK=y' .config; then exit 1; fi ;;
esac
cp .config "$logs/sdk.config"
make package/esurfingdialer/clean package/luci-app-esurfingdialer/clean > "$logs/clean.log" 2>&1
make -j"${JOBS:-3}" package/esurfingdialer/compile package/luci-app-esurfingdialer/compile V=s \
    DL_DIR="$build_root/dl" ESURFING_SOURCE_DIR="$repo/Products/DockerCpp" > "$logs/build.log" 2>&1
case "$arch" in
    arm_*)
        # The shipped ELF is sstrip'ed. Confirm the CPU and VFP attributes before stripping.
        binary=$(find build_dir -type f -path '*/esurfingdialer-3.0.1/esurfing-native' -print -quit)
        readelf -h -A "$binary" > "$logs/arm-attributes.txt"
        grep -F 'hard-float ABI' "$logs/arm-attributes.txt"
        grep -F 'Tag_CPU_arch: v7' "$logs/arm-attributes.txt"
        ;;
esac

package_version() {
    awk -F':=' '{sub(/\r$/, "")} /^PKG_VERSION:=/{v=$2} /^PKG_RELEASE:=/{r=$2}
      END {if (!v || !r) exit 1; print v "-r" r}' "package/$1/Makefile"
}
core_version=$(package_version esurfingdialer)
luci_version=$(package_version luci-app-esurfingdialer)
if [ "$format" = apk ]; then
    core="esurfingdialer-$core_version.apk"
    luci="luci-app-esurfingdialer-$luci_version.apk"
else
    core="esurfingdialer_${core_version}_${arch}.ipk"
    luci="luci-app-esurfingdialer_${luci_version}_all.ipk"
fi
mkdir -p "$output"
for file in "$core" "$luci"; do
    test -f "bin/packages/$arch/base/$file"
    cp "bin/packages/$arch/base/$file" "$output/$file"
done
(cd "$output" && sha256sum "$core" "$luci" > SHA256SUMS)
printf '%s %s %s %s\n' "$version" "$target" "$arch" "$format" > "$output/target.txt"
printf 'Staged %s %s (%s)\n' "$version" "$arch" "$format"
