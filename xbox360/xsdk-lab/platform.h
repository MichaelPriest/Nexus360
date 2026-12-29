#ifndef NEXUS_XSDK_PLATFORM_H
#define NEXUS_XSDK_PLATFORM_H
#include "../../core/native_host/status.h"
#include <xsdk/net.h>
#include <xsdk/system.h>
#include <xsdk/kernel.h>
#include <sys/statvfs.h>
namespace nexus_xsdk {
inline nexus_status::Snapshot snapshot(){
    nexus_status::Snapshot s;s.mode="xsdk-lab";
    uint32_t link=0;
    if(xsdk_net_link(&link)==0){s.linkKnown=true;s.linkActive=(link&XSDK_NET_LINK_ACTIVE)!=0;}
    const uint32_t language=xsdk_system_language();
    if(language>=1&&language<=12){s.languageKnown=true;s.language=language;}
    struct statvfs v;
    if(statvfs("hdd:/",&v)==0)
        s.storageKnown=nexus_status::diskBytes(v.f_frsize,v.f_blocks,v.f_bavail,s.storageBytes,s.freeBytes);
    unsigned count=0;bool known=true;
    for(uint32_t i=0;i<4;++i){
        INPUT_STATE state={};const uint32_t result=XamInputGetState(i,0,&state);
        if(result==0)++count;
        else if(result!=0x48F)known=false; // Documented XSDK disconnected result; unknown errors remain unknown.
    }
    if(known){s.controllersKnown=true;s.controllers=count;}
    return s;
}
}
#endif
