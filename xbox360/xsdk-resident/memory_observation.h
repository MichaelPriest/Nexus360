#ifndef NEXUS_MEMORY_OBSERVATION_H
#define NEXUS_MEMORY_OBSERVATION_H
#include <stdint.h>

/* Diagnostic thresholds only, not permission to allocate or transfer. */
static inline const char *nexus_memory_state(uint32_t total, uint32_t system, uint32_t title) {
    if (!total || total > 1048576u || system > total || title > total)
        return "unavailable";
    if (system < 2048u) return "low";
    if (system < 4096u) return "watch";
    return "observed";
}
#endif
