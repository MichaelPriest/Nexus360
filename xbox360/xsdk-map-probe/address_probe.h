#ifndef NEXUS_ADDRESS_PROBE_H
#define NEXUS_ADDRESS_PROBE_H
#include <stdint.h>
enum { NEXUS_MAP_PAGES=32, NEXUS_MAP_PAGE_BYTES=4096 };
#define NEXUS_MAP_BASE UINT32_C(0x91440000)
typedef int (*nexus_map_query)(uint32_t addr);
typedef void (*nexus_map_record)(uint32_t addr, int mapped);
static inline unsigned nexus_map_probe(nexus_map_query query, nexus_map_record record) {
    unsigned mapped=0;
    for (unsigned i=0; i<NEXUS_MAP_PAGES; ++i) {
        const uint32_t addr=NEXUS_MAP_BASE+i*NEXUS_MAP_PAGE_BYTES;
        const int result=query(addr)!=0;
        mapped+=(unsigned)result;
        record(addr,result);
    }
    return mapped;
}
#endif
