#include "../core/guide/download_snapshot.h"
#include <cassert>
int main() {
    nexus::DownloadSnapshot snapshot;
    nexus::DownloadRow row = {};
    row.id[0] = 'a';
    row.state = nexus::Queued;
    row.progress = 101;
    assert(!snapshot.append(row));
    row.progress = 0;
    for (unsigned int i=0; i<nexus::DownloadSnapshot::Capacity; ++i) assert(snapshot.append(row));
    assert(!snapshot.append(row));
    assert(nexus::actionAllowed(nexus::Paused,nexus::ResumeDownload));
    assert(!nexus::actionAllowed(nexus::Completed,nexus::CancelDownload));
    assert(!nexus::actionAllowed(nexus::Verifying,nexus::PauseDownload));
    return 0;
}
