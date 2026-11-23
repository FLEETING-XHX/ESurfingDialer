#!/bin/sh
# Run inside a Linux host/container with the verified OpenWrt 24.10.8 SDK.
set -eu
export LC_ALL=C
export FORCE_UNSAFE_CONFIGURE=1
unset LD_LIBRARY_PATH
SDK_DIR=${SDK_DIR:?Set SDK_DIR to the extracted SDK}
REPO_DIR=${REPO_DIR:-/workspace}
JOBS=${JOBS:-4}
EVIDENCE="$REPO_DIR/artifacts/build/OpenWrt/24.10.8-x86_64"
mkdir -p "$EVIDENCE"
cd "$SDK_DIR"
test -f include/package.mk
test -f staging_dir/toolchain-x86_64_gcc-13.3.0_musl/info.mk
mkdir -p package/esurfing-libiconv
cp -R "$REPO_DIR/Products/OpenWrt/package/esurfing-libiconv/." package/esurfing-libiconv/
mkdir -p package/esurfing-libxml2
cp -R "$REPO_DIR/Products/OpenWrt/package/esurfing-libxml2/." package/esurfing-libxml2/
mkdir -p package/esurfingdialer
cp -R "$REPO_DIR/Products/OpenWrt/package/esurfingdialer/." package/esurfingdialer/
mkdir -p package/luci-app-esurfingdialer
cp -R "$REPO_DIR/Products/OpenWrt/package/luci-app-esurfingdialer/." package/luci-app-esurfingdialer/
# Copy only required source inputs; never Docker build outputs, logs or credentials.
mkdir -p /opt/openwrt/native-source
for entry in CMakeLists.txt Dockerfile src include third_party profiles tests cmake docker scripts; do
    cp -R "$REPO_DIR/Products/DockerCpp/$entry" /opt/openwrt/native-source/
done
mkdir -p /opt/openwrt/feeds-source
if [ ! -f /opt/openwrt/feeds-source/base.tar.gz ]; then
    curl -fL --retry 3 -o /opt/openwrt/feeds-source/base.tar.gz \
        https://codeload.github.com/openwrt/openwrt/tar.gz/refs/tags/v24.10.8
fi
if [ ! -f /opt/openwrt/feeds-source/luci.tar.gz ]; then
    curl -fL --retry 3 -o /opt/openwrt/feeds-source/luci.tar.gz \
        https://codeload.github.com/openwrt/luci/tar.gz/cac97ed67cfbcad90db49f5f3b1245c2c4cbfae5
fi
mkdir -p /opt/openwrt/feeds-source/luci
tar -xzf /opt/openwrt/feeds-source/luci.tar.gz -C /opt/openwrt/feeds-source/luci --strip-components=1
if [ ! -f /opt/openwrt/feeds-source/packages.tar.gz ]; then
    curl -fL --retry 3 -o /opt/openwrt/feeds-source/packages.tar.gz \
        https://codeload.github.com/openwrt/packages/tar.gz/23abaa6f3b0fdfd76b570031107e5718476ff0c8
fi
mkdir -p /opt/openwrt/feeds-source/base /opt/openwrt/feeds-source/packages
tar -xzf /opt/openwrt/feeds-source/base.tar.gz -C /opt/openwrt/feeds-source/base --strip-components=1
tar -xzf /opt/openwrt/feeds-source/packages.tar.gz -C /opt/openwrt/feeds-source/packages --strip-components=1
sha256sum /opt/openwrt/feeds-source/*.tar.gz > "$EVIDENCE/feeds-source-sha256.txt"
cat > feeds.conf <<'EOF'
src-link base /opt/openwrt/feeds-source/base/package
src-link packages /opt/openwrt/feeds-source/packages
src-link luci /opt/openwrt/feeds-source/luci
EOF
./scripts/feeds update -a > "$EVIDENCE/feeds.log" 2>&1
./scripts/feeds install libcurl liblzma libopenssl ca-bundle >> "$EVIDENCE/feeds.log" 2>&1
./scripts/feeds install luci-base rpcd jshn jsonfilter >> "$EVIDENCE/feeds.log" 2>&1
cat >> .config <<'EOF'
CONFIG_ALL_NONSHARED=n
CONFIG_ALL_KMODS=n
CONFIG_ALL=n
CONFIG_AUTOREMOVE=n
CONFIG_BUILD_NLS=y
CONFIG_PACKAGE_esurfingdialer=m
CONFIG_PACKAGE_luci-app-esurfingdialer=m
CONFIG_PACKAGE_libstdcpp=y
CONFIG_PACKAGE_libcurl=y
CONFIG_PACKAGE_esurfing-libxml2=m
CONFIG_PACKAGE_esurfing-libiconv=m
CONFIG_PACKAGE_libopenssl=y
CONFIG_PACKAGE_liblzma=y
CONFIG_PACKAGE_ca-bundle=y
CONFIG_LIBCURL_OPENSSL=y
EOF
make defconfig > "$EVIDENCE/defconfig.log" 2>&1
make -j"$JOBS" package/esurfing-libiconv/compile > "$EVIDENCE/build-iconv.log" 2>&1
make -j"$JOBS" package/esurfing-libxml2/compile > "$EVIDENCE/build-xml.log" 2>&1
make package/esurfingdialer/clean > "$EVIDENCE/clean-core.log" 2>&1
make -j"$JOBS" package/esurfingdialer/compile V=s \
    ESURFING_SOURCE_DIR=/opt/openwrt/native-source > "$EVIDENCE/build.log" 2>&1
make -j"$JOBS" package/luci-app-esurfingdialer/compile V=s \
    ESURFING_SOURCE_DIR=/opt/openwrt/native-source > "$EVIDENCE/build-luci.log" 2>&1
cp .config "$EVIDENCE/sdk.config"
cp feeds.conf "$EVIDENCE/feeds.conf"
SDK_DIR="$SDK_DIR" REPO_DIR="$REPO_DIR" sh "$REPO_DIR/Products/OpenWrt/scripts/export-ipks.sh"
