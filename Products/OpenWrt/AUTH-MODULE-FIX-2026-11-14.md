# OpenWrt core r5: captured module compatibility

The failing 21,278-byte bootstrap has SHA256 `68ab9b38d6083fdb20575480c3802d8211c5f73f2a92ca2406a0aafb5f7c2705`.
Its decoded ELF is 43,276 bytes, SHA256 `1c3b23e957abbeda695708e1cb31a193757cac7f5c9cef3def5d0e411b3f18a8`.
The old loader rejected the new implementation with MODULE_CODE_PROFILE_UNKNOWN.

## Offline static findings

Local Capstone analysis, without ARM execution:
- Wrapper 0x3b9c obtains a 32-byte key pool and 16-byte IV through PC-relative references 0x3bbc/0x3bde; decryption references 0x3ccc/0x3cfc agree.
- Wrapper 0x32fc calls encryption 0x2714 twice, with the first and second 16-byte halves of the key. Each call prefixes the IV, uses CBC, and zero-pads to a block boundary.
- Key expansion 0x206c reads 16 key bytes and emits 11 round keys (0x2182), so this is two AES-128 operations, not AES-256. Standard AES S-box/inverse tables occur at file offsets 41220/41476.
- Request input includes a NUL; output is uppercase hexadecimal. Decryption reverses the layers and consumes each layer's IV prefix.

The loader checks exact text/rodata/PLT hashes and a whole-image fingerprint with only the 48 selected key/IV bytes masked. Unknown code remains rejected. Samples and extracted parameters remain private under untracked Log/ and are not bundled in the IPK.

## Validation

- Existing CTest run: 31 tests, zero failures; two private-corpus placeholders skipped by default.
- Actual captured sample plus UUID rotation, parameter rotation and code tampering: 14 checks passed separately.
- AES/OpenSSL known vector, length boundaries, Unicode and rejection cases: 30 checks passed.
- 42 independent Node/OpenSSL vectors, used by the production module-session fixture: 331 checks passed; mock transport only, no campus login.
- OpenWrt 24.10.8 x86_64 musl SDK core r5 compiled; package verified against 102 source input hashes.
- Disposable OpenWrt rootfs opkg upgrade r3 to r5 retained the configuration hash; native --version ran. The chroot has no active ubus, so this does not establish procd or router authentication success.

REA-MCP was explicitly authorized, but its Ghidra provider was unavailable (not configured and Windows ARM ELF unsupported). No REA decompilation evidence is claimed. Final algorithm findings above come from local static analysis and independent crypto comparisons, not module execution.

Install core r5 over the existing core. LuCI r6 remains compatible. Actual router/campus authentication is pending user validation.
