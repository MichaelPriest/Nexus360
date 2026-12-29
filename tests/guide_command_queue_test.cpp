#include "../core/guide/command_queue.h"
#include <cassert>
#include <cstring>
int main() {
    nexus::GuideCommandQueue queue;
    nexus::DownloadRow row = {};
    std::memset(row.id,'a',32);
    row.state=nexus::Queued;
    assert(!queue.push(row,nexus::ResumeDownload));
    for(int i=0;i<16;++i) assert(queue.push(row,nexus::PauseDownload));
    assert(!queue.push(row,nexus::CancelDownload));
    nexus::GuideCommand cmd;
    assert(queue.pop(cmd));
    assert(cmd.action==nexus::PauseDownload);
    assert(queue.push(row,nexus::CancelDownload));
    for(int i=0;i<15;++i) { assert(queue.pop(cmd)); assert(cmd.action==nexus::PauseDownload); }
    assert(queue.pop(cmd));
    assert(cmd.action==nexus::CancelDownload);
    assert(!queue.pop(cmd));
    row.id[0]='!';
    assert(!queue.push(row,nexus::PauseDownload));
}
