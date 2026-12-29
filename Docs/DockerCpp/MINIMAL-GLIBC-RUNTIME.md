# Docker C++ 运行时裁剪与验证

> 历史开发记录：本文保留当时的实现和验证快照；当前功能、配置及交付状态见[文档入口](../README.md#dockercpp)。

## 精简运行时（2026-11-06）

The runtime-slim target now builds libxml2 without ICU and builds libcurl with
HTTP/HTTPS only. It uses the exact Debian source versions of the development
packages installed by the build, including Debian patches. Source archive hashes,
versions, CMake configuration and copyright notices are kept in the runtime's
/app/licenses/native-deps directory. Update/rebuild this candidate with the
distribution's security updates; custom builds do not update themselves.

The runtime-full target and default target retain the established distribution
libraries. runtime-slim-control preserves the previous complete minimal root.
This change does not replace any deployed image, identity, configuration or ZIP.

### Retained compatibility

- glibc, OpenSSL verification and trust anchors, complete timezone data, NSS/DNS,
  threaded resolver, HTTP/HTTPS, gzip support, request limits and timeouts.
- The C++ authentication/cipher implementations and loader data are unchanged.
- UTF-8/ASCII conversion in libc; selected iconv modules for GB18030, GBK/CP936,
  GB2312, Big5, Big5-HKSCS, UTF-16/32, ISO-8859-1/15 and Windows-1252.
- Chinese log text is UTF-8. Trimming iconv modules does not remove Chinese fonts:
  fonts are supplied by the terminal/client, not this container.
- Shell, jq and utilities used by health checks, watchdog guards, log-directory
  permissions, source validation and bounded diagnosis.

### Intentional exclusions

- ICU, LDAP, SSH, RTMP and their unused dependency chains.
- Non-HTTP protocols, HTTP/2, IDN translation, Brotli and Zstd. The application
  does not request compressed HTTP bodies; gzip library support remains.
- Other iconv encoding families. Unsupported conversions fail rather than silently
  transliterating. This is a defined compatibility boundary, not universal charset
  support; newly observed server encodings need explicit tests and module additions.
- Bash, ldd, getent and sleep from the lean runtime. Inspect the trusted native
  executable's resolved dependencies with:

```sh
docker exec CONTAINER sh -c 'LD_TRACE_LOADED_OBJECTS=1 /app/esurfing-native'
```

Build tools, source archives, development headers and CMake package files stay in
build stages. Only required custom shared libraries and their dependencies are
copied into the runtime. LD_LIBRARY_PATH=/opt/native-deps/lib selects those builds.

### Build and validation

```sh
docker build --target runtime-slim -t esurfing-dialer-native:v3.0.0-lean-candidate-amd64 Products/DockerCpp
docker build --target builder-lean -t esurfing-build:lean-verification Products/DockerCpp
```

runtime-platform-regression now checks twelve encoding conversions, GB18030 XML,
DNS, three timezones, CA trust, trusted synthetic HTTPS and rejection of an
untrusted certificate/hostname mismatch. SLIM_TEST_LEAN_PROFILE additionally
requires iconv without ICU and only HTTP/HTTPS protocols with SSL and async DNS.
Test-MinimalRuntime.ps1 sets this for the lean image using its profile label.
Actual runtime checks, private module vectors, lifecycle and measured sizes are
recorded under artifacts/build/runtime-lean-20261106. Measurements and remaining
field/architecture limitations are reported after the candidate checks complete.

### Measured amd64 results

| Metric | Previous deployed-test image | Lean candidate |
| --- | ---: | ---: |
| Expanded root filesystem | 75.41 MiB | 24.73 MiB |
| Compressed Docker image export (gzip level 6) | 28.50 MiB | 8.14 MiB |
| Character conversion modules/configuration | 7.71 MiB | 0.82 MiB |

Expanded size decreased by 67.2%; compressed image export decreased by 71.5%.
The export was compressed to a counting sink; no deployment ZIP/archive was
generated. ZIP overhead and host Docker engine, caches, old images, volumes and
logs are not included. These disk figures are not RAM measurements. The baseline
is the previously delivered test image; the candidate also includes intervening
review fixes, so this is an end-user image comparison, not identical binaries.

Validated candidate: esurfing-dialer-native:v3.0.0-lean-candidate-amd64.

- Linux builder: 29 passed, 2 optional private-corpus tests skipped by default.
  Strict lean-feature assertions were enabled in this final build.
- Both actual runtime images: twelve charset cases, GB18030 XML, internal DNS,
  three timezones, CA trust, trusted/untrusted/mismatched-host HTTPS, HTTP
  regression, SM4, and nine private module/vector corpora passed. Each private
  corpus passed 331 checks with 21 requests and 21 independent native responses.
- Nonroot PID1, read-only root, dropped capabilities, real health checks, watchdog
  identity rejection, same-user TERM and clean stopped health passed on candidate.
- Candidate source-input/executable manifest and all runtime file hashes verified.
- The comparison uses a separately built test program for each XML ABI: the
  upstream CMake XML build's SONAME differs from Debian's library naming. Both
  compile the same platform test source; this avoids accidentally loading a test
  program against the wrong library.

The verification runner reused the cached Debian builder and current build/collect
scripts. A fresh networked build of every default Dockerfile stage was not repeated.
No ARM build, router authentication, power-cut test or long-run acceptance was
performed for this new filesystem. Existing deployment packages remain intact.

## 最小 glibc 基线（2026-11-02）

### Measured sizes

The two controls use the same compiled program and runtime library source stage.
Docker container inspect --size reports their root filesystems as:

| Metric | Full control | Minimal candidate |
| --- | ---: | ---: |
| Root filesystem bytes | 146198528 | 79036416 |
| Root filesystem MiB | 139.43 | 75.38 |
| Docker image inspect Size bytes | 50987832 | 30099365 |

Root filesystem size decreased by about 45.9%. Image inspect Size is a different
Docker storage metric, not a measured ZIP size. These numbers are for matched
local images, not a claim that every Docker UI reports the same size. Shared
layers, build cache, test images and volumes affect total host disk consumption;
this work does not claim to have reclaimed that amount on the development host.
The earlier 67.18 MiB trial omitted dynamic character conversion modules and is
superseded by the final 75.38 MiB candidate. Disk reduction does not establish a
matching RAM reduction; the same application/libraries are still loaded.

### Construction and retained behavior

`docker/collect-runtime.sh` assembles a fresh root from the full runtime. It
copies the unchanged application and loader data, the dynamic library dependency
closure of the application and selected tools, NSS modules, glibc character conversion modules/tables and OpenSSL providers,
CA trust anchors, OpenSSL configuration, all timezone data, identity/NSS settings,
and copyright notices. It retains shell/jq and the utilities required by health
checks, the watchdog guard and log permission setup, plus bounded diagnostics.
The final runtime-slim stage starts from scratch; it does not include apt/dpkg,
the rest of the distribution, build tools, development files, or general manuals.

glibc, libcurl, libxml2, OpenSSL, LZMA, C++ support and their required ICU/other
dependencies remain unchanged. No TLS verification was disabled. CA trust is
server identity verification, unrelated to ownership of this project; the main
CA bundle is 222073 bytes (about 217 KiB). Test certificates are synthetic and
are generated/removed by the test process, not installed in the runtime image.

The runtime contains a source-distribution package inventory with an explicit
note that it is not an installed-package database, copyright files and a SHA-256
file manifest. It has no package manager: security updates require rebuilding
from updated source stages, not installing packages in a running container.
Future runtime tools or libraries need explicit additions to the collection and
tests; do not assume a full general-purpose Linux environment remains present.

### Validation

- Builder CTest: 22 passed, 2 private-input groups explicitly skipped by default.
- The new runtime-platform-regression verifies localhost resolution, three time
  zones, GB18030-to-UTF8 conversion, loading the system CA bundle, trusted synthetic HTTPS, rejection of an
  untrusted certificate and rejection of a hostname mismatch.
- Test-MinimalRuntime.ps1 runs the compiled checks inside both actual runtime
  images. Docker DNS resolution is checked on a dedicated internal-only network.
  Both pass platform checks, seven loopback HTTP scenarios, 61 SM4 checks and
  seven private session corpora, each with 331 checks. Corpora cover SM4 responses
  with/without terminal NUL, ID/parameter rotations and the legacy TEA profile.
  This is synthetic/offline protocol evidence, not server authentication.
- The minimal image passes Test-NativeImage.ps1: real nonroot PID1, read-only
  root, dropped capabilities, health checks, stale watchdog identity rejection,
  same-user TERM and clean stopped health. Only test-owned containers, volumes
  and the internal network are removed.
- The root file manifest verifies completely. Full and minimal executable SHA:
  `c4c95fbc8d165e43a72e06644afbfba8c569f7b3a3bf23cf6e46b8862dd552b4`.
  Loader SHA remains
  `69948f5005c308166f7de48a0520edde792ad786ed3bf52d6d0d674d6b055a3c`.

Local evidence: artifacts/build/runtime-slim-20261102. Raw private inputs remain
outside source and deployment outputs. Router authentication/recovery needs a
future candidate field test; only amd64 is validated here. Prior full-runtime
field acceptance does not automatically transfer to a new runtime filesystem.

### Developer build targets

```sh
docker build --target runtime-slim -t esurfing-dialer-native:v3.0.0-minimal-glibc-candidate-amd64 Products/DockerCpp
docker build --target runtime-full -t esurfing-dialer-native:v3.0.0-full-control-amd64 Products/DockerCpp
docker build --target builder -t esurfing-build:runtime-slim-builder Products/DockerCpp
```

The internal verification runner is scripts/Test-MinimalRuntime.ps1. It requires
the three image tags, a new output directory and optional private corpus paths.
No deployed tag is overwritten by these candidate commands. Keep the known
working full image and device state for rollback. The richer failure-diagnostic
requirements remain a separate formal-release prerequisite.
