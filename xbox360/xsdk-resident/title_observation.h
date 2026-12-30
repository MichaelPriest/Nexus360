#ifndef NEXUS_TITLE_OBSERVATION_H
#define NEXUS_TITLE_OBSERVATION_H
#include <stdint.h>

/* Compare opaque handle values only. Never inspect the referenced module.
   A missing handle breaks continuity; it is not a change observation. */
enum nexus_title_sample { NEXUS_TITLE_BASELINE, NEXUS_TITLE_SAME,
                          NEXUS_TITLE_CHANGED, NEXUS_TITLE_UNAVAILABLE };
struct nexus_title_observer { uintptr_t previous; };
static inline enum nexus_title_sample nexus_observe_title(
    struct nexus_title_observer *observer, uintptr_t current) {
    uintptr_t previous = observer->previous;
    observer->previous = current;
    if (!current) return NEXUS_TITLE_UNAVAILABLE;
    if (!previous) return NEXUS_TITLE_BASELINE;
    return previous == current ? NEXUS_TITLE_SAME : NEXUS_TITLE_CHANGED;
}
static inline const char *nexus_title_sample_name(enum nexus_title_sample sample) {
    switch (sample) {
    case NEXUS_TITLE_BASELINE: return "baseline";
    case NEXUS_TITLE_SAME: return "same";
    case NEXUS_TITLE_CHANGED: return "changed";
    case NEXUS_TITLE_UNAVAILABLE: return "unavailable";
    }
    return "unavailable";
}
#endif
