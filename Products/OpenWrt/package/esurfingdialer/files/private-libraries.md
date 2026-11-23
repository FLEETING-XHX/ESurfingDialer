# 私有字符转换与 XML 库

libxml2 2.14.5 与 GNU libiconv 1.17 由匹配的 OpenWrt 24.10.8 SDK 构建，放在 /usr/lib/esurfingdialer；不替换系统库。GNU libiconv 共享库遵循随附 LGPL 2.1 许可。可替换本目录的兼容共享库，也可按仓库 Products/OpenWrt/scripts/build-ipk.sh 和包 Makefile 重新构建。库的安全更新需要随应用更新。

源码：
- https://download.gnome.org/sources/libxml2/2.14/libxml2-2.14.5.tar.xz
- https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.17.tar.gz
- https://github.com/openwrt/openwrt/tree/v24.10.8/package/libs/libxml2
- https://github.com/openwrt/openwrt/tree/v24.10.8/package/libs/libiconv-full

本机 SDK 的官方源码归档、补丁与构建配置保留在构建环境。程序通过 RUNPATH 使用这些共享库，允许按 LGPL 进行调试和替换；没有把 libiconv 静态链接进认证程序。

核心 r7 起使用独立的 esurfing-libxml2 构建，保留 XML 解析、输出、线程和 iconv。编译选项随包保存在 private-xml-build-options.txt。

核心 r8 起使用独立的 esurfing-libiconv 构建。保留 ASCII、UTF-8、UTF-16/32、UCS-2/4、GB18030、GBK、CP936、GB2312、Big5、CP950、Big5-HKSCS、ISO-8859-1/15、Windows-1252 及其 GNU libiconv 别名。其他编码由 iconv_open 返回 EINVAL。基于以上 GNU 源码归档，通过随包的 libiconv-trim-encodings.py 应用裁剪，再按 esurfing-libiconv 的 Makefile 构建。
