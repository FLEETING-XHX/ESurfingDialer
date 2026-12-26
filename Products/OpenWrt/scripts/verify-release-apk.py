"""Verify OpenWrt APK metadata, payload and target ABI using the SDK apk tool."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


tool, directory, architecture = sys.argv[1:]
release = Path(directory).resolve()
repo = Path(__file__).resolve().parents[3]
loaders = {
    "x86_64": "ld-musl-x86_64.so.1",
    "aarch64_cortex-a53": "ld-musl-aarch64.so.1",
    "arm_cortex-a7_neon-vfpv4": "ld-musl-armhf.so.1",
}


def apk(*args):
    return subprocess.check_output([tool, "--allow-untrusted", *args], text=True)


def verify_package(package, name, arch):
    metadata = json.loads(apk("adbdump", "--format", "json", str(package)))["info"]
    assert metadata["name"] == name and metadata["arch"] == arch
    assert package.name == f"{name}-{metadata['version']}.apk"
    assert not any("libiconv" in dep for dep in metadata.get("depends", []))
    return metadata


core = next(release.glob("esurfingdialer-*.apk"))
luci = next(release.glob("luci-app-esurfingdialer-*.apk"))
core_info = verify_package(core, "esurfingdialer", architecture)
luci_info = verify_package(luci, "luci-app-esurfingdialer", "noarch")
assert "esurfingdialer>=3.0.1-r1" in luci_info["depends"], luci_info["depends"]
assert core_info["version"] == "3.0.1-r1" and luci_info["version"] == "3.0.1-r1"
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    apk("extract", "--destination", str(root), str(core), str(luci))
    config = root / "etc/config/esurfingdialer"
    secret = root / "etc/esurfingdialer/password"
    assert config.stat().st_mode & 0o777 == secret.stat().st_mode & 0o777 == 0o600
    assert b"option enabled '0'" in config.read_bytes() and not secret.read_bytes().strip()
    conffiles = (root / "lib/apk/packages/esurfingdialer.conffiles").read_text().splitlines()
    assert "/etc/config/esurfingdialer" in conffiles and "/etc/esurfingdialer/password" in conffiles
    assert (root / "lib/apk/packages/esurfingdialer.rusers").read_text().strip() == "esurfing:esurfing"
    source = repo / "Products/OpenWrt/package"
    for package, original, installed in (
        ("esurfingdialer", "esurfingdialer.init", "etc/init.d/esurfingdialer"),
        ("esurfingdialer", "esurfing-credentials.sh", "usr/libexec/esurfing-credentials.sh"),
        ("luci-app-esurfingdialer", "overview.js", "www/luci-static/resources/view/esurfingdialer/overview-3-0-1.js"),
        ("luci-app-esurfingdialer", "rpc", "usr/libexec/rpcd/esurfingdialer"),
        ("luci-app-esurfingdialer", "acl.json", "usr/share/rpcd/acl.d/luci-app-esurfingdialer.json"),
        ("luci-app-esurfingdialer", "menu.json", "usr/share/luci/menu.d/luci-app-esurfingdialer.json"),
    ):
        assert (root / installed).read_bytes() == (source / package / "files" / original).read_bytes(), installed
    private = root / "usr/lib/esurfingdialer"
    assert (private / "libiconv.so.2.6.1").stat().st_size < 500000
    assert (private / "libxml2.so.16.0.5").stat().st_size < 400000
    binary = root / "usr/sbin/esurfing-native"
    headers = subprocess.check_output(["readelf", "-l", str(binary)], text=True)
    assert f"/lib/{loaders[architecture]}" in headers
    dynamic = subprocess.check_output(["readelf", "-d", str(binary)], text=True)
    assert "[/usr/lib/esurfingdialer]" in dynamic
    if architecture.startswith("arm_"):
        assert "hard-float ABI" in subprocess.check_output(["readelf", "-h", str(binary)], text=True)
    inputs = json.loads((root / "usr/share/esurfingdialer/source-inputs.json").read_text())["inputs"]
    for name, digest in inputs.items():
        assert hashlib.sha256((repo / "Products/DockerCpp" / name).read_bytes()).hexdigest() == digest, name
print(f"PASS {architecture}: APK metadata, private libraries, configuration and {len(inputs)} source inputs")
