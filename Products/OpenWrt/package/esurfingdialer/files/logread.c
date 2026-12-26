#define _GNU_SOURCE
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pwd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

/* No paths or options are accepted from RPC. Pin each directory with a fd,
 * refuse symlinks and hardlinks, and only read regular files owned by the
 * service user. Bound both directory enumeration and output size. */
static void error(const char *code) {
    printf("{\"ok\":false,\"code\":\"%s\"}\n", code);
}
static int log_name(const char *s) {
    if (strlen(s) != 21 || strncmp(s, "dialer-", 7) || strcmp(s + 17, ".log")) return 0;
    for (int i = 7; i < 17; ++i) {
        if (i == 11 || i == 14) { if (s[i] != '-') return 0; }
        else if (!isdigit((unsigned char)s[i])) return 0;
    }
    return 1;
}
static void quoted(const unsigned char *s, size_t size) {
    putchar('"');
    for (size_t i = 0; i < size;) {
        unsigned b = s[i];
        if (b < 128) {
            if (b == '"' || b == '\\') { putchar('\\'); putchar((int)b); }
            else if (b < 32 || b == 127) printf("\\u%04x", b);
            else putchar((int)b);
            ++i;
            continue;
        }
        unsigned n = b >= 0xc2 && b <= 0xdf ? 2 : b >= 0xe0 && b <= 0xef ? 3 : b >= 0xf0 && b <= 0xf4 ? 4 : 0;
        unsigned cp = n ? b & ((1u << (7 - n)) - 1u) : 0;
        int valid = n && i + n <= size;
        for (unsigned j = 1; valid && j < n; ++j) {
            if ((s[i+j] & 0xc0) != 0x80) valid = 0;
            else cp = (cp << 6) | (s[i+j] & 0x3f);
        }
        if (valid && (cp < (n == 2 ? 0x80u : n == 3 ? 0x800u : 0x10000u) || cp > 0x10ffffu || (cp >= 0xd800 && cp <= 0xdfff))) valid = 0;
        if (valid) { fwrite(s + i, 1, n, stdout); i += n; }
        else { fputs("\\ufffd", stdout); ++i; }
    }
    putchar('"');
}
static void result(const char *file, const unsigned char *text, size_t size, int truncated) {
    fputs("{\"ok\":true,\"file\":", stdout); quoted((const unsigned char *)file, strlen(file));
    fputs(",\"text\":", stdout); quoted(text, size);
    printf(",\"truncated\":%s}\n", truncated ? "true" : "false");
}
int main(int argc, char **argv) {
    (void)argv;
    if (argc != 1) { error("INVALID_ARGUMENT"); return 0; }
    struct passwd *account = getpwnam("esurfing");
    if (!account) { error("LOG_UNAVAILABLE"); return 0; }
    int tmp = open("/tmp", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    int app = tmp >= 0 ? openat(tmp, "esurfingdialer", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) : -1;
    if (tmp >= 0) close(tmp);
    if (app < 0) {
        if (errno == ENOENT) result("", (const unsigned char *)"", 0, 0); else error("LOG_UNAVAILABLE");
        return 0;
    }
    int logs = openat(app, "logs", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    close(app);
    if (logs < 0) {
        if (errno == ENOENT) result("", (const unsigned char *)"", 0, 0); else error("LOG_UNAVAILABLE");
        return 0;
    }
    DIR *directory = fdopendir(dup(logs));
    if (!directory) { close(logs); error("LOG_UNAVAILABLE"); return 0; }
    char selected[22] = "";
    struct dirent *entry;
    unsigned entries = 0;
    while ((entry = readdir(directory))) {
        if (++entries > 512) { closedir(directory); close(logs); error("LOG_LIMIT"); return 0; }
        if (log_name(entry->d_name) && strcmp(entry->d_name, selected) > 0) strcpy(selected, entry->d_name);
    }
    closedir(directory);
    if (!*selected) { close(logs); result("", (const unsigned char *)"", 0, 0); return 0; }
    int fd = openat(logs, selected, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_NOCTTY | O_CLOEXEC);
    close(logs);
    struct stat info;
    if (fd < 0 || fstat(fd, &info) || !S_ISREG(info.st_mode) || info.st_uid != account->pw_uid || info.st_nlink != 1 || info.st_size < 0) {
        if (fd >= 0) close(fd);
        error("LOG_UNAVAILABLE"); return 0;
    }
    /* Even worst-case JSON escaping stays below rpcd's output budget. */
    unsigned char buffer[32768];
    off_t offset = info.st_size > (off_t)sizeof(buffer) ? info.st_size - (off_t)sizeof(buffer) : 0;
    size_t want = (size_t)(info.st_size - offset), count = 0;
    while (count < want) {
        ssize_t n = pread(fd, buffer + count, want - count, offset + (off_t)count);
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) { close(fd); error("LOG_UNAVAILABLE"); return 0; }
        if (!n) break;
        count += (size_t)n;
    }
    close(fd);
    size_t begin = 0;
    if (offset) { while (begin < count && buffer[begin++] != '\n') {} }
    unsigned lines = 0;
    size_t end = count;
    if (end && buffer[end-1] == '\n') --end;
    for (size_t i = end; i > begin; --i) {
        if (buffer[i-1] == '\n' && ++lines == 200) { begin = i; break; }
    }
    result(selected, buffer + begin, count - begin, offset || begin);
    return 0;
}
