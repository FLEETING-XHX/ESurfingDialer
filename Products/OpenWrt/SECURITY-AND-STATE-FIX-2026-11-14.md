# Core r6 / LuCI r7: review fixes

- P1: esurfing-prepare pins directories with openat/O_NOFOLLOW and applies ownership and modes through descriptors. The temporary base is root-owned 0750; only run/logs are service-owned. Persistent state migration rejects symlinks, hardlinks and special files. The service cannot replace the leaf directory entries. Credentials remain root-owned.
- P2: HEALTH_DIR separates health.json from STATE_DIR. OpenWrt uses /tmp/esurfingdialer/run, reporting every 5 seconds. Identity, process ownership lock and daily restart plan stay in /etc/esurfingdialer/state. Docker defaults remain unchanged. LuCI r7 reads the new path and treats reports older than 20 seconds as stale.
- P2: export-ipks.sh derives exact versions from package Makefiles, exports to a version-specific directory, rejects mixed outputs, and leaves older output directories intact. build-ipk.sh delegates export to it.

Install esurfingdialer 3.0.0-r6 first, then luci-app-esurfingdialer 3.0.0-r7. LuCI r7 requires core >= r6 because the health path changed. Restart the authentication service after upgrading. No XML-library or character-conversion trimming is included.

Validation: 33 CTest cases, zero failures (two default private-corpus placeholders skipped); separate directory migration/symlink/hardlink/parent-permission tests; health-path/identity/lock compatibility test; isolated OpenWrt opkg upgrades and real procd account switching; rpcd ACL tests; bounded log reading; repeated/stale/missing package export tests. These are isolated checks, not a new router field test.
