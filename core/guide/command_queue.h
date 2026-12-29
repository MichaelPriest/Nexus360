#ifndef NEXUS_GUIDE_COMMAND_QUEUE_H
#define NEXUS_GUIDE_COMMAND_QUEUE_H
#include "download_snapshot.h"
namespace nexus {
struct GuideCommand { char id[33]; DownloadAction action; };
// Single-owner model. Platform adapter must serialize access across threads.
class GuideCommandQueue {
    enum { Capacity = 16 };
    GuideCommand entries_[Capacity];
    unsigned int head_, count_;
public:
    GuideCommandQueue(): head_(0), count_(0) {}
    bool push(const DownloadRow& row, DownloadAction action) {
        if (count_ == Capacity || !actionAllowed(row.state, action) || row.id[32] != 0) return false;
        for (unsigned int i=0;i<32;++i) {
            char c=row.id[i];
            if (!((c>='0' && c<='9') || (c>='a' && c<='f'))) return false;
        }
        GuideCommand& cmd=entries_[(head_+count_)%Capacity];
        for (unsigned int i=0;i<33;++i) cmd.id[i]=row.id[i];
        cmd.action=action;
        ++count_;
        return true;
    }
    bool pop(GuideCommand& out) {
        if (!count_) return false;
        out=entries_[head_];
        head_=(head_+1)%Capacity;
        --count_;
        return true;
    }
    unsigned int size() const { return count_; }
};
}
#endif
