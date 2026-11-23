include $(TOPDIR)/rules.mk
PKG_NAME:=esurfing-libiconv
PKG_VERSION:=1.17
PKG_RELEASE:=1
PKG_SOURCE:=libiconv-$(PKG_VERSION).tar.gz
PKG_SOURCE_URL:=@GNU/libiconv
PKG_HASH:=8f74213b56238c85a50a5329f77e06198771e70dd9a739779f4c02f65d971313
PKG_LICENSE:=LGPL-2.1-or-later
PKG_LICENSE_FILES:=COPYING.LIB
PKG_FIXUP:=patch-libtool
PKG_INSTALL:=1
PKG_BUILD_PARALLEL:=1

include $(INCLUDE_DIR)/package.mk

define Package/esurfing-libiconv
  SECTION:=libs
  CATEGORY:=Libraries
  TITLE:=Private selected character encodings for ESurfingDialer
endef

define Build/Prepare
	$(INSTALL_DIR) $(PKG_BUILD_DIR)
	tar -xzf $(DL_DIR)/$(PKG_SOURCE) -C $(PKG_BUILD_DIR) --strip-components=1
	$(STAGING_DIR_HOST)/bin/python3 ./trim-encodings.py $(PKG_BUILD_DIR)
endef

CONFIGURE_ARGS += --enable-shared --disable-static --disable-rpath \
	--enable-relocatable --disable-extra-encodings --disable-nls

define Build/InstallDev
	$(INSTALL_DIR) $(1)/usr/lib/esurfingdialer/iconv/include $(1)/usr/lib/esurfingdialer/iconv/lib
	$(INSTALL_DATA) $(PKG_INSTALL_DIR)/usr/include/iconv.h $(1)/usr/lib/esurfingdialer/iconv/include/
	$(CP) $(PKG_INSTALL_DIR)/usr/lib/libiconv.so* $(1)/usr/lib/esurfingdialer/iconv/lib/
	$(INSTALL_DATA) $(PKG_BUILD_DIR)/COPYING.LIB $(1)/usr/lib/esurfingdialer/iconv/
	$(INSTALL_DATA) ./trim-encodings.py $(1)/usr/lib/esurfingdialer/iconv/
endef

define Package/esurfing-libiconv/install
	# Build-only input; the ESurfingDialer core bundles this shared object.
endef
$(eval $(call BuildPackage,esurfing-libiconv))
