"""Exercise release installation and reinstall on an isolated OpenWrt rootfs.

Use only the dependencies built by the matching SDK, via a local repository.
ARM guests require binfmt/QEMU support for chroot and package scripts.
"""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def install_test(build, sdk, release, version, arch, fmt):
    root = build / "roots" / f"{version}-{arch}"
    release_info = (root / "etc/openwrt_release").read_text()
    assert f"DISTRIB_RELEASE='{version}'" in release_info
    assert f"DISTRIB_ARCH='{arch}'" in release_info
    tmp = root / "tmp"
    installed_manifest = tmp / "esurfing-release-installed.sha256"
    installed_manifest.unlink(missing_ok=True)
    dependencies = tmp / "esurfing-sdk-deps"
    dependencies.mkdir(parents=True, exist_ok=True)
    for p in (sdk / "bin").rglob(f"*.{fmt}"):
        dest = dependencies / p.name
        if dest.exists():
            assert dest.read_bytes() == p.read_bytes(), p
        else:
            shutil.copyfile(p, dest)

    guest = ["chroot", str(root)]
    for name, minor in (("null", 3), ("random", 8), ("urandom", 9)):
        device = root / "dev" / name
        if not device.exists():
            os.mknod(device, stat.S_IFCHR | 0o666, os.makedev(1, minor))
    (tmp / "lock").mkdir(exist_ok=True)

    packages = []
    manifest = (release / "SHA256SUMS").read_bytes()
    for line in manifest.decode().splitlines():
        digest, name = line.split(maxsplit=1)
        assert Path(name).name == name and name.endswith(f".{fmt}")
        data = (release / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, name
        (tmp / name).write_bytes(data)
        packages.append(f"/tmp/{name}")
    assert len(packages) == 2

    if fmt == "apk":
        tool = sdk / "staging_dir/host/bin/apk"
        files = sorted(dependencies.glob("*.apk"))
        run(str(tool), "mkndx", "--allow-untrusted", "-o",
            str(dependencies / "packages.adb"), *map(str, files))
        (tmp / "esurfing-local-repos").write_text("/tmp/esurfing-sdk-deps/packages.adb\n")
        manager = [*guest, "/usr/bin/apk", "--no-network", "--allow-untrusted",
                   "--repositories-file", "/tmp/esurfing-local-repos"]
        run(*manager, "add", *packages)
        reinstall = [*manager, "add", "--force-reinstall", *packages]
    else:
        tool = sdk / "scripts/ipkg-make-index.sh"
        env = dict(os.environ, MKHASH=str(sdk / "staging_dir/host/bin/mkhash"))
        index = run("bash", str(tool), ".", cwd=dependencies, env=env, capture_output=True).stdout
        (dependencies / "Packages").write_text(index)
        # opkg loads the standard conf.d even when -f is supplied.
        for conf in (root / "etc/opkg").glob("*.conf"):
            conf.rename(tmp / ("original-opkg-" + conf.name))
        (tmp / "esurfing-local-repos").write_text(
            f"arch all 1\narch {arch} 10\ndest root /\nlists_dir ext /tmp/esurfing-lists\n"
            "src sdk file:///tmp/esurfing-sdk-deps\n"
        )
        manager = [*guest, "/bin/opkg", "-f", "/tmp/esurfing-local-repos"]
        run(*manager, "update")
        run(*manager, "install", *packages)
        reinstall = [*manager, "--force-reinstall", "install", *packages]

    config = root / "etc/config/esurfingdialer"
    original = config.read_bytes()
    fixture = original + b"\n# synthetic configuration preservation check\n"
    config.write_bytes(fixture)
    try:
        result = run(*reinstall, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout, end="")
        assert "skipped" not in result.stdout.lower(), "package manager skipped the reinstall"
        if fmt == "apk":
            assert result.stdout.count("Reinstalling ") == len(packages), result.stdout
        assert config.read_bytes() == fixture, "package reinstall replaced configuration"
    finally:
        config.write_bytes(original)
    result = run(*guest, "/usr/sbin/esurfing-native", "--version", capture_output=True)
    assert "3.0.1 (stable)" in result.stdout
    assert (root / "www/luci-static/resources/view/esurfingdialer/overview-3-0-1.js").is_file()
    assert not (root / "usr/lib/libiconv.so.2").exists(), "expected private iconv only"
    assert "esurfing:" in (root / "etc/passwd").read_text()
    run(*guest, "/usr/libexec/esurfing-prepare")
    assert (release / "SHA256SUMS").read_bytes() == manifest
    for line in manifest.decode().splitlines():
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((release / name).read_bytes()).hexdigest() == digest
    fingerprint = hashlib.sha256(manifest).hexdigest()
    installed_manifest.write_text(fingerprint + "\n", encoding="ascii")
    print(f"PASS {version} {arch} {fmt}: package install, config preserved, stable core and LuCI")
    print(f"PACKAGE_SHA256SUMS {fingerprint}")


if __name__ == "__main__":
    build, release, version, arch, fmt = sys.argv[1:]
    build = Path(build).resolve()
    install_test(build, build / f"sdk-{version}-{arch}", Path(release).resolve(), version, arch, fmt)
