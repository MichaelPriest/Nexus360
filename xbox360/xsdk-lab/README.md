# NexusLab.xex — candidate only (not a resident plugin)

The second standalone laboratory title is an **unverified source candidate** for XSDK and mbedtls-xenon. It must not be installed in DashLaunch or used against a production console/network before cross-build and physical validation. Foreground lifetime at most five minutes plus bounded final request. No control, power commands, profile data, file list or storage modification apart from consuming its own bootstrap bundle and SDK logs.

### Build strategy
Wait for the NexusProbe XSDK build to complete and save the PowerPC toolchain cache. The XSDK Lab workflow is triggered by updating `xbox360/xsdk-lab/build-request.txt` (or manual dispatch when present on the default branch). It shares the pinned compiler cache, not Infinity360 code. No secret bundle is in the artifact. Verify XEX2 header, hash, source commit, SDK/TLS commits and notices. Cross-compilation does not certify hardware or Xenia.

### Laboratory provisioning (trusted PC)
With Python and OpenSSL installed, run from repository root:
```sh
python3 xbox360/xsdk-lab/provision.py nexus-lab-private
```
The new directory must not exist. It contains a one-day self-signed certificate, its private key and a 48-byte one-use bootstrap (32-byte random seed + 16-byte pairing code). The local terminal prints SHA-256 fingerprint and the one-time code. Never share the private key, seed, or code. Never commit the bundle. Transfer it directly to an isolated private USB folder beside the verified NexusLab.xex. The XEX consumes only its own bootstrap by rename/unlink before opening the network; if this fails, no service is started. The other two files remain private; remove the test folder after use. Generate a fresh bundle for **each** run. If setup fails, regenerate rather than reuse.

Start only on a trusted isolated LAN, not the Internet. The Android client discovers mode xsdk-lab and requires the exact PC-printed fingerprint before transmitting the code. The code expires after five minutes or one success. The service reports capabilities status/logout only, and deliberately rejects all control and file mutation. Fingerprint verification authenticates the server; the code/token authenticate the client. Measurements are provider-dependent, unknown values null. hardware_verified remains false until physical validation.

### Security constraints
Mbed TLS 3.6.7 port supports TLS 1.2; CSPRNG seeding uses platform entropy AND fresh PC secret seed. The XSDK port documents deterministic kernel entropy in Xenia; never use emulator-generated credentials, do not reuse a bundle and do not treat emulator runs as a cryptographic or hardware validation. Certificate/log key files are sensitive. No secret is printed by the title. No resident hooks or SDK bypass flags. Verify entropy integration, certificate loading, clock, status values and shutdown on the real hardware before further releases.

Opcional: [manifesto de inventário](../../docs/catalog.md) no diretório do laboratório, sem varredura nem alteração de arquivos. Adaptação ainda não testada em hardware.
