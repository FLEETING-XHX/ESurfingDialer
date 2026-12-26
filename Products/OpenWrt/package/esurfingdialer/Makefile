include $(TOPDIR)/rules.mk

PKG_NAME:=esurfingdialer
PKG_VERSION:=3.0.1
PKG_RELEASE:=1
PKG_BUILD_PARALLEL:=1
PKG_BUILD_DEPENDS:=esurfing-libxml2 esurfing-libiconv
# The Docker C++ source is the single authentication implementation.
ESURFING_SOURCE_DIR?=$(CURDIR)/../../../DockerCpp

include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk
include $(INCLUDE_DIR)/nls.mk

define Package/esurfingdialer
  SECTION:=net
  CATEGORY:=Network
  TITLE:=ESurfingDialer native campus network client
  DEPENDS:=+libstdcpp +libpthread +libcurl +libopenssl +liblzma +zlib +ca-bundle
  USERID:=esurfing:esurfing
endef

define Package/esurfingdialer/description
 Native C++ campus authentication service. Disabled until configured explicitly.
endef

define Build/Prepare
	test "$(CONFIG_BUILD_NLS)" = "y"
	$(INSTALL_DIR) $(PKG_BUILD_DIR)
	$(CP) $(ESURFING_SOURCE_DIR)/. $(PKG_BUILD_DIR)/
endef

TARGET_LDFLAGS += -Wl,-rpath-link,$(STAGING_DIR)/usr/lib/esurfingdialer/iconv/lib

CMAKE_OPTIONS += -DESURFING_PRODUCT_VERSION=$(PKG_VERSION) -DNATIVE_NETWORK=ON -DNATIVE_RELEASE_CHANNEL=stable -DNATIVE_SANITIZERS=OFF \
	-DLIBXML2_INCLUDE_DIR=$(STAGING_DIR)/usr/lib/esurfingdialer/xml2/include/libxml2 \
	-DLIBXML2_LIBRARY=$(STAGING_DIR)/usr/lib/esurfingdialer/xml2/lib/libxml2.so \
	-DCMAKE_SKIP_RPATH=FALSE -DCMAKE_BUILD_WITH_INSTALL_RPATH=TRUE \
	-DCMAKE_INSTALL_RPATH=/usr/lib/esurfingdialer \
	-DIconv_IS_BUILT_IN=FALSE \
	-DIconv_INCLUDE_DIR=$(STAGING_DIR)/usr/lib/esurfingdialer/iconv/include \
	-DIconv_LIBRARY=$(STAGING_DIR)/usr/lib/esurfingdialer/iconv/lib/libiconv.so

define Build/Compile
	$(call Build/Compile/Default,esurfing-native native-build-manifest)
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_CPPFLAGS) ./files/logread.c -o $(PKG_BUILD_DIR)/esurfing-logread $(TARGET_LDFLAGS)
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_CPPFLAGS) ./files/prepare.c -o $(PKG_BUILD_DIR)/esurfing-prepare $(TARGET_LDFLAGS)
endef

define Build/Install
endef

define Package/esurfingdialer/conffiles
/etc/config/esurfingdialer
/etc/esurfingdialer/password
endef

define Package/esurfingdialer/install
	$(INSTALL_DIR) $(1)/usr/sbin $(1)/usr/libexec $(1)/etc/init.d $(1)/etc/config $(1)/etc/esurfingdialer
	$(INSTALL_BIN) $(CMAKE_BINARY_DIR)/esurfing-native $(1)/usr/sbin/esurfing-native
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/esurfing-prepare $(1)/usr/libexec/esurfing-prepare
	$(INSTALL_DATA) ./files/esurfing-credentials.sh $(1)/usr/libexec/esurfing-credentials.sh
	$(INSTALL_BIN) ./files/esurfingdialer-run $(1)/usr/libexec/esurfingdialer-run
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/esurfing-logread $(1)/usr/libexec/esurfing-logread
	$(INSTALL_BIN) ./files/esurfingdialer.init $(1)/etc/init.d/esurfingdialer
	$(INSTALL_CONF) ./files/esurfingdialer.config $(1)/etc/config/esurfingdialer
	$(INSTALL_CONF) ./files/password $(1)/etc/esurfingdialer/password
	$(INSTALL_DIR) $(1)/usr/share/esurfingdialer/profiles $(1)/usr/share/esurfingdialer/licenses $(1)/lib/upgrade/keep.d
	gzip -n -c $(PKG_BUILD_DIR)/profiles/android32-2082-loader.so > $(1)/usr/share/esurfingdialer/profiles/android32-2082-loader.so.gz
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/profiles/README.md $(1)/usr/share/esurfingdialer/profiles/README.md
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/third_party/ciphers/LICENSE $(1)/usr/share/esurfingdialer/licenses/ciphers-APACHE-2.0
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/third_party/NOTICE.md $(1)/usr/share/esurfingdialer/licenses/NOTICE.md
	$(INSTALL_DATA) ./files/libxml2-Copyright $(1)/usr/share/esurfingdialer/licenses/libxml2-Copyright
	$(INSTALL_DATA) $(STAGING_DIR)/usr/lib/esurfingdialer/iconv/COPYING.LIB $(1)/usr/share/esurfingdialer/licenses/libiconv-COPYING.LIB
	$(INSTALL_DATA) $(STAGING_DIR)/usr/lib/esurfingdialer/iconv/trim-encodings.py $(1)/usr/share/esurfingdialer/licenses/libiconv-trim-encodings.py
	$(INSTALL_DATA) ./files/private-libraries.md $(1)/usr/share/esurfingdialer/licenses/private-libraries.md
	$(INSTALL_DIR) $(1)/usr/lib/esurfingdialer
	$(CP) $(STAGING_DIR)/usr/lib/esurfingdialer/xml2/lib/libxml2.so.* $(1)/usr/lib/esurfingdialer/
	$(CP) $(STAGING_DIR)/usr/lib/esurfingdialer/iconv/lib/libiconv.so.* $(1)/usr/lib/esurfingdialer/
	$(INSTALL_DATA) $(STAGING_DIR)/usr/lib/esurfingdialer/xml2/build-options.txt $(1)/usr/share/esurfingdialer/private-xml-build-options.txt
	$(INSTALL_DATA) $(CMAKE_BINARY_DIR)/source-inputs.json $(1)/usr/share/esurfingdialer/source-inputs.json
	$(INSTALL_DATA) ./files/esurfingdialer.keep $(1)/lib/upgrade/keep.d/esurfingdialer
endef

$(eval $(call BuildPackage,esurfingdialer))
