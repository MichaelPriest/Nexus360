#ifndef NEXUS_DOWNLOAD_SNAPSHOT_H
#define NEXUS_DOWNLOAD_SNAPSHOT_H
#include <cstddef>
namespace nexus {
enum DownloadState { Queued, Transferring, Paused, Verifying, Completed, Failed, Cancelled };
enum DownloadAction { PauseDownload, ResumeDownload, CancelDownload };
struct DownloadRow {
    char id[33];
    char title[97];
    unsigned int progress;
    DownloadState state;
};
struct DownloadSnapshot {
    enum { Capacity = 8 };
    DownloadRow rows[Capacity];
    unsigned int count;
    DownloadSnapshot(): count(0) {}
    bool append(const DownloadRow& row) {
        if (count >= Capacity || row.progress > 100 || row.id[32] != 0 || row.title[96] != 0 || row.id[0] == 0) return false;
        if (row.state < Queued || row.state > Cancelled) return false;
        rows[count++] = row;
        return true;
    }
};
inline bool actionAllowed(DownloadState state, DownloadAction action) {
    switch(action) {
        case PauseDownload: return state == Queued || state == Transferring;
        case ResumeDownload: return state == Paused;
        case CancelDownload: return state == Queued || state == Transferring || state == Paused;
        default: return false;
    }
}
}
#endif
