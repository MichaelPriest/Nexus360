#ifndef NEXUS_RESIDENT_DOWNLOADS_H
#define NEXUS_RESIDENT_DOWNLOADS_H
#include "command_queue.h"
#include <stdint.h>
#include <cstring>

namespace nexus {
// Portable scheduling contract: single worker owner, never a UI thread.
// The platform adapter resolves IDs against a locally authorized immutable
// manifest; no URL, destination path, executable or credential enters it.
struct AuthorizedDownload {
    char id[33];
    char title[97];
    char sha256[65];
    uint64_t size;
};

enum ForegroundActivity { ActivityUnknown, ActivityDashboard, ActivityGame };
enum TransferOutcome { TransferProgress, TransferRetry, TransferFailure };
struct TransferStep {
    TransferOutcome outcome;
    unsigned int written;
    TransferStep(TransferOutcome value, unsigned int n=0): outcome(value), written(n) {}
};
enum VerificationOutcome { VerificationMore, VerificationPassed, VerificationFailed };
class DownloadBackend {
public:
    virtual ~DownloadBackend() {}
    // Verify the complete immutable identity against the local approved manifest.
    // IDs identify a single job and must never be reused, even after forget().
    virtual bool authorized(const AuthorizedDownload& item) = 0;
    // Optional host/platform recovery: prove a staged offset belongs to this
    // immutable identity. A recovered partial waits for explicit resume.
    virtual bool recoverOffset(const AuthorizedDownload&, uint64_t& offset) {
        offset=0;
        return true;
    }
    // One bounded step at an exact offset into private staging. Retry/failure
    // MUST report zero committed bytes. Never touch the final destination.
    virtual TransferStep transfer(const AuthorizedDownload& item, uint64_t offset, unsigned int budget) = 0;
    // Incrementally hash private staging; Passed means exact size and SHA-256,
    // never simply a network success. Owner must keep staging immutable after.
    virtual VerificationOutcome verify(const AuthorizedDownload& item, unsigned int budget) = 0;
    // Publish the verified data without overwrite; never execute it.
    virtual bool publish(const AuthorizedDownload& item) = 0;
    // Remove private partial data only. Never remove published content.
    virtual bool discard(const AuthorizedDownload& item) = 0;
};

class ResidentDownloads {
    struct Entry {
        AuthorizedDownload item;
        DownloadState state;
        uint64_t received;
        bool verified;
    };
    enum { Capacity = DownloadSnapshot::Capacity };
    Entry jobs_[Capacity];
    unsigned int count_;
    GuideCommandQueue commands_;
    DownloadBackend& backend_;
    // All methods MUST be serialized by the caller. The UI gets value copies
    // and posts commands via a platform mailbox; it never calls tick().
    ResidentDownloads(const ResidentDownloads&);
    ResidentDownloads& operator=(const ResidentDownloads&);

    static bool hex(const char* value, unsigned int length) {
        if (value[length] != 0) return false;
        for (unsigned int i=0; i<length; ++i) {
            char c=value[i];
            if (!((c>='0'&&c<='9')||(c>='a'&&c<='f'))) return false;
        }
        return true;
    }
    static bool valid(const AuthorizedDownload& item) {
        if (!hex(item.id,32) || !hex(item.sha256,64) || !item.title[0] ||
            item.title[96]!=0 || item.size==0 || item.size>(static_cast<uint64_t>(1)<<40)) return false;
        for (unsigned int i=0; i<96 && item.title[i]; ++i) {
            unsigned char c=static_cast<unsigned char>(item.title[i]);
            if(c<32 || c==127) return false;
        }
        return true;
    }
    int find(const char* id) const {
        for (unsigned int i=0; i<count_; ++i)
            if (!std::memcmp(jobs_[i].item.id,id,33)) return static_cast<int>(i);
        return -1;
    }
    static bool terminal(DownloadState state) {
        return state==Completed || state==Failed || state==Cancelled;
    }
    // Revalidate when consuming; a stale Guide snapshot is not authorization.
    void act(const GuideCommand& command) {
        int pos=find(command.id);
        if(pos<0) return;
        Entry& job=jobs_[pos];
        if(!actionAllowed(job.state,command.action)) return;
        if(command.action==PauseDownload) job.state=Paused;
        else if(command.action==ResumeDownload) job.state=Queued;
        else if(command.action==CancelDownload) job.state=Cancelling;
    }
    static DownloadRow row(const Entry& job) {
        DownloadRow result;
        std::memcpy(result.id,job.item.id,sizeof(result.id));
        std::memcpy(result.title,job.item.title,sizeof(result.title));
        result.state=job.state;
        unsigned int value=static_cast<unsigned int>(job.received*100/job.item.size);
        // 100% is reserved for verification AND successful publication.
        result.progress=job.state==Completed?100:(value>=100?99:value);
        return result;
    }
public:
    explicit ResidentDownloads(DownloadBackend& backend): count_(0), backend_(backend) {}
    bool enqueue(const AuthorizedDownload& item) {
        if(count_==Capacity || !valid(item) || find(item.id)>=0 || !backend_.authorized(item)) return false;
        uint64_t recovered=0;
        if(!backend_.recoverOffset(item,recovered) || recovered>item.size) return false;
        Entry& job=jobs_[count_++];
        job.item=item;
        unsigned int titleLength=static_cast<unsigned int>(std::strlen(item.title));
        std::memset(job.item.title+titleLength,0,sizeof(job.item.title)-titleLength);
        job.state=recovered==item.size?Verifying:(recovered?Paused:Queued);
        job.received=recovered;
        job.verified=false;
        return true;
    }
    DownloadSnapshot snapshot() const {
        DownloadSnapshot result;
        for(unsigned int i=0; i<count_; ++i) result.append(row(jobs_[i]));
        return result;
    }
    // Caller may pass a stale snapshot. The action is revalidated on tick.
    bool post(const DownloadRow& observed, DownloadAction action) {
        return commands_.push(observed,action);
    }
    bool postById(const char (&id)[33], DownloadAction action) {
        if(!hex(id,32)) return false;
        int pos=find(id);
        return pos>=0 && post(row(jobs_[pos]),action);
    }
    // Explicit worker-owned removal of terminal metadata, never files.
    bool forget(const char (&id)[33]) {
        if(!hex(id,32)) return false;
        int pos=find(id);
        if(pos<0 || !terminal(jobs_[pos].state)) return false;
        // Prevent stale queued commands from acting on a later reuse of the ID.
        if(commands_.size()!=0) return false;
        for(unsigned int i=static_cast<unsigned int>(pos)+1; i<count_; ++i)
            jobs_[i-1]=jobs_[i];
        --count_;
        return true;
    }
    // At most one command OR one bounded backend step per invocation.
    // No I/O when foreground is unknown. During a known game only opt-in
    // transfer is allowed; verification/publication are deferred to dashboard.
    void tick(ForegroundActivity activity, bool duringGame, bool networkReady, bool storageReady) {
        GuideCommand command;
        if(commands_.pop(command)) {
            act(command); // command consumption never performs disk/network I/O
            return;
        }
        if(!storageReady || (activity!=ActivityDashboard && activity!=ActivityGame) ||
           (activity==ActivityGame && !duringGame)) return;
        const unsigned int budget=activity==ActivityGame?16u*1024u:64u*1024u;
        for(unsigned int i=0; i<count_; ++i) {
            Entry& job=jobs_[i];
            if(job.state==Cancelling) {
                // Cancel stops transfer immediately; private cleanup waits for
                // dashboard and available storage. No retry is required.
                if(activity!=ActivityDashboard) continue;
                job.state=backend_.discard(job.item)?Cancelled:Failed;
                return;
            }
            if(job.state==Verifying) {
                if(activity!=ActivityDashboard) continue;
                if(job.verified) {
                    job.state=backend_.publish(job.item)?Completed:Failed;
                } else {
                    VerificationOutcome result=backend_.verify(job.item,budget);
                    if(result==VerificationPassed) job.verified=true;
                    else if(result!=VerificationMore) job.state=Failed;
                }
                return;
            }
            if(job.state!=Transferring) continue;
            if(!networkReady) return;
            advance(job,budget);
            return;
        }
        if(!networkReady) return;
        for(unsigned int i=0; i<count_; ++i) {
            Entry& job=jobs_[i];
            if(job.state==Queued) {
                job.state=Transferring;
                advance(job,budget);
                return;
            }
        }
    }
private:
    void advance(Entry& job, unsigned int budget) {
        uint64_t remaining=job.item.size-job.received;
        unsigned int allowed=remaining<budget?static_cast<unsigned int>(remaining):budget;
        TransferStep result=backend_.transfer(job.item,job.received,allowed);
        if(result.outcome==TransferProgress && result.written>0 && result.written<=allowed) {
            job.received+=result.written;
            if(job.received==job.item.size) job.state=Verifying;
        } else if(result.outcome==TransferRetry && result.written==0) job.state=Paused;
        else job.state=Failed;
    }
};

// Worker-side monotonic cadence. Default target ceilings for synthetic model:
// game 16 KiB / 50 ms, dashboard 64 KiB / 10 ms. No catch-up bursts; the
// platform must sleep/yield between polls. These are not measured Xbox rates.
class ResidentPump {
    ResidentDownloads& queue_;
    uint32_t last_;
    bool started_;
    ResidentPump(const ResidentPump&);
    ResidentPump& operator=(const ResidentPump&);
public:
    explicit ResidentPump(ResidentDownloads& queue):queue_(queue),last_(0),started_(false){}
    bool poll(uint32_t nowMs, ForegroundActivity activity, bool duringGame,
              bool networkReady, bool storageReady) {
        const uint32_t interval=activity==ActivityDashboard?10u:50u;
        if(started_ && static_cast<uint32_t>(nowMs-last_)<interval) return false;
        started_=true;
        last_=nowMs;
        queue_.tick(activity,duringGame,networkReady,storageReady);
        return true;
    }
};
}
#endif
