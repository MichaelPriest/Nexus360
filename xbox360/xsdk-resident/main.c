/* First system-DLL cross-build candidate. Not yet approved for console loading. */
#include <xsdk/plugin.h>
#include "lifecycle.h"
#include "title_observation.h"
#include "memory_observation.h"
#include "network_observation.h"

static struct nexus_title_observer title_observer;

static void emit_memory(unsigned index) {
    MM_QUERY_STATISTICS_RESULT stats;
    volatile unsigned char *bytes = (volatile unsigned char *)&stats;
    for (unsigned i = 0; i < sizeof(stats); ++i) bytes[i] = 0;
    stats.size = sizeof(stats);
    if (MmQueryStatistics(&stats) != 0 || stats.size != sizeof(stats)) {
        xsdk_plugin_log("NexusConnect memory sample tick=%u state=unavailable", index);
        return;
    }
    const uint32_t total = stats.total_physical_pages;
    const uint32_t system = stats.system.available_pages;
    const uint32_t title = stats.title.available_pages;
    const char *state = nexus_memory_state(total, system, title);
    if (state[0] == 'u') {
        xsdk_plugin_log("NexusConnect memory sample tick=%u state=unavailable", index);
    } else {
        xsdk_plugin_log("NexusConnect memory sample tick=%u state=%s total=%u system=%u title=%u",
                        index, state, (unsigned)total, (unsigned)system, (unsigned)title);
    }
}

static uintptr_t lookup_xam(void) {
    HANDLE module = 0;
    return XexGetModuleHandle("xam.xex", &module) == 0 ? (uintptr_t)module : 0;
}
static int lookup_network_export(uintptr_t module, uint32_t ordinal) {
    void *address = 0;
    return XexGetProcedureAddress((HANDLE)module, ordinal, &address) == 0 && address != 0;
}
static void emit_network(unsigned index) {
    /* Loader lookups only: no socket calls, no address logging or retention. */
    const struct nexus_network_sample sample = nexus_observe_network(lookup_xam, lookup_network_export);
    xsdk_plugin_log("NexusConnect network sample tick=%u state=%s exports=%u",
                    index, nexus_network_state(sample), sample.exports_observed);
}

static void emit(enum nexus_event event, unsigned index) {
    /* No user/title data; dedicated directory must already exist. */
    switch (event) {
    case NEXUS_BEGIN:
        title_observer.previous = 0;
        xsdk_plugin_log("NexusConnect diagnostic BEGIN");
        xsdk_plugin_log("NexusConnect build " NEXUS_BUILD_COMMIT);
        xsdk_plugin_log("NexusConnect title observation v1");
        xsdk_plugin_log("NexusConnect memory observation v1");
        xsdk_plugin_log("NexusConnect network observation v1");
        break;
    case NEXUS_HEARTBEAT: {
        /* Read the SDK's imported volatile handle slot once; do not dereference
           the handle itself or collect addresses, IDs or title names. */
        uintptr_t current = XexExecutableModuleHandle ?
            (uintptr_t)*XexExecutableModuleHandle : 0;
        enum nexus_title_sample sample = nexus_observe_title(&title_observer, current);
        xsdk_plugin_log("NexusConnect heartbeat %u", index);
        xsdk_plugin_log("NexusConnect title sample tick=%u state=%s", index,
                        nexus_title_sample_name(sample));
        emit_memory(index);
        emit_network(index);
        break;
    }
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
