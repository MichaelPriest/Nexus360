# Xbox Guide validation

Reference: https://github.com/xenosworks/xsdk/blob/main/docs/PARITY.md
XSDK documents Guide presentation and partial system UI detection for titles, not arbitrary resident Guide extensions. Evaluate xsdk_system_ui_open and XN_SYS_UI in a standalone probe before resident integration. XUIHelper (https://github.com/SGCSam/XUIHelper) is a candidate resource authoring tool, not proof of runtime injection compatibility.

Default: native Guide unchanged, remote controls available. Custom Guide entry disabled until verified. Never patch NAND or assume offsets across kernel versions. No network or disk operations on UI callbacks. Read immutable queue snapshots and dispatch commands asynchronously.

## Acceptance matrix
- Kernel 17559 RGH/JTAG: native Guide opens and closes repeatedly; original navigation intact.
- NXE, Aurora, FSD, Infinity360, Omni360: test independently, including title transitions.
- Active game: measure frame time, memory, transfer rate and controller responsiveness with Guide open/closed.
- Failure: disconnect network, remove destination storage, cancel transfer, unload plugin; native Guide remains usable.
- Unknown kernel or conflicting plugin: disable extension, retain remote API.
- Verify persistence after reboot and ensure no writes to system flash.

All cases pending hardware validation. Standalone title support does not establish resident plugin support.
