"""Check version-isolated export without building or touching real artifacts."""
import os, subprocess, tempfile
from pathlib import Path
script=Path(__file__).with_name('export-ipks.sh').resolve()
with tempfile.TemporaryDirectory(prefix='esurfing-export-') as temp:
 root=Path(temp);base=root/'sdk/bin/packages/x86_64/base';base.mkdir(parents=True)
 for name,release in [('esurfingdialer',9),('luci-app-esurfingdialer',8)]:
  p=root/'Products/OpenWrt/package'/name;p.mkdir(parents=True)
  (p/'Makefile').write_text(f'PKG_VERSION:=3.0.0\nPKG_RELEASE:={release}\n')
 names=['esurfingdialer_3.0.0-r9_x86_64.ipk','luci-app-esurfingdialer_3.0.0-r8_all.ipk']
 for name in names+['esurfingdialer_3.0.0-r3_x86_64.ipk','luci-app-esurfingdialer_3.0.0-r6_all.ipk']:(base/name).write_bytes(b'synthetic fixture')
 old=root/'artifacts/packages/OpenWrt/24.10.8-x86_64/compat-r3';old.mkdir(parents=True);(old/'old.ipk').write_bytes(b'preserved')
 env=dict(os.environ,REPO_DIR=str(root),SDK_DIR=str(root/'sdk'));env.pop('OUT',None)
 for _ in range(2):subprocess.run(['sh',str(script)],env=env,check=True,capture_output=True)
 out=old.parent/'core-3.0.0-r9-luci-3.0.0-r8';assert sorted(p.name for p in out.glob('*.ipk'))==sorted(names)
 assert (old/'old.ipk').read_bytes()==b'preserved'
 (out/'stale.ipk').write_bytes(b'preserve too');r=subprocess.run(['sh',str(script)],env=env,capture_output=True);assert r.returncode!=0 and (out/'stale.ipk').exists()
 (out/'stale.ipk').unlink();(base/names[0]).unlink();assert subprocess.run(['sh',str(script)],env=env,capture_output=True).returncode!=0
 print('export: exact versions, repeatability, old output preservation, mixed/missing package rejection passed')
