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

## Additional UI references
- https://liveemulation.com/wiki.html — documents resident plugin and Guide/overlay depending on build. Study UI behavior only; no stealth dependencies.
- https://www.dekazeta.net/foro/files/file/909-xuiworkshop/ — TeamFSD describes XUI/XURv8 conversion for F3Plugin HUD and warns about limited HUD memory.
- https://github.com/SGCSam/XUIHelper — resource tooling candidate.
Use original lightweight scenes, bounded text-only queue snapshots, asynchronous commands, native back navigation and fail-closed compatibility detection. Review licenses before copying any source. Test coexistence with LiveEmulation separately; no claim of compatibility yet. Xenia is not sufficient for native Guide validation.
