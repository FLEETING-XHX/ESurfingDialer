"""Apply the ESurfingDialer encoding selection to pinned GNU libiconv 1.17.

Preserve the IDs used by the generated alias, flags and canonical-name tables.
Only selected codecs have conversion function pointers in the dispatch table.
Unselected names are rejected before these pointers can be used.
"""
from pathlib import Path
import re
import sys

KEEP = {
    "ascii", "utf8", "utf16", "utf16be", "utf16le", "utf32", "utf32be", "utf32le",
    "ucs2", "ucs2be", "ucs2le", "ucs4", "ucs4be", "ucs4le",
    "ucs2internal", "ucs2swapped", "ucs4internal", "ucs4swapped",
    "euc_cn", "ces_gbk", "cp936", "gb18030", "ces_big5", "cp950",
    "big5hkscs1999", "big5hkscs2001", "big5hkscs2004", "big5hkscs2008",
    "iso8859_1", "iso8859_15", "cp1252",
}


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"unexpected upstream source near {old!r}")
    return source.replace(old, new, 1)


def main(directory):
    lib = Path(directory) / "lib"
    definitions = (lib / "encodings.def").read_text(encoding="utf-8")
    entries = re.findall(
        r"^DEFENCODING\(\(.*?^\s*\),\s*(\w+),\s*"
        r"(\{[^}]+\}),\s*(\{[^}]+\})\)",
        definitions, re.MULTILINE | re.DOTALL,
    )
    selected = {name: (decoder, encoder) for name, decoder, encoder in entries if name in KEEP}
    if selected.keys() != KEEP:
        raise ValueError(f"missing upstream codecs: {KEEP - selected.keys()}")

    iconv = lib / "iconv.c"
    source = iconv.read_text(encoding="utf-8")
    start = source.index("static struct encoding const all_encodings[]")
    end = source.index("#undef DEFALIAS", start)
    rows = [
        f"  [ei_{name}] = {{ {decoder}, {encoder}, ei_{name}_oflags }},"
        for name, (decoder, encoder) in selected.items()
    ]
    table = (
        "/* ESurfingDialer change (2026-11-20): retain selected codecs only. */\n"
        "static struct encoding const all_encodings[ei_for_broken_compilers_that_dont_like_trailing_commas] = {\n"
        + "\n".join(rows)
        + "\n};\n"
        + "static int encoding_enabled (unsigned int index)\n"
        + "{\n  return all_encodings[index].ifuncs.xxx_mbtowc != NULL;\n}\n"
    )
    source = source[:start] + table + source[end:]
    source = replace_once(source, "&& p->encoding_index != ei_local_char",
                          "&& encoding_enabled(p->encoding_index)\n          && p->encoding_index != ei_local_char")
    source = replace_once(source, "      aliasbuf[j].name = stringpool2 + sysdep_aliases[i].name;",
                          "      if (!encoding_enabled(sysdep_aliases[i].encoding_index))\n        continue;\n"
                          "      aliasbuf[j].name = stringpool2 + sysdep_aliases[i].name;")
    source = replace_once(source, "  return all_canonical[index] + pool;",
                          "  if (!encoding_enabled(index))\n    goto invalid;\n  return all_canonical[index] + pool;")
    iconv.write_text(source, encoding="utf-8")

    opener = lib / "iconv_open1.h"
    # Shared by iconv_open and iconv_open_into, after resolving aliases and locale.
    with opener.open("a", encoding="utf-8") as stream:
        stream.write("\n/* ESurfingDialer: reject converters omitted at build time. */\n"
                     "if (!encoding_enabled(from_index) || !encoding_enabled(to_index))\n"
                     "  goto invalid;\n")


if __name__ == "__main__":
    main(sys.argv[1])
