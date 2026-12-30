/* First system-DLL cross-build candidate. Not yet approved for console loading. */
#include <xsdk/plugin.h>
#include "lifecycle.h"

static void emit(enum nexus_event event, unsigned index) {
    /* No user/title data; dedicated directory must already exist. */
    switch (event) {
    case NEXUS_BEGIN: xsdk_plugin_log("NexusConnect diagnostic BEGIN"); break;
    case NEXUS_HEARTBEAT: xsdk_plugin_log("NexusConnect heartbeat %u", index); break;
    case NEXUS_DELAY_FAILED: xsdk_plugin_log("NexusConnect delay failed after %u ticks", index); break;
    case NEXUS_END: xsdk_plugin_log("NexusConnect returning; %u ticks; unload NOT verified", index); break;
    }
}
static int delay(unsigned ms) {
    const int64_t relative = -(int64_t)ms * 10000;
    return KeDelayExecutionThread(KERNEL_MODE, 0, &relative) == 0;
}
void plugin_main(HANDLE module) {
    (void)module;
    /* The SDK's fixed image placement is only proposed for the 17559 layout.
       This runtime gate is NOT a substitute for pre-load address verification. */
    const XBOX_KRNL_VERSION *version = XboxKrnlVersion;
    if (!version || version->major != 2 || version->minor != 0 ||
        version->build != 17559 || version->qfe != 0) {
        DbgPrint("NexusConnect: unsupported kernel; returning\n");
        return;
    }
    xsdk_plugin_log_open("\\Device\\Harddisk0\\Partition1\\Nexus360-Test\\resident.log");
    (void)nexus_resident_trial(emit, delay);
    /* The patched SDK terminates only the worker, leaving module ownership to the loader. */
}
