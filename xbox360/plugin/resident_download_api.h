#ifndef NEXUS_RESIDENT_DOWNLOAD_API_H
#define NEXUS_RESIDENT_DOWNLOAD_API_H
#include "core.h"
#include "session.h"
#include "../../core/guide/resident_downloads.h"

namespace nexus {
// Typed bridge for a future native TLS transport. It never takes an arbitrary
// URI or path and never performs backend I/O. All calls are on the serialized
// worker owner; the transport must verify TLS separately and marshal requests.
// Not registered in the current diagnostic HTTP service.
inline Result readResidentDownloads(ResidentDownloads& queue, Sessions& sessions,
    bool verifiedTls, Seconds now, const char* token, unsigned int length, DownloadSnapshot& out) {
    out=DownloadSnapshot();
    if(!sessions.authorize(verifiedTls,now,token,length,ReadOnly)) return Unauthorized;
    out=queue.snapshot();
    return Ok;
}
inline Result requestResidentDownloadAction(ResidentDownloads& queue, Sessions& sessions,
    bool verifiedTls, Seconds now, const char* token, unsigned int length,
    const char (&id)[33], DownloadAction action) {
    if(!sessions.authorize(verifiedTls,now,token,length,ReadOnly|DownloadControl)) return Unauthorized;
    return queue.postById(id,action)?Ok:Invalid;
}
}
#endif
