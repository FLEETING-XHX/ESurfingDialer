#!/bin/sh
# Run the cross-compiled C++ regressions against the libraries installed by the package manager.
set -eu
unset LD_LIBRARY_PATH LD_PRELOAD
export OPENWRT_TEST_POSIX_TZ=1
build=${BUILD_ROOT:?Set BUILD_ROOT}
version=${1:?OpenWrt version required}
arch=${2:?Package architecture required}
suite=${3:-runtime}
sdk=$build/sdk-$version-$arch
root=$build/roots/$version-$arch
scripts=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
release=${4:-"$scripts/../../../artifacts/packages/OpenWrt/release-v3.0.1/$version-$arch"}
case "$suite" in
    runtime)
        tests='protocol-regression portal-compatibility runtime-platform-regression aes-cipher-regression state-paths-regression'
        summary='protocol, portal, encoding, TLS, AES and runtime state' ;;
    module)
        tests='module-loader-regression module-session-regression'
        summary='module decoding and simulated authentication' ;;
    *) exit 2 ;;
esac
verify_installed_pair() (
    cd "$release" || exit 1
    sha256sum --strict -c SHA256SUMS >&2 || exit 1
    fingerprint=$(sha256sum SHA256SUMS) || exit 1
    fingerprint=${fingerprint%% *}
    test "$(cat "$root/tmp/esurfing-release-installed.sha256")" = "$fingerprint" || exit 1
    printf '%s\n' "$fingerprint"
)
fingerprint=$(verify_installed_pair)
for staging in "$sdk"/staging_dir/target-*; do
    if [ -d "$staging/usr/lib/esurfingdialer" ]; then STAGING_DIR=$staging; break; fi
done
export STAGING_DIR
compiled=$(find "$sdk/build_dir" -type f -path '*/esurfingdialer-3.0.1/build.ninja' -print -quit)
test -n "$compiled"
cd "${compiled%/build.ninja}"
ninja -j"${JOBS:-3}" $tests
mkdir -p "$root/tmp/esurfing-release-tests"
guest_tests=/tmp/esurfing-release-tests
for test in $tests; do
    cp "$test" "$root$guest_tests/$test"
done
if [ "$suite" = module ]; then
    # These fixture inputs are provisioned in the disposable rootfs separately.
    for input in module.bin vectors.tsv unknown.zsm; do
        test -s "$root$guest_tests/$input"
    done
    gzip -dc "$root/usr/share/esurfingdialer/profiles/android32-2082-loader.so.gz" > "$root$guest_tests/loader.so"
    chroot "$root" "$guest_tests/module-loader-regression" "$guest_tests/module.bin" "$guest_tests/loader.so"
    NATIVE_MODULE_LIBRARY="$guest_tests/loader.so" chroot "$root" "$guest_tests/module-session-regression" \
        "$guest_tests/module.bin" "$guest_tests/vectors.tsv" "$guest_tests/unknown.zsm"
else
    for test in $tests; do chroot "$root" "$guest_tests/$test"; done
fi
test "$(verify_installed_pair)" = "$fingerprint"
printf 'PASS %s %s: %s\n' "$version" "$arch" "$summary"
printf 'PACKAGE_SHA256SUMS %s\n' "$fingerprint"
