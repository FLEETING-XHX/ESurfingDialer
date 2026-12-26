"""Root-only, synthetic-directory regression for prepare.c; no router paths."""
import os, pwd, subprocess, tempfile
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'package/esurfingdialer/files/prepare.c'
with tempfile.TemporaryDirectory(prefix='esurfing-prepare-test-') as temp:
 root=Path(temp);(root/'tmp').mkdir();(root/'etc').mkdir()
 exe=root/'prepare'
 subprocess.run(['cc','-Wall','-Wextra','-Werror',f'-DPREPARE_ROOT="{root}"','-DPREPARE_USER="nobody"',str(source),'-o',str(exe)],check=True)
 uid=pwd.getpwnam('nobody').pw_uid
 def run(ok=True):
  r=subprocess.run([str(exe)],capture_output=True)
  assert (r.returncode==0)==ok, r.stderr
 run()
 base=root/'tmp/esurfingdialer';state=root/'etc/esurfingdialer/state'
 assert base.stat().st_uid==0 and base.stat().st_mode&0o777==0o750
 assert (base/'run').stat().st_uid==uid
 original=state/'device-state.json';original.write_text('synthetic-identity')
 run();assert original.read_text()=='synthetic-identity' and original.stat().st_uid==uid
 protected=root/'protected';protected.mkdir();before=protected.stat()
 for name in ['logs','run']:
  leaf=base/name;leaf.rmdir();leaf.symlink_to(protected,target_is_directory=True)
  run(False);assert protected.stat().st_uid==before.st_uid and protected.stat().st_mode==before.st_mode
  leaf.unlink();run()
 (state/'bad').symlink_to(protected,target_is_directory=True);run(False);(state/'bad').unlink()
 os.link(original,state/'hardlink');run(False);(state/'hardlink').unlink();run()
 # Service UID cannot replace root-owned siblings or write the parent.
 pid=os.fork()
 if pid==0:
  os.setgid(pwd.getpwnam('nobody').pw_gid);os.setuid(uid)
  try: (base/'attack').mkdir()
  except PermissionError: os._exit(0)
  os._exit(1)
 assert os.waitpid(pid,0)[1]==0
 print('prepare: migration, symlink/hardlink rejection, parent ownership passed')
