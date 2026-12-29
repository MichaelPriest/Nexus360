#include "core.h"
#include "../../core/guide/guide_panel.h"
#include <cassert>
struct Fake : nexus::Platform {
    int calls;
    Fake():calls(0){}
    bool supportsInput() const {return true;}
    bool pulse(nexus::Button) {++calls;return true;}
};
// All evidence here is synthetic. No native Guide is opened by these tests.
struct GuideBackend : nexus::DownloadBackend {
    int io;
    GuideBackend():io(0){}
    bool authorized(const nexus::AuthorizedDownload&){return true;}
    nexus::TransferStep transfer(const nexus::AuthorizedDownload&,uint64_t,unsigned int budget){
        ++io;return nexus::TransferStep(nexus::TransferProgress,budget);
    }
    nexus::VerificationOutcome verify(const nexus::AuthorizedDownload&,unsigned int){++io;return nexus::VerificationPassed;}
    bool publish(const nexus::AuthorizedDownload&){++io;return true;}
    bool discard(const nexus::AuthorizedDownload&){++io;return true;}
};
static void guidePanelTests(){
    using namespace nexus;
    GuideBackend backend;ResidentDownloads queue(backend);GuidePanel panel;
    GuideEvidence valid;GuideFrame frame;
    assert(!panel.begin(valid)&&!panel.view(valid,frame)&&frame.downloads.count==0);
    valid.exactBuildValidated=valid.nativeSceneValidated=valid.lifecycleValidated=true;
    valid.conflictFree=valid.nativeGuideVisible=valid.localConsent=true;
    // Every signal individually is mandatory.
    for(int i=0;i<6;++i){
        GuideEvidence denied=valid;
        switch(i){case 0:denied.exactBuildValidated=false;break;case 1:denied.nativeSceneValidated=false;break;
        case 2:denied.lifecycleValidated=false;break;case 3:denied.conflictFree=false;break;
        case 4:denied.nativeGuideVisible=false;break;case 5:denied.localConsent=false;break;}
        assert(!panel.begin(denied));
    }
    AuthorizedDownload item={};std::memset(item.id,'a',32);std::memset(item.sha256,'b',64);
    std::strcpy(item.title,"Fixture");item.size=65536;assert(queue.enqueue(item));
    assert(panel.begin(valid));assert(panel.publishFrame(valid,queue.snapshot()));assert(panel.view(valid,frame));
    assert(frame.downloads.count==1&&frame.downloads.rows[0].state==Queued);
    const uint64_t first=frame.revision;
    frame.downloads.rows[0].title[0]='X';
    assert(panel.view(valid,frame)&&frame.downloads.rows[0].title[0]=='F');
    assert(!panel.submit(valid,first,1,PauseDownload));
    assert(!panel.submit(valid,first,0,ResumeDownload));
    assert(panel.publishFrame(valid,queue.snapshot()));
    assert(!panel.submit(valid,first,0,PauseDownload));
    assert(panel.view(valid,frame));
    assert(panel.submit(valid,frame.revision,0,PauseDownload));
    assert(!panel.submit(valid,frame.revision,0,CancelDownload));
    assert(backend.io==0&&queue.snapshot().rows[0].state==Queued);
    assert(panel.dispatch(valid,queue)&&!panel.dispatch(valid,queue));
    assert(queue.snapshot().rows[0].state==Queued&&backend.io==0);
    queue.tick(ActivityGame,true,true,true);assert(queue.snapshot().rows[0].state==Paused&&backend.io==0);
    // Close and reopen invalidates pending requests and old frame revisions.
    assert(panel.publishFrame(valid,queue.snapshot())&&panel.view(valid,frame));
    const uint64_t beforeClose=frame.revision;
    assert(panel.submit(valid,beforeClose,0,ResumeDownload));panel.close();
    assert(!panel.dispatch(valid,queue)&&!panel.view(valid,frame));
    assert(panel.begin(valid)&&panel.publishFrame(valid,queue.snapshot())&&panel.view(valid,frame));
    assert(!panel.submit(valid,beforeClose,0,ResumeDownload));
    assert(panel.submit(valid,frame.revision,0,ResumeDownload));
    GuideEvidence conflict=valid;conflict.conflictFree=false;
    assert(!panel.dispatch(conflict,queue)&&!panel.view(valid,frame));
    assert(queue.snapshot().rows[0].state==Paused&&backend.io==0);
    // Concurrent remote state change makes a locally observed action stale.
    assert(panel.begin(valid)&&panel.publishFrame(valid,queue.snapshot())&&panel.view(valid,frame));
    assert(panel.submit(valid,frame.revision,0,ResumeDownload));
    assert(queue.postById(item.id,CancelDownload));queue.tick(ActivityGame,true,true,true);
    assert(!panel.dispatch(valid,queue)&&queue.snapshot().rows[0].state==Cancelling&&backend.io==0);
    // Malformed snapshots fail closed, including duplicate IDs and bounds.
    DownloadSnapshot bad=queue.snapshot();bad.count=9;
    assert(!panel.publishFrame(valid,bad)&&!panel.view(valid,frame));
    assert(panel.begin(valid));bad=queue.snapshot();bad.rows[1]=bad.rows[0];bad.count=2;
    assert(!panel.publishFrame(valid,bad)&&!panel.view(valid,frame));
    assert(panel.begin(valid));bad=queue.snapshot();bad.rows[0].progress=100;
    assert(!panel.publishFrame(valid,bad)&&!panel.view(valid,frame));
    assert(backend.io==0);
}
int main() {
    guidePanelTests();
    Fake f;
    assert(nexus::input(f,false,nexus::A)==nexus::Unauthorized && f.calls==0);
    assert(nexus::input(f,true,-1)==nexus::Invalid && f.calls==0);
    assert(nexus::input(f,true,nexus::ButtonCount)==nexus::Invalid && f.calls==0);
    assert(nexus::input(f,true,nexus::A)==nexus::Ok && f.calls==1);
    nexus::DisabledPlatform p;
    assert(nexus::input(p,true,nexus::A)==nexus::Unsupported);
}
