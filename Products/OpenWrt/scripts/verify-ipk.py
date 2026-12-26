"""Verify delivered IPK metadata, permissions, native ABI and profile bytes."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ipk = Path(sys.argv[1])
architecture = sys.argv[2] if len(sys.argv) > 2 else 'x86_64'
loaders = {
    'x86_64': '/lib/ld-musl-x86_64.so.1',
    'aarch64_cortex-a53': '/lib/ld-musl-aarch64.so.1',
    'arm_cortex-a7_neon-vfpv4': '/lib/ld-musl-armhf.so.1',
}
repo = Path(__file__).resolve().parents[3]
with tarfile.open(ipk, 'r:gz') as outer:
    parts = {member.name.removeprefix('./'): outer.extractfile(member).read()
             for member in outer if member.isfile()}
assert parts['debian-binary'] == b'2.0\n'
with tarfile.open(fileobj=io.BytesIO(parts['control.tar.gz']), mode='r:gz') as control:
    files = {member.name.removeprefix('./'): control.extractfile(member).read()
             for member in control if member.isfile()}
metadata = dict(line.split(': ', 1) for line in files['control'].decode().splitlines()
                if ': ' in line and not line.startswith(' '))
assert metadata['Architecture'] == architecture
assert metadata['Version'] in ('3.0.0-r1', '3.0.0-r2', '3.0.0-r3', '3.0.0-r4', '3.0.0-r5', '3.0.0-r6', '3.0.0-r7', '3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1')
dependencies = ['libstdcpp6', 'libcurl4', 'libopenssl3', 'liblzma', 'zlib', 'ca-bundle']
if metadata['Version'] not in ('3.0.0-r3', '3.0.0-r4', '3.0.0-r5', '3.0.0-r6', '3.0.0-r7', '3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
    dependencies.append('libiconv-full2')
else:
    assert 'libiconv' not in metadata['Depends']
for dependency in dependencies:
    assert dependency in metadata['Depends'].split(', '), dependency
assert '/etc/config/esurfingdialer' in files['conffiles'].decode()
assert '/etc/esurfingdialer/password' in files['conffiles'].decode()
with tarfile.open(fileobj=io.BytesIO(parts['data.tar.gz']), mode='r:gz') as data:
    members = {member.name.removeprefix('./'): member for member in data}
    def read(name):
        return data.extractfile(members[name]).read()
    assert members['etc/config/esurfingdialer'].mode == 0o600
    assert members['etc/esurfingdialer/password'].mode == 0o600
    if metadata['Version'] in ('3.0.0-r2', '3.0.0-r3', '3.0.0-r4', '3.0.0-r5', '3.0.0-r6', '3.0.0-r7', '3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
        adapter = repo / 'Products/OpenWrt/package/esurfingdialer/files'
        assert read('etc/init.d/esurfingdialer') == (adapter / 'esurfingdialer.init').read_bytes()
        assert read('usr/libexec/esurfingdialer-run') == (adapter / 'esurfingdialer-run').read_bytes()
        assert b'\r' not in read('etc/init.d/esurfingdialer')
        assert b'\r' not in read('usr/libexec/esurfingdialer-run')
    if metadata['Version'] in ('3.0.0-r6', '3.0.0-r7', '3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
        assert members['usr/libexec/esurfing-prepare'].mode == 0o755
    if metadata['Version'] in ('3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
        assert read('usr/libexec/esurfing-credentials.sh') == (adapter / 'esurfing-credentials.sh').read_bytes()
        assert b'\r' not in read('usr/libexec/esurfing-credentials.sh')
    assert not read('etc/esurfingdialer/password').strip()
    assert b"option enabled '0'" in read('etc/config/esurfingdialer')
    for name in ('usr/sbin/esurfing-native', 'etc/init.d/esurfingdialer', 'usr/libexec/esurfingdialer-run'):
        assert members[name].mode == 0o755
    profile = gzip.decompress(read('usr/share/esurfingdialer/profiles/android32-2082-loader.so.gz'))
    assert hashlib.sha256(profile).hexdigest() == '69948f5005c308166f7de48a0520edde792ad786ed3bf52d6d0d674d6b055a3c'
    if metadata['Version'] in ('3.0.0-r7', '3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
        options = read('usr/share/esurfingdialer/private-xml-build-options.txt').decode()
        for feature in ('ICONV', 'THREADS', 'OUTPUT'):
            assert f'LIBXML2_WITH_{feature}:BOOL=ON' in options, feature
        for feature in ('HTML', 'XPATH', 'VALID', 'CATALOG', 'DEBUG', 'PATTERN', 'REGEXPS', 'XINCLUDE'):
            assert f'LIBXML2_WITH_{feature}:BOOL=OFF' in options, feature
        xml = next(name for name in members if name.endswith('libxml2.so.16.0.5'))
        assert members[xml].size < 400000
    if metadata['Version'] in ('3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
        iconv = next(name for name in members if name.endswith('libiconv.so.2.6.1'))
        assert members[iconv].size < 500000
        trim_source = repo / 'Products/OpenWrt/package/esurfing-libiconv/trim-encodings.py'
        assert read('usr/share/esurfingdialer/licenses/libiconv-trim-encodings.py') == trim_source.read_bytes()
    inputs = json.loads(read('usr/share/esurfingdialer/source-inputs.json'))
    for name, digest in inputs['inputs'].items():
        assert hashlib.sha256((repo / 'Products/DockerCpp' / name).read_bytes()).hexdigest() == digest, name
    binary = read('usr/sbin/esurfing-native')
    assert any(name.startswith('usr/lib/esurfingdialer/libxml2.so.') for name in members)
    assert not any(name.startswith('usr/lib/libxml2.so.') for name in members)
    if metadata['Version'] in ('3.0.0-r3', '3.0.0-r4', '3.0.0-r5', '3.0.0-r6', '3.0.0-r7', '3.0.0-r8', '3.0.0-r9', '3.0.1-r1', '3.0.2-r1'):
        assert any(name.startswith('usr/lib/esurfingdialer/libiconv.so.') for name in members)
        assert not any(name.startswith('usr/lib/libiconv.so.') for name in members)
        assert members['usr/libexec/esurfing-logread'].mode == 0o755
    with tempfile.NamedTemporaryFile() as f:
        f.write(binary)
        f.flush()
        elf = subprocess.check_output(['readelf', '-l', f.name], text=True)
        assert loaders[architecture] in elf
        if architecture.startswith('arm_'):
            header = subprocess.check_output(['readelf', '-h', f.name], text=True)
            assert 'hard-float ABI' in header
        dynamic = subprocess.check_output(['readelf', '-d', f.name], text=True)
        assert '/usr/lib/esurfingdialer' in dynamic
    print(json.dumps(dict(package=ipk.name, version=metadata['Version'],
                         architecture=metadata['Architecture'], dependencies=metadata['Depends'],
                         bytes=ipk.stat().st_size, sha256=hashlib.sha256(ipk.read_bytes()).hexdigest(),
                         binary_sha256=hashlib.sha256(binary).hexdigest(),
                         source_inputs_verified=len(inputs['inputs']), profile_verified=True,
                         disabled_by_default=True, musl=True), indent=2))
