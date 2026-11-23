#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pwd.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef PREPARE_ROOT
#define PREPARE_ROOT ""
#endif
#ifndef PREPARE_USER
#define PREPARE_USER "esurfing"
#endif
static uid_t uid;
static gid_t gid;
static unsigned entries;
/* Pin every component before changing metadata. Never chown a pathname. */
static int directory(int parent, const char *name, uid_t owner, gid_t group, mode_t mode) {
    if (mkdirat(parent, name, 0700) && errno != EEXIST) return -1;
    int fd = openat(parent, name, O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if (fd < 0) return -1;
    if (fchown(fd, owner, group) || fchmod(fd, mode)) { close(fd); return -1; }
    /* A legacy service-owned /tmp base can be renamed until ownership changes.
     * Refuse a replaced entry; all following operations use the pinned fd. */
    struct stat opened, named;
    if (fstat(fd, &opened) || fstatat(parent, name, &named, AT_SYMLINK_NOFOLLOW) ||
        opened.st_dev != named.st_dev || opened.st_ino != named.st_ino) {
        close(fd); return -1;
    }
    return fd;
}
static int restore(int fd, unsigned depth) {
    if (depth > 8) return -1;
    DIR *dir = fdopendir(dup(fd));
    if (!dir) return -1;
    int ok = 0;
    struct dirent *e;
    while ((e = readdir(dir))) {
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
        if (++entries > 512) { ok = -1; break; }
        struct stat s;
        if (fstatat(fd,e->d_name,&s,AT_SYMLINK_NOFOLLOW)) { ok = -1; break; }
        if (S_ISDIR(s.st_mode)) {
            int child = openat(fd,e->d_name,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
            if (child < 0) { ok = -1; break; }
            ok = restore(child,depth+1);
            if (!ok && (fchown(child,uid,gid) || fchmod(child,0700))) ok = -1;
            close(child);
        } else if (S_ISREG(s.st_mode) && s.st_nlink == 1) {
            int file = openat(fd,e->d_name,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
            struct stat actual;
            if (file < 0) { ok = -1; break; }
            if (fstat(file,&actual) || !S_ISREG(actual.st_mode) || actual.st_nlink != 1 ||
                fchown(file,uid,gid) || fchmod(file,0600)) ok = -1;
            close(file);
        } else ok = -1;
        if (ok) break;
    }
    closedir(dir);
    return ok;
}
int main(int argc, char **argv) {
    (void)argv;
    if (argc != 1 || geteuid() != 0) return 1;
    struct passwd *p = getpwnam(PREPARE_USER);
    if (!p || !p->pw_uid) return 1;
    uid = p->pw_uid; gid = p->pw_gid;
    int tmp = open(PREPARE_ROOT "/tmp",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    int etc = open(PREPARE_ROOT "/etc",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
    if (tmp < 0 || etc < 0) return 1;
    int base = directory(tmp,"esurfingdialer",0,gid,0750);
    int config = directory(etc,"esurfingdialer",0,gid,0710);
    if (base < 0 || config < 0) return 1;
    int state = directory(config,"state",uid,gid,0700);
    int logs = directory(base,"logs",uid,gid,0700);
    int run = directory(base,"run",uid,gid,0700);
    if (state < 0 || logs < 0 || run < 0 || restore(state,0)) {
        fputs("esurfingdialer: unsafe service directory\n",stderr); return 1;
    }
    close(run); close(logs); close(state); close(config); close(base); close(etc); close(tmp);
    return 0;
}
