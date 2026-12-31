#include <assert.h>
#include <string.h>
#include "title_observation.h"
#include "lifecycle.h"
#include "memory_observation.h"
static unsigned event_count, calls, fail_at;
static enum nexus_event events[32];
static unsigned indexes[32];
static void emit(enum nexus_event event, unsigned index) {
    assert(event_count < 32);
    events[event_count] = event;
    indexes[event_count++] = index;
}
static int delay(unsigned ms) {
    assert(ms == 5000);
    return ++calls != fail_at;
}
static void test_title_observation(void) {
    struct nexus_title_observer observer = {0};
    assert(nexus_observe_title(&observer, 0) == NEXUS_TITLE_UNAVAILABLE);
    assert(nexus_observe_title(&observer, 42) == NEXUS_TITLE_BASELINE);
    assert(nexus_observe_title(&observer, 42) == NEXUS_TITLE_SAME);
    assert(nexus_observe_title(&observer, 73) == NEXUS_TITLE_CHANGED);
    assert(nexus_observe_title(&observer, 0) == NEXUS_TITLE_UNAVAILABLE);
    assert(nexus_observe_title(&observer, 73) == NEXUS_TITLE_BASELINE);
    assert(nexus_observe_title(&observer, 42) == NEXUS_TITLE_CHANGED);
    assert(strcmp(nexus_title_sample_name(NEXUS_TITLE_CHANGED), "changed") == 0);
    assert(strcmp(nexus_title_sample_name(NEXUS_TITLE_BASELINE), "baseline") == 0);
    assert(strcmp(nexus_title_sample_name(NEXUS_TITLE_SAME), "same") == 0);
    assert(strcmp(nexus_title_sample_name(NEXUS_TITLE_UNAVAILABLE), "unavailable") == 0);
}
int main(void) {
    test_title_observation();
    assert(strcmp(nexus_memory_state(131072, 0, 0), "low") == 0);
    assert(strcmp(nexus_memory_state(131072, 2047, 1), "low") == 0);
    assert(strcmp(nexus_memory_state(131072, 2048, 1), "watch") == 0);
    assert(strcmp(nexus_memory_state(131072, 4095, 1), "watch") == 0);
    assert(strcmp(nexus_memory_state(131072, 4096, 1), "observed") == 0);
    assert(strcmp(nexus_memory_state(0, 0, 0), "unavailable") == 0);
    assert(strcmp(nexus_memory_state(131072, 131073, 1), "unavailable") == 0);
    assert(strcmp(nexus_memory_state(131072, 1, 131073), "unavailable") == 0);
    assert(strcmp(nexus_memory_state(1048577, 1, 1), "unavailable") == 0);
    assert(nexus_resident_trial(emit, delay));
    assert(event_count == NEXUS_HEARTBEATS + 2 && calls == NEXUS_HEARTBEATS);
    assert(events[0] == NEXUS_BEGIN);
    for (unsigned n = 1; n <= NEXUS_HEARTBEATS; ++n) {
        assert(events[n] == NEXUS_HEARTBEAT && indexes[n] == n);
    }
    assert(events[event_count - 1] == NEXUS_END);
    for (fail_at = 1; fail_at <= NEXUS_HEARTBEATS; ++fail_at) {
        event_count = calls = 0;
        assert(!nexus_resident_trial(emit, delay));
        assert(calls == fail_at);
        assert(event_count == fail_at + 2);
        assert(events[event_count - 2] == NEXUS_DELAY_FAILED);
        assert(events[event_count - 1] == NEXUS_END);
        assert(indexes[event_count - 1] == fail_at - 1);
    }
    return 0;
}
