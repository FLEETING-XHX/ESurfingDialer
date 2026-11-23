/* Compare the installed private library with the full GNU libiconv under musl. */
#include <dlfcn.h>
#include <errno.h>
#include <iconv.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

struct codec {
    const char *name;
    int sweep_bytes;
};

static const struct codec codecs[] = {
    {"ASCII", 1}, {"UTF-8", 2},
    {"UTF-16", 2}, {"UTF-16BE", 2}, {"UTF-16LE", 2},
    {"UTF-32", 0}, {"UTF-32BE", 0}, {"UTF-32LE", 0},
    {"UCS-2", 0}, {"UCS-2BE", 0}, {"UCS-2LE", 0},
    {"UCS-4", 0}, {"UCS-4BE", 0}, {"UCS-4LE", 0},
    {"UCS-2-INTERNAL", 0}, {"UCS-2-SWAPPED", 0},
    {"UCS-4-INTERNAL", 0}, {"UCS-4-SWAPPED", 0},
    {"GB18030", 2}, {"GBK", 2}, {"CP936", 2}, {"GB2312", 2},
    {"Big5", 2}, {"CP950", 2}, {"Big5-HKSCS:1999", 2},
    {"Big5-HKSCS:2001", 2}, {"Big5-HKSCS:2004", 2}, {"Big5-HKSCS:2008", 2},
    {"ISO-8859-1", 1}, {"ISO-8859-15", 1}, {"Windows-1252", 1}
};

struct library {
    iconv_t (*open)(const char *, const char *);
    size_t (*convert)(iconv_t, char **, size_t *, char **, size_t *);
    int (*close)(iconv_t);
    const char *(*canonicalize)(const char *);
    void (*list)(int (*)(unsigned, const char *const *, void *), void *);
    int (*open_into)(const char *, const char *, iconv_allocation_t *);
};

static struct library full, small;
static unsigned long comparisons, alias_count, codec_count;

static void fail(const char *message, const char *codec, unsigned value) {
    fprintf(stderr, "%s: %s (0x%x)\n", message, codec, value);
    exit(1);
}

static void *symbol(void *handle, const char *name) {
    void *pointer = dlsym(handle, name);
    if (!pointer) fail("dlsym", name, 0);
    return pointer;
}

static struct library load(const char *path) {
    void *handle = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!handle) fail(dlerror(), path, 0);
    return (struct library){
        symbol(handle, "libiconv_open"), symbol(handle, "libiconv"),
        symbol(handle, "libiconv_close"), symbol(handle, "iconv_canonicalize"),
        symbol(handle, "libiconvlist"), symbol(handle, "libiconv_open_into")
    };
}

struct result {
    char bytes[32];
    size_t written, remaining, rc;
    int error;
};

static struct result convert(const struct library *lib, iconv_t cd,
                             char *input, size_t size, size_t capacity) {
    struct result r = {.remaining = size};
    lib->convert(cd, NULL, NULL, NULL, NULL);
    char *out = r.bytes;
    size_t available = capacity;
    r.rc = lib->convert(cd, &input, &r.remaining, &out, &available);
    if (r.rc != (size_t)-1) {
        size_t flushed = lib->convert(cd, NULL, NULL, &out, &available);
        r.rc = flushed == (size_t)-1 ? flushed : r.rc + flushed;
    }
    r.error = r.rc == (size_t)-1 ? errno : 0;
    r.written = capacity - available;
    return r;
}

static void compare(iconv_t a, iconv_t b, char *data, size_t size,
                    size_t capacity, const char *name, unsigned case_id) {
    struct result x = convert(&full, a, data, size, capacity);
    struct result y = convert(&small, b, data, size, capacity);
    if (x.rc != y.rc || x.error != y.error || x.remaining != y.remaining ||
        x.written != y.written || memcmp(x.bytes, y.bytes, x.written))
        fail("different conversion", name, case_id);
    ++comparisons;
}

/* Walk the full library's alias groups, then verify every alias for kept groups. */
static int compare_aliases(unsigned count, const char *const *names, void *unused) {
    (void)unused;
    const char *canonical = full.canonicalize(names[0]);
    for (size_t i = 0; i < sizeof(codecs) / sizeof(*codecs); ++i) {
        if (strcmp(canonical, full.canonicalize(codecs[i].name))) continue;
        for (unsigned j = 0; j < count; ++j) {
            iconv_t in = small.open("UTF-8", names[j]);
            iconv_t out = small.open(names[j], "UTF-8");
            iconv_allocation_t allocated;
            if (in == (iconv_t)-1 || out == (iconv_t)-1 ||
                small.open_into("UTF-8", names[j], &allocated) ||
                strcmp(canonical, small.canonicalize(names[j])))
                fail("alias rejected or misidentified", names[j], j);
            small.close(in);
            small.close(out);
            ++alias_count;
        }
        return 0;
    }
    return 0;
}

static int count_supported(unsigned count, const char *const *names, void *unused) {
    (void)count;
    (void)names;
    (void)unused;
    ++codec_count;
    return 0;
}

static void test_codec(const struct codec *codec) {
    const char *name = codec->name;
    iconv_t encode_full = full.open(name, "UTF-32BE");
    iconv_t encode_small = small.open(name, "UTF-32BE");
    iconv_t decode_full = full.open("UTF-8", name);
    iconv_t decode_small = small.open("UTF-8", name);
    if (encode_full == (iconv_t)-1 || encode_small == (iconv_t)-1 ||
        decode_full == (iconv_t)-1 || decode_small == (iconv_t)-1)
        fail("missing codec", name, 0);

    for (unsigned cp = 0; cp <= 0x10ffff; ++cp) {
        if (cp >= 0xd800 && cp <= 0xdfff) continue;
        char scalar[] = {0, cp >> 16, cp >> 8, cp};
        compare(encode_full, encode_small, scalar, sizeof(scalar), 32, name, cp);
        struct result encoded = convert(&full, encode_full, scalar, sizeof(scalar), 32);
        if (!encoded.error) {
            compare(decode_full, decode_small, encoded.bytes, encoded.written, 32, name, cp);
            if (cp < 128 || cp == 0x4e2d || cp == 0x10000 || cp == 0x10ffff) {
                compare(encode_full, encode_small, scalar, sizeof(scalar), 0, name, cp);
                compare(decode_full, decode_small, encoded.bytes, encoded.written, 0, name, cp);
            }
        }
    }
    for (unsigned n = 1; n <= (unsigned)codec->sweep_bytes; ++n) {
        for (unsigned value = 0; value < (1u << (n * 8)); ++value) {
            char bytes[] = {n == 1 ? value : value >> 8, value};
            compare(decode_full, decode_small, bytes, n, 32, name, value);
        }
    }
    if (!strcmp(name, "GB18030")) {
        for (unsigned lead = 0x81; lead <= 0xfe; ++lead)
            for (unsigned a = '0'; a <= '9'; ++a)
                for (unsigned trail = 0x81; trail <= 0xfe; ++trail)
                    for (unsigned b = '0'; b <= '9'; ++b) {
                        char data[] = {lead, a, trail, b};
                        compare(decode_full, decode_small, data, sizeof(data), 32, name, lead << 24 | a << 16 | trail << 8 | b);
                    }
    }
    full.close(encode_full);
    small.close(encode_small);
    full.close(decode_full);
    small.close(decode_small);
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    full = load(argv[1]);
    small = load(argv[2]);
    if (full.open == small.open || full.convert == small.convert)
        fail("comparison must load distinct libraries", "dlopen", 0);
    small.list(count_supported, NULL);
    if (codec_count != sizeof(codecs) / sizeof(*codecs))
        fail("unexpected codec count", "iconvlist", codec_count);
    full.list(compare_aliases, NULL);
    if (alias_count < codec_count) fail("alias groups not covered", "iconvlist", alias_count);
    const char *excluded[] = {"SHIFT_JIS", "EUC-KR", "KOI8-R", "WINDOWS-1251"};
    for (unsigned i = 0; i < sizeof(excluded) / sizeof(*excluded); ++i) {
        errno = 0;
        if (small.open("UTF-8", excluded[i]) != (iconv_t)-1 || errno != EINVAL)
            fail("excluded codec accepted", excluded[i], 0);
    }
    for (size_t i = 0; i < sizeof(codecs) / sizeof(*codecs); ++i)
        test_codec(&codecs[i]);
    printf("%lu codecs, %lu aliases, %lu matching conversions\n",
           codec_count, alias_count, comparisons);
    return 0;
}
