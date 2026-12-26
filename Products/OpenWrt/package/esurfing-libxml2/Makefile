include $(TOPDIR)/rules.mk
PKG_NAME:=esurfing-libxml2
PKG_VERSION:=2.14.5
PKG_RELEASE:=2
PKG_SOURCE:=libxml2-$(PKG_VERSION).tar.xz
PKG_SOURCE_URL:=@GNOME/libxml2/2.14
PKG_HASH:=03d006f3537616833c16c53addcdc32a0eb20e55443cba4038307e3fa7d8d44b
PKG_LICENSE:=MIT
PKG_LICENSE_FILES:=Copyright
PKG_BUILD_PARALLEL:=1
PKG_BUILD_DEPENDS:=esurfing-libiconv
include $(INCLUDE_DIR)/package.mk
include $(INCLUDE_DIR)/cmake.mk
include $(INCLUDE_DIR)/nls.mk

define Package/esurfing-libxml2
	SECTION:=libs
	CATEGORY:=Libraries
	TITLE:=Private minimal XML library for ESurfingDialer
	DEPENDS:=+libpthread
endef

define Build/Prepare
	$(INSTALL_DIR) $(PKG_BUILD_DIR)
	xzcat $(DL_DIR)/$(PKG_SOURCE) | tar -C $(PKG_BUILD_DIR) --strip-components=1 -xf -
endef

CMAKE_OPTIONS += \
	-DBUILD_SHARED_LIBS=ON \
	-DLIBXML2_WITH_ICONV=ON -DLIBXML2_WITH_THREADS=ON -DLIBXML2_WITH_OUTPUT=ON \
	-DLIBXML2_WITH_CATALOG=OFF -DLIBXML2_WITH_DEBUG=OFF -DLIBXML2_WITH_HTML=OFF \
	-DLIBXML2_WITH_HTTP=OFF -DLIBXML2_WITH_ICU=OFF -DLIBXML2_WITH_ISO8859X=OFF \
	-DLIBXML2_WITH_LEGACY=OFF -DLIBXML2_WITH_LZMA=OFF -DLIBXML2_WITH_MODULES=OFF \
	-DLIBXML2_WITH_PATTERN=OFF -DLIBXML2_WITH_PROGRAMS=OFF -DLIBXML2_WITH_PUSH=OFF \
	-DLIBXML2_WITH_PYTHON=OFF -DLIBXML2_WITH_READLINE=OFF -DLIBXML2_WITH_REGEXPS=OFF \
	-DLIBXML2_WITH_SAX1=OFF -DLIBXML2_WITH_TESTS=OFF -DLIBXML2_WITH_TLS=OFF \
	-DLIBXML2_WITH_VALID=OFF -DLIBXML2_WITH_XINCLUDE=OFF -DLIBXML2_WITH_XPATH=OFF \
	-DLIBXML2_WITH_C14N=OFF -DLIBXML2_WITH_READER=OFF -DLIBXML2_WITH_SCHEMAS=OFF \
	-DLIBXML2_WITH_SCHEMATRON=OFF -DLIBXML2_WITH_WRITER=OFF -DLIBXML2_WITH_XPTR=OFF \
	-DLIBXML2_WITH_RELAXNG=OFF -DLIBXML2_WITH_ZLIB=OFF \
	-DIconv_IS_BUILT_IN=FALSE \
	-DIconv_INCLUDE_DIR=$(STAGING_DIR)/usr/lib/esurfingdialer/iconv/include \
	-DIconv_LIBRARY=$(STAGING_DIR)/usr/lib/esurfingdialer/iconv/lib/libiconv.so \
	-DCMAKE_SKIP_RPATH=FALSE -DCMAKE_BUILD_RPATH=/usr/lib/esurfingdialer \
	-DCMAKE_INSTALL_RPATH=/usr/lib/esurfingdialer

define Build/InstallDev
	$(INSTALL_DIR) $(1)/usr/lib/esurfingdialer/xml2/lib $(1)/usr/lib/esurfingdialer/xml2/include
	$(CP) $(PKG_INSTALL_DIR)/usr/lib/libxml2.so* $(1)/usr/lib/esurfingdialer/xml2/lib/
	$(CP) $(PKG_INSTALL_DIR)/usr/include/libxml2 $(1)/usr/lib/esurfingdialer/xml2/include/
	grep '^LIBXML2_WITH_.*:BOOL=' $(PKG_BUILD_DIR)/CMakeCache.txt > $(1)/usr/lib/esurfingdialer/xml2/build-options.txt
endef

define Package/esurfing-libxml2/install
	# Build-only input; the core package bundles the private library and its license.
endef
$(eval $(call BuildPackage,esurfing-libxml2))
