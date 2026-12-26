"""Exercise installed RPC and real procd; synthetic accounts, no authentication."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

root = Path(sys.argv[1]).resolve()
assert (root == Path('/opt/openwrt/rootfs') or
        root.parent == Path('/opt/openwrt/release-matrix/roots'))
config = root / 'etc/config/esurfingdialer'
binary = root / 'usr/sbin/esurfing-native'
password = root / 'etc/esurfingdialer/password'
saved = {p: p.read_bytes() for p in (config, binary, password)}
accounts = root / 'etc/esurfingdialer/accounts'
assert not accounts.exists() or not list(accounts.iterdir())
events = root / 'tmp/esurfingdialer/run/account-events'
events.unlink(missing_ok=True)
processes = []
log = (root / 'tmp/esurfing-accounts-procd.log').open('w')
checks = 0

def run(*args, input=None, ok=True):
    result = subprocess.run(['chroot', str(root), *args], input=input, capture_output=True, text=True, timeout=15)
    if ok and result.returncode:
        raise RuntimeError((args, result.returncode, result.stdout, result.stderr))
    return result

def rpc(method, args=None, code=None):
    global checks
    result = run('/usr/libexec/rpcd/esurfingdialer', 'call', method, input=json.dumps(args or {}) + '\n')
    data = json.loads(result.stdout)
    if code:
        assert not data['ok'] and data['code'] == code, data
    else:
        assert data['ok'], data
    checks += 1
    return data

def wait(predicate):
    end = time.monotonic() + 15
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.2)
    raise RuntimeError('ACCOUNT_FIXTURE_TIMEOUT')

def starts():
    return events.read_text().splitlines() if events.exists() else []

def settings(account, **overrides):
    data = dict(active_account=account, enabled=True, daily_restart_enabled=True, start_hour=4, end_hour=6, apply=True)
    data.update(overrides)
    return data

try:
    for name, minor in [('null', 3), ('random', 8), ('urandom', 9)]:
        device = root / 'dev' / name
        if device.exists() and not stat.S_ISCHR(device.stat().st_mode):
            device.unlink()
        if not device.exists():
            os.mknod(device, stat.S_IFCHR | 0o666, os.makedev(1, minor))
    (root / 'tmp/run/ubus').mkdir(parents=True, exist_ok=True)
    for command in ('/sbin/ubusd', '/sbin/procd'):
        processes.append(subprocess.Popen(['chroot', str(root), command, *(['-S'] if command.endswith('procd') else [])], stdout=log, stderr=log))
        time.sleep(.4)
    wait(lambda: run('/bin/ubus', 'call', 'service', 'list', ok=False).returncode == 0)
    binary.write_text('''#!/bin/sh
set -eu
owner=/tmp/esurfingdialer/run/fixture-owner
events=/tmp/esurfingdialer/run/account-events
mkdir "$owner" || { echo OVERLAP >> "$events"; exit 1; }
trap 'sleep 2; echo "stop:$DIALER_USER" >> "$events"; rmdir "$owner"; exit 0' TERM INT
case "$(cat "$DIALER_PASSWORD_FILE")" in
  'synthetic-alpha') kind=A;;
  'synthetic-beta $() \\ "') kind=B;;
  'synthetic-beta-updated') kind=C;;
  *) echo WRONG_PASSWORD >> "$events"; rmdir "$owner"; exit 1;;
esac
echo "start:$DIALER_USER:$kind" >> "$events"
while :; do sleep 1; done
''')
    binary.chmod(0o755)
    initial = rpc('get_status')
    assert not initial['enabled'] and not initial['accounts']
    run('/sbin/uci', 'set', 'esurfingdialer.main.username=legacy-fixture')
    run('/sbin/uci', 'commit', 'esurfingdialer')
    password.write_bytes(b'\n')
    assert not rpc('get_status')['accounts'][0]['has_password']
    rpc('configure', settings('legacy'), 'INVALID_ACCOUNT')
    rpc('save_account', dict(id='', label='main', username='alpha', password=''), 'PASSWORD_REQUIRED')
    rpc('save_account', dict(id='../escape', label='bad', username='bad', password='synthetic'), 'INVALID_ACCOUNT')
    rpc('save_account', dict(id='', label='bad', username='bad\nuser', password='synthetic'), 'INVALID_USERNAME')
    alpha = rpc('save_account', dict(id='', label='<script>not executable</script>', username='alpha', password='synthetic-alpha'))['id']
    beta_secret = 'synthetic-beta $() \\ "'
    beta = rpc('save_account', dict(id='', label='备用账号', username='beta', password=beta_secret))['id']
    assert (accounts / beta).read_text() == beta_secret + '\n'
    assert (accounts.stat().st_mode & 0o777) == 0o700
    assert ((accounts / beta).stat().st_mode & 0o777) == 0o600
    status = rpc('get_status')
    assert 'synthetic-alpha' not in json.dumps(status) and beta_secret not in json.dumps(status)
    rpc('configure', settings(alpha, start_hour=7, end_hour=6), 'INVALID_WINDOW')
    rpc('configure', settings('../escape'), 'INVALID_ACCOUNT')
    rpc('configure', settings(alpha, apply=False))
    time.sleep(.4)
    assert not starts() and rpc('get_status')['pending_apply']
    rpc('configure', settings(alpha))
    wait(lambda: 'start:alpha:A' in starts())
    assert not rpc('get_status')['authenticated']
    service = json.loads(run('/bin/ubus', 'call', 'service', 'list', input=None).stdout)
    pid = next(iter(service['esurfingdialer']['instances'].values()))['pid']
    prepare = root / 'usr/libexec/esurfing-prepare'
    prepare.rename(prepare.with_suffix('.fixture'))
    try:
        rpc('configure', settings(beta), 'APPLY_FAILED')
        assert rpc('get_status')['pending_apply']
        service = json.loads(run('/bin/ubus', 'call', 'service', 'list').stdout)
        assert next(iter(service['esurfingdialer']['instances'].values()))['pid'] == pid
        assert starts() == ['start:alpha:A']
    finally:
        prepare.with_suffix('.fixture').rename(prepare)
    health_path = root / 'tmp/esurfingdialer/run/health.json'
    saved_health = health_path.read_bytes() if health_path.exists() else None
    try:
        health = dict(processId=pid, processAlive=True, authenticated=True, phase='online', lastUpdatedAt=int(time.time()))
        health_path.write_text(json.dumps(health))
        observed = rpc('get_status'); assert observed['health_fresh'] and observed['authenticated']
        health['lastUpdatedAt'] -= 21; health_path.write_text(json.dumps(health))
        observed = rpc('get_status'); assert not observed['health_fresh'] and not observed['authenticated']
        health.update(lastUpdatedAt=int(time.time()), processId=pid+1); health_path.write_text(json.dumps(health))
        assert not rpc('get_status')['health_fresh']
    finally:
        if saved_health is None: health_path.unlink(missing_ok=True)
        else: health_path.write_bytes(saved_health)
    rpc('configure', settings(beta, apply=False))
    time.sleep(.4)
    assert 'start:beta:B' not in starts() and rpc('get_status')['pending_apply']
    rpc('configure', settings(alpha, daily_restart_enabled=False, start_hour=1, end_hour=3, apply=False))
    rpc('switch_account', dict(id=beta))
    wait(lambda: 'start:beta:B' in starts())
    status = rpc('get_status')
    assert not status['daily_restart_enabled'] and status['start_hour'] == '1' and status['end_hour'] == '3'
    assert starts().index('stop:alpha') < starts().index('start:beta:B'), starts()
    rpc('delete_account', dict(id=beta), 'ACTIVE_ACCOUNT')
    rpc('save_account', dict(id=beta, label='备用账号', username='beta', password='synthetic-beta-updated'))
    time.sleep(.4)
    assert 'start:beta:C' not in starts() and rpc('get_status')['pending_apply']
    rpc('configure', settings(beta))
    wait(lambda: 'start:beta:C' in starts())
    rpc('action', dict(action='reconnect'))
    wait(lambda: starts().count('start:beta:C') == 2)
    rpc('delete_account', dict(id=alpha))
    assert not (accounts / alpha).exists()
    rpc('configure', settings(beta, daily_restart_enabled=False, start_hour=0, end_hour=24))
    status = rpc('get_status')
    assert not status['daily_restart_enabled'] and status['start_hour'] == '0' and status['end_hour'] == '24'
    rpc('action', dict(action='stop'))
    wait(lambda: starts().count('stop:beta') >= 3)
    assert not rpc('get_status')['enabled']
    assert not rpc('get_status')['pending_apply']
    assert 'OVERLAP' not in starts() and 'WRONG_PASSWORD' not in starts()
    assert 'synthetic-alpha' not in config.read_text() and beta_secret not in config.read_text()
    print(json.dumps(dict(rpc_checks=checks, no_secret_readback=True, account_switch_ordered=True,
                          active_password_update=True, reconnect=True, traversal_rejected=True,
                          window_and_switches=True, save_without_apply=True, apply_then_reconnect=True,
                          no_concurrent_accounts=True, fixture_only=True)))
finally:
    run('/etc/init.d/esurfingdialer', 'stop', ok=False)
    time.sleep(3)
    for path, data in saved.items():
        path.write_bytes(data)
    if accounts.exists():
        for path in accounts.iterdir():
            path.unlink()
    for process in reversed(processes):
        process.terminate()
        try:
            process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            process.kill(); process.wait()
    log.close()
