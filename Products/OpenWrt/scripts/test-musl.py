"""Run SDK-built existing tests in an isolated OpenWrt rootfs (synthetic data)."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
build = Path(sys.argv[2]).resolve()
assert (root / 'etc/openwrt_release').is_file()
target = root / 'tmp/esurfing-regression'
target.mkdir(parents=True, exist_ok=True)
names = ['native-regression', 'identity-regression', 'planner-regression',
         'cipher-regression', 'cipher-negative', 'native-cipher-regression',
         'sm4-native-regression', 'protocol-regression', 'portal-compatibility',
         'network-regression', 'http-regression', 'runtime-platform-regression',
         'state-durability-regression', 'log-regression', 'log-pipe-regression',
         'runtime-integration', 'native-runtime-fixture']
for name in names:
    shutil.copy2(build / name, target / name)
# The cipher regression embeds the SDK source path at compile time.
vectors = root / str(build / 'tests/reference-vectors.tsv').lstrip('/')
vectors.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(build / 'tests/reference-vectors.tsv', vectors)
rows = []
commands = [[f'/tmp/esurfing-regression/{name}'] for name in names[:-2]]
for mode in ['', '--paused', '--daily-restart', '--daily-restart-disabled', '--heartbeat-recovery']:
    command = ['/tmp/esurfing-regression/runtime-integration',
               '/tmp/esurfing-regression/native-runtime-fixture']
    if mode:
        command.append(mode)
    commands.append(command)
for command in commands:
    result = subprocess.run(['chroot', str(root), *command], env=dict(os.environ, OPENWRT_TEST_POSIX_TZ='1'), capture_output=True, text=True, timeout=75)
    row = dict(command=command, returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
    rows.append(row)
    print(json.dumps(row, ensure_ascii=False), flush=True)
    if result.returncode:
        raise SystemExit(result.returncode)
print(json.dumps(dict(passed=len(rows), fixture_only=True, real_authentication=False)))
