"""Create one uploadable ZIP per checked release target."""
import hashlib
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile


scripts = Path(__file__).resolve().parent
repo = scripts.parents[2]
packages = repo / "artifacts/packages/OpenWrt/release-v3.0.1"
reports = repo / "artifacts/build/OpenWrt/release"
destination = repo / "artifacts/releases/OpenWrt/v3.0.1"
targets = [line.split()[:4] for line in (scripts / "release-targets.tsv").read_text().splitlines()
           if line and not line.startswith("#")]
readme = scripts.parent / "RELEASE.md"

validated = []
for version, target, arch, fmt in targets:
    key = f"{version}-{arch}"
    folder = packages / key
    manifest = (folder / "SHA256SUMS").read_bytes()
    lines = manifest.decode().splitlines()
    if len(lines) != 2:
        raise ValueError(f"{key}: expected two package checksums")
    contents = []
    for line in lines:
        digest, name = line.split(maxsplit=1)
        if Path(name).name != name or not name.endswith(f".{fmt}"):
            raise ValueError(f"{key}: invalid package entry {name}")
        packaged = folder / name
        if hashlib.sha256(packaged.read_bytes()).hexdigest() != digest:
            raise ValueError(f"{key}: package checksum mismatch for {name}")
        contents.append(packaged)
    if len(set(contents)) != 2 or set(contents) != set(folder.glob(f"*.{fmt}")):
        raise ValueError(f"{key}: package checksums differ from the directory contents")
    stamp = f"PACKAGE_SHA256SUMS {hashlib.sha256(manifest).hexdigest()}"
    for suite, variant in [("install", f" {fmt}"), ("runtime", ""), ("module", "")]:
        log = (reports / key / f"{suite}.log").read_text().splitlines()
        if (len(log) < 2 or log[-1] != stamp
                or not log[-2].startswith(f"PASS {version} {arch}{variant}:")):
            raise ValueError(f"{key}: {suite} did not pass for this package pair")
    if (reports / key / "metadata.verified").read_text().strip() != "\n".join(lines):
        raise ValueError(f"{key}: metadata verification is stale")
    validated.append((version, target, arch, fmt, folder, contents))

destination.mkdir(parents=True, exist_ok=True)
rows = ["openwrt\ttarget\tpackage_arch\tformat\tpackage_install\truntime\tsimulated_authentication\tfield_authentication"]
checksums = []
for version, target, arch, fmt, folder, contents in validated:
    output = destination / f"ESurfingDialer-v3.0.1-OpenWrt-{version}-{arch}-{fmt}.zip"
    with ZipFile(output, "w", compression=ZIP_STORED) as archive:
        for item in [*contents, folder / "SHA256SUMS", folder / "target.txt", readme]:
            archive.write(item, item.name)
    with ZipFile(output) as archive:
        assert archive.testzip() is None
    checksums.append(f"{hashlib.sha256(output.read_bytes()).hexdigest()}  {output.name}")
    runtime = "x86_64 rootfs" if arch == "x86_64" else "QEMU user mode"
    rows.append(f"{version}\t{target}\t{arch}\t{fmt}\tpassed\t{runtime}\tpassed\t"
                + ("r8 baseline verified by user" if version.startswith("24.") and arch == "x86_64" else "pending"))

(destination / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="utf-8")
(destination / "VALIDATION.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
(destination / "RELEASE.md").write_bytes(readme.read_bytes())
print(f"Prepared {len(validated)} verified archives in {destination}")
