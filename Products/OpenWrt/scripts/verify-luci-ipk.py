"""Verify UI IPK payload and its constrained RPC permissions."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

ipk = Path(sys.argv[1])
source = Path(__file__).resolve().parents[1] / 'package/luci-app-esurfingdialer/files'
with tarfile.open(ipk, 'r:gz') as outer:
    parts = {m.name.removeprefix('./'): outer.extractfile(m).read() for m in outer if m.isfile()}
with tarfile.open(fileobj=io.BytesIO(parts['control.tar.gz']), mode='r:gz') as control:
    files = {m.name.removeprefix('./'): control.extractfile(m).read() for m in control if m.isfile()}
    metadata = dict(line.split(': ', 1) for line in files['control'].decode().splitlines() if ': ' in line and not line.startswith(' '))
    assert metadata['Architecture'] == 'all'
    assert metadata['Version'] == '3.0.0-r8'
    assert 'esurfingdialer (>= 3.0.0-r9)' in metadata['Depends']
with tarfile.open(fileobj=io.BytesIO(parts['data.tar.gz']), mode='r:gz') as data:
    files = {m.name.removeprefix('./'): (m, data.extractfile(m).read()) for m in data if m.isfile()}
    mapping = {'overview.js':'www/luci-static/resources/view/esurfingdialer/overview-r8.js',
               'rpc':'usr/libexec/rpcd/esurfingdialer',
               'acl.json':'usr/share/rpcd/acl.d/luci-app-esurfingdialer.json',
               'menu.json':'usr/share/luci/menu.d/luci-app-esurfingdialer.json'}
    for original, target in mapping.items():
        assert files[target][1] == (source / original).read_bytes(), original
        assert files[target][0].mode == (0o755 if original == 'rpc' else 0o644)
    acl = json.loads(files[mapping['acl.json']][1])['luci-app-esurfingdialer']
    assert acl['read']['ubus']['esurfingdialer'] == ['get_status', 'get_logs']
    assert set(acl['write']) == {'ubus'}
print(json.dumps(dict(package=ipk.name,bytes=ipk.stat().st_size,sha256=hashlib.sha256(ipk.read_bytes()).hexdigest(),
                      architecture='all',core_minimum='3.0.0-r9',payload_matches_source=True,restricted_acl=True),indent=2))
