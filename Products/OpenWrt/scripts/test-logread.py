"""Real installed reader: UTF-8, bounds, symlinks/hardlinks and special files."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]).resolve()
assert root == Path('/opt/openwrt/rootfs')
entry = next(line for line in (root/'etc/passwd').read_text().splitlines() if line.startswith('esurfing:')).split(':')
uid, gid = int(entry[2]), int(entry[3])
app = root/'tmp/esurfingdialer'
app.mkdir(parents=True, exist_ok=True)
logs = app/'logs'
work = Path(tempfile.mkdtemp(prefix='logread-fixture-', dir=root/'tmp'))
saved = work/'saved'
if logs.exists():
    logs.rename(saved)
logs.mkdir()
os.chown(logs, uid, gid)
checks = 0
def read(*args):
    global checks
    result = subprocess.run(['chroot',str(root),'/usr/libexec/esurfing-logread',*args],capture_output=True,timeout=3,check=True)
    checks += 1
    return json.loads(result.stdout)
def write(name, data, owner=True):
    p = logs/name
    p.write_bytes(data)
    if owner: os.chown(p, uid, gid)
    return p
try:
    assert read()['text'] == ''
    oldest=write('dialer-2026-11-09.log','旧日志\n'.encode())
    newest=write('dialer-2026-11-10.log','中文 "引号" \\ 路径\n'.encode()+b'\x00\xff\xe4')
    data=read()
    assert data['file']=='dialer-2026-11-10.log' and '中文' in data['text'] and '\x00' in data['text'] and '\ufffd' in data['text']
    write('dialer-2026-11-11.log.1',b'rotated ignored')
    assert read()['file']=='dialer-2026-11-10.log'
    newest.write_bytes(('中文 line '+('x'*200)+'\n').encode()*1000)
    data=read()
    assert data['truncated'] and len(data['text'].encode()) <= 32768 and len(data['text'].splitlines()) <= 200
    assert '\ufffd' not in data['text']
    secret=work/'root-only'
    secret.write_text('PRIVATE_FIXTURE_MUST_NOT_BE_RETURNED')
    secret.chmod(0o600)
    newest.unlink();newest.symlink_to('/tmp/'+work.name+'/root-only')
    assert not read()['ok']
    newest.unlink();newest=write('dialer-2026-11-10.log',b'wrong owner',owner=False)
    assert not read()['ok']
    newest.unlink();newest=write('dialer-2026-11-10.log',b'hardlink denied')
    os.link(newest,work/'hardlink')
    assert not read()['ok']
    newest.unlink();os.mkfifo(newest)
    assert not read()['ok']
    newest.unlink();logs.rename(work/'pinned')
    logs.symlink_to('/tmp/'+work.name+'/pinned',target_is_directory=True)
    assert not read()['ok']
    logs.unlink();(work/'pinned').rename(logs)
    assert not read('/etc/shadow')['ok']
    print(json.dumps(dict(cases=checks,utf8_and_json=True,bounded_lines_and_bytes=True,
                          no_arbitrary_paths=True,symlinks_hardlinks_fifo_wrong_owner_rejected=True)))
finally:
    if logs.is_symlink(): logs.unlink()
    elif logs.exists(): shutil.rmtree(logs)
    if saved.exists(): saved.rename(logs)
    shutil.rmtree(work)
