"""opkg configuration/state preservation in the disposable OpenWrt rootfs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
assert root == Path('/opt/openwrt/rootfs')
config = root / 'etc/config/esurfingdialer'
password = root / 'etc/esurfingdialer/password'
state = root / 'etc/esurfingdialer/state/device-state.json'
assert b"option enabled '0'" in config.read_bytes()
saved = {p: p.read_bytes() if p.exists() else None for p in (config, password, state)}
release = sys.argv[2] if len(sys.argv) > 2 else 'r1'
assert release in ('r1', 'r2', 'r3')
package = f'/tmp/ipks/esurfingdialer_3.0.0-{release}_x86_64.ipk'
app = f'/tmp/ipks/luci-app-esurfingdialer_3.0.0-{release}_all.ipk'

def run(*args):
    result = subprocess.run(['chroot', str(root), *args], capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError((args, result.returncode, result.stdout, result.stderr))
    return result

try:
    config.write_bytes(saved[config] + b'\n# synthetic preservation fixture\n')
    password.write_text('synthetic-opkg-preservation-password\n')
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text('{"fixture":"not-a-real-device-identity"}\n')
    account_secret = None
    if release != 'r1':
        response = subprocess.run(['chroot', str(root), '/usr/libexec/rpcd/esurfingdialer', 'call', 'save_account'],
                                  input=json.dumps(dict(id='', label='preservation fixture', username='synthetic', password='synthetic-profile-password'))+'\n',
                                  capture_output=True, text=True, check=True)
        data = json.loads(response.stdout)
        assert data['ok'], data
        account_secret = root / 'etc/esurfingdialer/accounts' / data['id']
        saved[account_secret] = None
    expected = {p: p.read_bytes() for p in saved}
    run('/bin/opkg', 'install', '--force-reinstall', package)
    assert all(p.read_bytes() == data for p, data in expected.items())
    if release != 'r1':
        run('/bin/opkg', 'remove', 'luci-app-esurfingdialer')
    run('/bin/opkg', 'remove', 'esurfingdialer')
    assert state.read_bytes() == expected[state]
    if account_secret:
        assert account_secret.read_bytes() == expected[account_secret]
    for path in (config, password):
        candidates = [path, path.with_name(path.name + '.opkg-save')]
        assert any(p.exists() and p.read_bytes() == expected[path] for p in candidates)
    run('/bin/opkg', 'install', package)
    if release != 'r1':
        run('/bin/opkg', 'install', app)
    assert state.read_bytes() == expected[state]
    print(json.dumps(dict(reinstall_preserves_config_password_state=True,
                          removal_preserves_identity_and_modified_conffiles=True,
                          reinstall_after_remove=True, actual_opkg=True)))
finally:
    for path, data in saved.items():
        if data is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(data)
