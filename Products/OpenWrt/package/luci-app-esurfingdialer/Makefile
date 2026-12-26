include $(TOPDIR)/rules.mk
PKG_NAME:=luci-app-esurfingdialer
PKG_VERSION:=3.0.1
PKG_RELEASE:=1
PKGARCH:=all
include $(INCLUDE_DIR)/package.mk

define Package/luci-app-esurfingdialer
  PKGARCH:=all
  SECTION:=luci
  CATEGORY:=LuCI
  TITLE:=LuCI support for ESurfingDialer
  DEPENDS:=+luci-base +rpcd +jshn +jsonfilter +esurfingdialer
  EXTRA_DEPENDS:=esurfingdialer (>=$(if $(CONFIG_USE_APK),,$(space))3.0.1-r1)
endef
define Build/Compile
endef
define Package/luci-app-esurfingdialer/postinst
#!/bin/sh
if [ -z "$$IPKG_INSTROOT" ]; then
	rm -f /tmp/luci-indexcache.* /tmp/luci-modulecache/*
	/etc/init.d/rpcd reload 2>/dev/null || true
fi
exit 0
endef
define Package/luci-app-esurfingdialer/install
	$(INSTALL_DIR) $(1)/www/luci-static/resources/view/esurfingdialer
	$(INSTALL_DATA) ./files/overview.js $(1)/www/luci-static/resources/view/esurfingdialer/overview-3-0-1.js
	$(INSTALL_DIR) $(1)/usr/share/luci/menu.d $(1)/usr/share/rpcd/acl.d $(1)/usr/libexec/rpcd
	$(INSTALL_DATA) ./files/menu.json $(1)/usr/share/luci/menu.d/luci-app-esurfingdialer.json
	$(INSTALL_DATA) ./files/acl.json $(1)/usr/share/rpcd/acl.d/luci-app-esurfingdialer.json
	$(INSTALL_BIN) ./files/rpc $(1)/usr/libexec/rpcd/esurfingdialer
endef
$(eval $(call BuildPackage,luci-app-esurfingdialer))
