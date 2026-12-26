"""Check installed rpcd method registration and anonymous/read-only isolation."""
import json
from pathlib import Path
import subprocess
import sys
import time

root = Path(sys.argv[1]).resolve()
assert root == Path('/opt/openwrt/rootfs')
log = open('/opt/openwrt/rpc-acl-fixture.log', 'w')
processes = []
def call(obj, method, params):
    result = subprocess.run(['chroot', str(root), '/bin/ubus', 'call', obj, method, json.dumps(params)], capture_output=True, text=True, timeout=8)
    if result.returncode:
        raise RuntimeError((obj, method, result.stdout, result.stderr))
    return json.loads(result.stdout or '{}')
try:
    for command in ['/sbin/ubusd', '/sbin/rpcd']:
        processes.append(subprocess.Popen(['chroot', str(root), command], stdout=log, stderr=log))
        time.sleep(.7)
    status = call('esurfingdialer', 'get_status', {})
    assert status['ok'] and 'password' not in status
    methods = ['get_status', 'get_logs', 'save_account', 'configure', 'delete_account', 'action']
    for method in methods:
        assert not call('session', 'access', dict(ubus_rpc_session='0'*32, scope='ubus', object='esurfingdialer', function=method))['access']
    session = call('session', 'create', dict(timeout=60))['ubus_rpc_session']
    call('session', 'grant', dict(ubus_rpc_session=session, scope='ubus', objects=[['esurfingdialer', 'get_status'], ['esurfingdialer', 'get_logs']]))
    for method in methods:
        allowed = call('session', 'access', dict(ubus_rpc_session=session, scope='ubus', object='esurfingdialer', function=method))['access']
        assert allowed == (method in ('get_status', 'get_logs'))
    call('session', 'destroy', dict(ubus_rpc_session=session))
    acl = json.loads((root / 'usr/share/rpcd/acl.d/luci-app-esurfingdialer.json').read_text())['luci-app-esurfingdialer']
    assert acl['read']['ubus']['esurfingdialer'] == ['get_status', 'get_logs']
    assert set(acl['write']['ubus']['esurfingdialer']) == set(methods[2:])
    assert 'file' not in acl.get('write', {})
    print(json.dumps(dict(actual_rpcd=True, methods_registered=True, anonymous_denied=6,
                          read_only_cannot_mutate=True, no_generic_file_or_exec_permission=True)))
finally:
    for process in reversed(processes):
        process.terminate()
        try: process.wait(timeout=3)
        except subprocess.TimeoutExpired: process.kill(); process.wait()
    log.close()
