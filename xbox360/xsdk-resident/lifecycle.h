#ifndef NEXUS_RESIDENT_LIFECYCLE_H
#define NEXUS_RESIDENT_LIFECYCLE_H
/* Bounded diagnostic: no background callbacks, no network, no persistent settings. */
enum { NEXUS_HEARTBEATS = 24, NEXUS_INTERVAL_MS = 5000 };
enum nexus_event { NEXUS_BEGIN, NEXUS_HEARTBEAT, NEXUS_DELAY_FAILED, NEXUS_END };
typedef void (*nexus_event_fn)(enum nexus_event event, unsigned index);
typedef int (*nexus_delay_fn)(unsigned ms);
static inline int nexus_resident_trial(nexus_event_fn emit, nexus_delay_fn delay) {
    unsigned i;
    emit(NEXUS_BEGIN, 0);
    for (i = 0; i < NEXUS_HEARTBEATS; ++i) {
        if (!delay(NEXUS_INTERVAL_MS)) {
            emit(NEXUS_DELAY_FAILED, i);
            emit(NEXUS_END, i);
            return 0;
        }
        emit(NEXUS_HEARTBEAT, i + 1);
    }
    emit(NEXUS_END, i);
    return 1;
}
#endif
