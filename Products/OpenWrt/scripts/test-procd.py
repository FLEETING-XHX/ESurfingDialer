"""Exercise real procd in the disposable rootfs with a non-network fixture."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

root = Path(sys.argv[1]).resolve()
assert root == Path('/opt/openwrt/rootfs')
binary = root / 'usr/sbin/esurfing-native'
config = root / 'etc/config/esurfingdialer'
password = root / 'etc/esurfingdialer/password'
saved = {p: p.read_bytes() for p in (binary, config, password)}
log = open('/opt/openwrt/procd-fixture.log', 'w')
processes = []
for name, minor in [('null', 3), ('random', 8), ('urandom', 9)]:
    device = root / 'dev' / name
    if device.exists() and not stat.S_ISCHR(device.stat().st_mode):
        device.unlink()
    if not device.exists():
        os.mknod(device, stat.S_IFCHR | 0o666, os.makedev(1, minor))
count = root / 'tmp/esurfingdialer/start-count'
count.unlink(missing_ok=True)

def run(*args, ok=True):
    result = subprocess.run(['chroot', str(root), *args], capture_output=True, text=True, timeout=12)
    if ok and result.returncode:
        raise RuntimeError((args, result.returncode, result.stdout, result.stderr))
    return result

def wait(predicate, seconds=15):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.2)
    raise RuntimeError('PROCD_FIXTURE_TIMEOUT')

def running():
    result = run('/bin/ubus', 'call', 'service', 'list', '{"name":"esurfingdialer"}', ok=False)
    if result.returncode:
        return False
    service = json.loads(result.stdout).get('esurfingdialer', {})
    return any(instance.get('running') for instance in service.get('instances', {}).values())

try:
    (root / 'tmp/run/ubus').mkdir(parents=True, exist_ok=True)
    for command in ('/sbin/ubusd', '/sbin/procd'):
        args = ['chroot', str(root), command]
        if command.endswith('procd'):
            args += ['-S']
        processes.append(subprocess.Popen(args, stdout=log, stderr=log))
        time.sleep(.5)
    wait(lambda: run('/bin/ubus', 'call', 'service', 'list', ok=False).returncode == 0)
    # Installed configuration must not launch even a real production executable.
    run('/etc/init.d/esurfingdialer', 'start')
    assert not running()
    # Substitute only inside the disposable root; never authenticate.
    binary.write_text('''#!/bin/sh
set -eu
test "$(id -u)" != 0
count=/tmp/esurfingdialer/start-count
n=0; test ! -f "$count" || n=$(cat "$count")
n=$((n+1)); echo "$n" > "$count"
if test "$n" = 1; then sleep 1; exit 0; fi
trap 'exit 0' TERM INT
while :; do sleep 1; done
''')
    binary.chmod(0o755)
    password.write_text('synthetic-fixture-password\n')
    run('/sbin/uci', 'set', 'esurfingdialer.main.username=synthetic-fixture')
    run('/sbin/uci', 'set', 'esurfingdialer.main.enabled=1')
    run('/sbin/uci', 'commit', 'esurfingdialer')
    run('/etc/init.d/esurfingdialer', 'start')
    wait(lambda: count.exists() and int(count.read_text()) >= 2, seconds=20)
    wait(running)
    run('/etc/init.d/esurfingdialer', 'stop')
    wait(lambda: not running())
    previous = count.read_text()
    time.sleep(11)
    assert count.read_text() == previous and not running()
    print(json.dumps(dict(default_disabled=True, nonroot_fixture=True,
                          clean_exit_respawn=True, manual_stop_stays_stopped=True,
                          actual_procd=True, real_authentication=False)))
finally:
    run('/etc/init.d/esurfingdialer', 'stop', ok=False)
    for path, data in saved.items():
        path.write_bytes(data)
    for process in reversed(processes):
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    log.close()
