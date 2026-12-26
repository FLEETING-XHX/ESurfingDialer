"""Isolated shell adapter checks; no router, credentials or network required."""
import os
from pathlib import Path
import subprocess
import tempfile

source = Path(__file__).resolve().parents[1] / 'package/esurfingdialer/files/esurfingdialer.init'
passed = 0

def check(enabled='1', user='fixture-user', password='fixture-password', begin='4', end='6', capture='0',
          prepare_ok=True, ubus_ok=True):
    global passed
    with tempfile.TemporaryDirectory(prefix='esurfing-init-') as directory:
        root = Path(directory)
        etc = root / 'etc/esurfingdialer'
        etc.mkdir(parents=True)
        secret = etc / 'password'
        secret.write_text(password)
        adapter = root / 'init'
        adapter.write_text(source.read_text().replace('/etc/esurfingdialer', str(etc))
                           .replace('/tmp/esurfingdialer', str(root / 'tmp/esurfingdialer'))
                           .replace('/usr/libexec/esurfing-credentials.sh',
                                    str(source.with_name('esurfing-credentials.sh')))
                           .replace('/usr/libexec/esurfing-prepare', 'prepare_fixture'))
        record = root / 'params'
        shell = r'''
config_load() { :; }
config_get_bool() {
    case "$3" in enabled) export "$1=$TEST_ENABLED";; capture_bootstrap) export "$1=$TEST_CAPTURE";; *) export "$1=1";; esac
}
config_get() {
    case "$3" in
        username) export "$1=$TEST_USER";;
        restart_start_hour) export "$1=$TEST_BEGIN";;
        restart_end_hour) export "$1=$TEST_END";;
        *) export "$1=";;
    esac
}
uci() { printf 'UTC\n'; }
logger() { :; }
chown() { :; }
prepare_fixture() {
 test "$TEST_PREPARE" = 1 || return 1
 mkdir -p "$(dirname "$ADAPTER")/etc/esurfingdialer/state" "$(dirname "$ADAPTER")/tmp/esurfingdialer/logs" "$(dirname "$ADAPTER")/tmp/esurfingdialer/run"
}
procd_open_service() { :; }
json_set_namespace() { :; }
json_dump() { printf '{}\n'; }
json_cleanup() { :; }
ubus() { printf 'SUBMIT\n' >> "$RECORD"; test "$TEST_UBUS" = 1; }
_procd_close_service() { _procd_ubus_call "$1"; }
procd_open_instance() { printf 'OPEN\n' >> "$RECORD"; }
procd_close_instance() { printf 'CLOSE\n' >> "$RECORD"; }
procd_set_param() { printf '%s\n' "$@" >> "$RECORD"; }
. "$ADAPTER"
reload_service
'''
        env = dict(os.environ, TEST_ENABLED=enabled, TEST_USER=user, TEST_BEGIN=begin,
                   TEST_END=end, TEST_CAPTURE=capture, TEST_PREPARE=str(int(prepare_ok)),
                   TEST_UBUS=str(int(ubus_ok)), RECORD=str(record), ADAPTER=str(adapter))
        result = subprocess.run(['sh', '-c', shell], env=env, capture_output=True, text=True)
        params = record.read_text() if record.exists() else ''
        first_line = password.split('\n', 1)[0].removesuffix('\r')
        expected = enabled == '1' and bool(user and first_line) and prepare_ok and begin.isdecimal() and end.isdecimal()
        expected = expected and 0 <= int(begin) < int(end) <= 24
        assert ('OPEN\n' in params) == expected, (begin, end, result, params)
        assert ('SUBMIT\n' in params) == (expected or enabled == '0')
        assert (result.returncode == 0) == ((expected or enabled == '0') and ubus_ok)
        if expected:
            assert f'DIALER_USER={user}\n' in params
            assert f'NATIVE_CAPTURE_BOOTSTRAP={capture}\n' in params
            assert 'DIALER_PASSWORD=' not in params
            assert password not in params + result.stdout + result.stderr
            assert 'respawn\n3600\n10\n5\n' in params
            assert 'HEALTH_WRITE_INTERVAL_SECONDS=5\n' in params
            assert f'HEALTH_DIR={root}/tmp/esurfingdialer/run\n' in params
            assert 'term_timeout\n30\n' in params
            assert 'user\nesurfing\n' in params
            runtime_secret = root / 'tmp/esurfingdialer/password'
            assert (runtime_secret.stat().st_mode & 0o777) == 0o640
            assert runtime_secret.read_bytes() == password.encode()
        if enabled == '0':
            assert not (etc / 'state').exists()
        passed += 1

check(enabled='0')
check(user='')
check(password='')
check(password='\n')
check(password='\r\n')
check(password='\nsecond-line')
check(password='fixture-password\r\n')
check(prepare_ok=False)
check(ubus_ok=False)
check()
check(capture='1')
check(user="user with spaces;$(touch /tmp/ESURFING_TEST_MUST_NOT_EXIST)'\"", password="private-fixture-!$'\\")
check(begin='0', end='24')
for begin, end in [('24', '24'), ('6', '4'), ('4', '25'), ('-1', '6'), ('x', '6'), ('', '6')]:
    check(begin=begin, end=end)
print(f'{passed} service adapter cases passed')
