#ifndef NEXUS_NETWORK_OBSERVATION_H
#define NEXUS_NETWORK_OBSERVATION_H
#include <stdint.h>

/* Ordinals from pinned XSDK imports/imports.txt. Resolution only, never call
 * an export, retain its address, initialize XNet, or change title networking. */
static const uint32_t nexus_udp_exports[] = {
    0x001, /* WSAStartup */    0x002, /* WSACleanup */
    0x003, /* socket */        0x004, /* closesocket */
    0x006, /* ioctlsocket */   0x007, /* setsockopt */
    0x00B, /* bind */          0x014, /* recvfrom */
    0x018, /* sendto */        0x01B, /* WSAGetLastError */
    0x033, /* XNetStartup */   0x034  /* XNetCleanup */
};
#define NEXUS_UDP_EXPORT_COUNT (sizeof(nexus_udp_exports) / sizeof(nexus_udp_exports[0]))
struct nexus_network_sample { unsigned module_observed, exports_observed; };
typedef uintptr_t (*nexus_module_lookup)(void);
typedef int (*nexus_export_lookup)(uintptr_t, uint32_t);

static inline struct nexus_network_sample nexus_observe_network(
    nexus_module_lookup module_lookup, nexus_export_lookup export_lookup) {
    struct nexus_network_sample result = {0, 0};
    const uintptr_t module = module_lookup();
    if (!module) return result;
    result.module_observed = 1;
    for (unsigned i = 0; i < NEXUS_UDP_EXPORT_COUNT; ++i) {
        if (export_lookup(module, nexus_udp_exports[i])) ++result.exports_observed;
    }
    return result;
}
static inline const char *nexus_network_state(struct nexus_network_sample result) {
    if (!result.module_observed) return "module-unavailable";
    return result.exports_observed == NEXUS_UDP_EXPORT_COUNT ? "exports-observed" : "exports-incomplete";
}
#endif
