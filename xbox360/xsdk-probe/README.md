# NexusProbe.xex (foreground diagnostic title)
Experimental XSDK cross-build. NOT NexusConnect.xex, NOT a resident plugin and NOT suitable for launch.ini.
Launch manually on a compatible modified Xbox 360 only after reviewing its build result. It obtains the local IPv4 address, binds UDP 47361, answers discovery with mode=native-probe/port=0/pairing=false, logs the outcome, and exits after about 60 seconds. No TLS, input injection, disk operations, system modification, or Xbox Live dependency. Logs are provided by XSDK itself; inspect the title's log. Hardware and Xenia compatibility are unverified until tested.
The separate Microsoft XDK resident build remains gated; XSDK title linkage is not claimed to produce a resident DLL.
XSDK from xenosworks, pinned revision 74dfcca8d21c5fe83b59079ef0e032e62994c1a2. Artifact includes XSDK license and its required third-party notices alongside the project MIT license.
