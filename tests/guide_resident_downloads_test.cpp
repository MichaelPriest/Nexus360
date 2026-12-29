#include "../core/guide/resident_downloads.h"
#include <cassert>
#include <cstring>
using namespace nexus;

static AuthorizedDownload item(char id, uint64_t size=65536) {
    AuthorizedDownload a={};
    std::memset(a.id,id,32);
    std::memset(a.sha256,'a',64);
    std::strcpy(a.title,"Authorized fixture");
    a.size=size;
    return a;
}

struct Backend : DownloadBackend {
    bool allowed, retry, dishonest, mismatch, publishOk, discardOk;
    unsigned int chunks, verifies, publications, discards, lastBudget;
    uint64_t lastOffset;
    Backend():allowed(true),retry(false),dishonest(false),mismatch(false),publishOk(true),discardOk(true),
        chunks(0),verifies(0),publications(0),discards(0),lastBudget(0),lastOffset(0){}
    bool authorized(const AuthorizedDownload&){return allowed;}
    TransferStep transfer(const AuthorizedDownload&,uint64_t offset,unsigned int budget) {
        ++chunks;lastBudget=budget;lastOffset=offset;
        if(retry)return TransferStep(TransferRetry);
        return TransferStep(TransferProgress,dishonest?budget+1:budget);
    }
    VerificationOutcome verify(const AuthorizedDownload&,unsigned int) {
        ++verifies;
        if(mismatch)return VerificationFailed;
        return verifies%2==0?VerificationPassed:VerificationMore;
    }
    bool publish(const AuthorizedDownload&){++publications;return publishOk;}
    bool discard(const AuthorizedDownload&){++discards;return discardOk;}
};
static DownloadRow first(const ResidentDownloads& q) {
    DownloadSnapshot s=q.snapshot();assert(s.count>0);return s.rows[0];
}

static void background_and_commands() {
    Backend b;ResidentDownloads q(b);
    AuthorizedDownload a=item('1');
    assert(q.enqueue(a));assert(!q.enqueue(a));
    DownloadRow queued=first(q);assert(queued.state==Queued);
    q.tick(ActivityUnknown,true,true,true);q.tick(ActivityGame,false,true,true);
    q.tick(ActivityGame,true,false,true);q.tick(ActivityDashboard,true,true,false);
    assert(b.chunks==0);
    q.tick(ActivityGame,true,true,true);
    assert(b.chunks==1&&b.lastBudget==16384&&b.lastOffset==0);
    assert(first(q).progress==25&&first(q).state==Transferring);
    assert(q.post(first(q),PauseDownload));
    assert(b.chunks==1); // UI submission no I/O
    q.tick(ActivityGame,true,true,true);
    assert(first(q).state==Paused&&b.chunks==1);
    assert(q.post(first(q),ResumeDownload));q.tick(ActivityGame,true,true,true);
    assert(first(q).state==Queued);
    q.tick(ActivityGame,true,true,true);assert(b.lastOffset==16384&&first(q).progress==50);
    q.tick(ActivityGame,true,true,true);q.tick(ActivityGame,true,true,true);
    assert(first(q).state==Verifying&&first(q).progress==99);
    assert(q.post(queued,CancelDownload)); // stale snapshot
    q.tick(ActivityDashboard,true,true,true);
    assert(b.discards==0&&first(q).state==Verifying);
    q.tick(ActivityGame,true,true,true);assert(b.verifies==0&&b.publications==0);
    q.tick(ActivityDashboard,true,true,true);assert(b.verifies==1&&b.publications==0);
    q.tick(ActivityDashboard,true,true,true);assert(b.verifies==2&&b.publications==0);
    q.tick(ActivityGame,true,true,true);assert(b.publications==0);
    q.tick(ActivityDashboard,true,true,true);
    assert(first(q).state==Completed&&first(q).progress==100&&b.publications==1);
    assert(q.forget(a.id)&&q.snapshot().count==0);
}

static void failures_and_limits() {
    Backend b;ResidentDownloads q(b);
    AuthorizedDownload a=item('a',1);
    b.allowed=false;assert(!q.enqueue(a));b.allowed=true;
    AuthorizedDownload bad=a;bad.sha256[0]='?';assert(!q.enqueue(bad));
    bad=a;bad.size=0;assert(!q.enqueue(bad));
    bad=a;bad.title[0]='\n';assert(!q.enqueue(bad));
    assert(q.enqueue(a));b.retry=true;
    q.tick(ActivityDashboard,true,true,true);
    assert(first(q).state==Paused&&first(q).progress==0);
    assert(q.post(first(q),ResumeDownload));q.tick(ActivityDashboard,true,true,true);b.retry=false;
    b.dishonest=true;q.tick(ActivityDashboard,true,true,true);
    assert(first(q).state==Failed&&b.publications==0);
    assert(q.forget(a.id));
    a=item('b',1);assert(q.enqueue(a));b.dishonest=false;b.mismatch=true;
    q.tick(ActivityDashboard,true,true,true);q.tick(ActivityDashboard,true,true,true);
    assert(first(q).state==Failed&&b.publications==0);
    assert(q.forget(a.id));
    for(char c='1';c<='8';++c)assert(q.enqueue(item(c)));
    assert(!q.enqueue(item('9'))&&q.snapshot().count==8);
    assert(q.post(first(q),CancelDownload));q.tick(ActivityUnknown,true,true,true);
    assert(first(q).state==Cancelling&&b.discards==0);
    assert(!q.post(first(q),ResumeDownload));
    q.tick(ActivityGame,true,true,true);assert(b.discards==0);
    q.tick(ActivityDashboard,true,true,false);assert(b.discards==0);
    q.tick(ActivityDashboard,true,true,true);
    assert(first(q).state==Cancelled&&b.discards==1);
    assert(!q.post(first(q),ResumeDownload));
}

static void queued_during_verification_and_cancel_failure() {
    Backend b;ResidentDownloads q(b);
    assert(q.enqueue(item('a',1)));
    assert(q.enqueue(item('b',1)));
    q.tick(ActivityGame,true,true,true);
    assert(q.snapshot().rows[0].state==Verifying);
    q.tick(ActivityGame,true,true,true);
    assert(q.snapshot().rows[1].state==Verifying&&b.chunks==2&&b.verifies==0);
    AuthorizedDownload c=item('c',1);assert(q.enqueue(c));
    DownloadSnapshot snapshot=q.snapshot();
    assert(q.post(snapshot.rows[2],CancelDownload));
    q.tick(ActivityGame,true,true,true);
    assert(q.snapshot().rows[2].state==Cancelling&&b.discards==0);
    // Finish two earlier verified entries, then test cleanup failure.
    for(unsigned int i=0;i<6;++i)q.tick(ActivityDashboard,true,true,true);
    b.discardOk=false;q.tick(ActivityDashboard,true,true,true);
    assert(q.snapshot().rows[2].state==Failed&&b.discards==1);
}
static void publication_failure() {
    Backend b;ResidentDownloads q(b);
    AuthorizedDownload a=item('f',1);assert(q.enqueue(a));
    q.tick(ActivityDashboard,true,true,true);
    q.tick(ActivityDashboard,true,true,true);
    q.tick(ActivityDashboard,true,true,true);
    b.publishOk=false;q.tick(ActivityDashboard,true,true,true);
    assert(first(q).state==Failed&&first(q).progress==99);
}
static void cadence_and_wrap() {
    Backend b;ResidentDownloads q(b);ResidentPump pump(q);
    assert(q.enqueue(item('a',1u<<20)));
    const uint32_t nearWrap=static_cast<uint32_t>(0xffffffffu)-20u;
    assert(pump.poll(nearWrap,ActivityGame,true,true,true)&&b.chunks==1);
    assert(!pump.poll(5,ActivityGame,true,true,true));
    assert(pump.poll(30,ActivityGame,true,true,true)&&b.chunks==2);
    assert(!pump.poll(39,ActivityDashboard,true,true,true));
    assert(pump.poll(40,ActivityDashboard,true,true,true)&&b.chunks==3&&b.lastBudget==65536);
    // Long delay produces one block, rather than accumulated catch-up work.
    assert(pump.poll(10000,ActivityDashboard,true,true,true)&&b.chunks==4);
    assert(!pump.poll(10000,ActivityDashboard,true,true,true));
}
int main(){cadence_and_wrap();background_and_commands();failures_and_limits();queued_during_verification_and_cancel_failure();publication_failure();}
