#ifndef NEXUS_GUIDE_PANEL_H
#define NEXUS_GUIDE_PANEL_H
#include "resident_downloads.h"

namespace nexus {
// Trusted adapter evidence, never derived from an RPC or a kernel version alone.
// Defaults deny the extension. No real console adapter supplies these flags yet.
struct GuideEvidence {
    bool exactBuildValidated, nativeSceneValidated, lifecycleValidated;
    bool conflictFree, nativeGuideVisible, localConsent;
    GuideEvidence():exactBuildValidated(false),nativeSceneValidated(false),
        lifecycleValidated(false),conflictFree(false),nativeGuideVisible(false),localConsent(false){}
    bool allowed() const {
        return exactBuildValidated && nativeSceneValidated && lifecycleValidated &&
            conflictFree && nativeGuideVisible && localConsent;
    }
};

struct GuideFrame {
    uint64_t revision;
    DownloadSnapshot downloads;
    GuideFrame():revision(0){}
};

// Host-testable presentation/mailbox contract. Caller serializes ALL methods
// with a platform-owned lock or event loop, never across backend I/O. No hooks,
// system UI calls, file or network access, dynamic allocation or remote input.
// A title transition, native Guide close, conflict or unload MUST call close().
class GuidePanel {
    bool open_, pending_;
    uint64_t revision_;
    GuideFrame frame_;
    DownloadRow requested_;
    DownloadAction action_;
    GuidePanel(const GuidePanel&);
    GuidePanel& operator=(const GuidePanel&);
    static bool validRow(const DownloadRow& row) {
        if(row.id[32]!=0 || row.title[96]!=0 || !row.title[0] ||
           row.state<Queued || row.state>Cancelling || row.progress>100 ||
           (row.state==Completed)!=(row.progress==100)) return false;
        for(unsigned int i=0;i<32;++i) {
            char c=row.id[i];
            if(!((c>='0'&&c<='9')||(c>='a'&&c<='f'))) return false;
        }
        for(unsigned int i=0;i<96&&row.title[i];++i) {
            unsigned char c=static_cast<unsigned char>(row.title[i]);
            if(c<32||c==127)return false;
        }
        return true;
    }
    bool nextRevision() {
        // Never reuse a revision, including across close/reopen.
        if(revision_==~static_cast<uint64_t>(0)){close();return false;}
        ++revision_;return true;
    }
    bool recheck(const GuideEvidence& evidence) {
        if(!open_||!evidence.allowed()){close();return false;}
        return true;
    }
public:
    GuidePanel():open_(false),pending_(false),revision_(0),action_(PauseDownload){
        std::memset(&requested_,0,sizeof(requested_));
    }
    void close() {
        open_=false;pending_=false;frame_=GuideFrame();
        std::memset(&requested_,0,sizeof(requested_));
    }
    bool begin(const GuideEvidence& evidence) {
        close();
        if(!evidence.allowed()||!nextRevision())return false;
        open_=true;frame_.revision=revision_;return true;
    }
    // Worker publishes a bounded value copy; never reference mutable queue rows.
    bool publishFrame(const GuideEvidence& evidence,const DownloadSnapshot& snapshot) {
        if(!recheck(evidence))return false;
        if(snapshot.count>DownloadSnapshot::Capacity){close();return false;}
        GuideFrame candidate;
        for(unsigned int i=0;i<snapshot.count;++i) {
            const DownloadRow& row=snapshot.rows[i];
            if(!validRow(row)){close();return false;}
            for(unsigned int j=0;j<i;++j)
                if(!std::memcmp(row.id,snapshot.rows[j].id,sizeof(row.id))){close();return false;}
            DownloadRow clean=row;
            const std::size_t len=std::strlen(clean.title);
            std::memset(clean.title+len,0,sizeof(clean.title)-len);
            if(!candidate.downloads.append(clean)){close();return false;}
        }
        if(!nextRevision())return false;
        candidate.revision=revision_;frame_=candidate;return true;
    }
    bool view(const GuideEvidence& evidence,GuideFrame& out) {
        out=GuideFrame();
        if(!recheck(evidence))return false;
        out=frame_;return true;
    }
    // Local UI callback only. A single pending action gives bounded backpressure.
    // The frame revision prevents a stale row index from targeting a new item.
    bool submit(const GuideEvidence& evidence,uint64_t revision,unsigned int row,DownloadAction action) {
        if(!recheck(evidence)||pending_||revision!=frame_.revision||
            row>=frame_.downloads.count||!actionAllowed(frame_.downloads.rows[row].state,action))
            return false;
        requested_=frame_.downloads.rows[row];action_=action;pending_=true;return true;
    }
    // Worker ONLY: verify evidence and current row state again before queuing.
    // Once accepted by the worker, an action is committed to queue processing;
    // closing the Guide cancels only UI requests not yet accepted by the worker.
    bool dispatch(const GuideEvidence& evidence,ResidentDownloads& queue) {
        if(!recheck(evidence)||!pending_)return false;
        pending_=false;
        const DownloadSnapshot current=queue.snapshot();
        for(unsigned int i=0;i<current.count;++i) {
            const DownloadRow& row=current.rows[i];
            if(!std::memcmp(row.id,requested_.id,sizeof(row.id))&&
                row.state==requested_.state&&actionAllowed(row.state,action_))
                return queue.post(row,action_);
        }
        return false;
    }
};
}
#endif
