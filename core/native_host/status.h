#ifndef NEXUS_STATUS_H
#define NEXUS_STATUS_H
#include <sstream>
#include <string>
#include <stdint.h>
#include <limits>
namespace nexus_status {
struct Snapshot {
    std::string mode;
    bool linkKnown,linkActive,storageKnown,controllersKnown,languageKnown;
    uint64_t storageBytes,freeBytes;
    unsigned controllers,language;
    Snapshot():mode("cpp-host"),linkKnown(false),linkActive(false),storageKnown(false),controllersKnown(false),languageKnown(false),storageBytes(0),freeBytes(0),controllers(0),language(0){}
};
inline bool diskBytes(uint64_t blockSize,uint64_t blocks,uint64_t freeBlocks,uint64_t& total,uint64_t& available) {
    const uint64_t max=std::numeric_limits<uint64_t>::max();
    if(!blockSize||freeBlocks>blocks||blocks>max/blockSize)return false;
    total=blocks*blockSize;available=freeBlocks*blockSize;
    return true;
}
inline std::string render(const Snapshot& s,bool catalog=false,bool files=false,bool downloads=false,bool uploads=false){
    // Mode is selected locally by the platform adapter, never taken from network input.
    const char* mode=s.mode=="xsdk-lab"?"xsdk-lab":"cpp-host";
    std::ostringstream out;
    out<<"{\"mode\":\""<<mode<<"\",\"dashboard\":null,\"title\":null,\"cpu_c\":null,\"gpu_c\":null,\"storage_bytes\":";
    if(s.storageKnown)out<<s.storageBytes;else out<<"null";
    if(s.mode=="xsdk-lab"){
        out<<",\"storage_free_bytes\":";if(s.storageKnown)out<<s.freeBytes;else out<<"null";
        out<<",\"controller_count\":";if(s.controllersKnown)out<<s.controllers;else out<<"null";
        out<<",\"language_id\":";if(s.languageKnown)out<<s.language;else out<<"null";
        out<<",\"network_link\":";if(s.linkKnown)out<<(s.linkActive?"true":"false");else out<<"null";
    }
    out<<",\"capabilities\":[\"status\",\"logout\"";
    if(catalog)out<<",\"library\",\"dashboards\",\"plugins\"";
    if(files)out<<",\"files\"";
    if(downloads)out<<",\"downloads\"";
    if(uploads)out<<",\"uploads\"";
    out<<"],\"hardware_verified\":false}";
    return out.str();
}
}
#endif
