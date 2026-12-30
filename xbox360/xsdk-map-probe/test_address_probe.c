#include <assert.h>
#include "address_probe.h"
static unsigned calls, records, observed;
static int query(uint32_t addr) {
    assert(addr==NEXUS_MAP_BASE+calls*NEXUS_MAP_PAGE_BYTES);
    assert(calls<NEXUS_MAP_PAGES);
    return (++calls%3)==0 ? 7 : 0;
}
static void record(uint32_t addr,int mapped) {
    assert(addr==NEXUS_MAP_BASE+records*NEXUS_MAP_PAGE_BYTES);
    assert(mapped==0 || mapped==1);
    observed+=(unsigned)mapped;
    ++records;
}
int main(void) {
    const unsigned count=nexus_map_probe(query,record);
    assert(calls==32 && records==32 && count==10 && count==observed);
    return 0;
}
