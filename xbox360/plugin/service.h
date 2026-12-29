#ifndef NEXUS_SERVICE_H
#define NEXUS_SERVICE_H
#include "core.h"
#include "session.h"
#include <cstring>
namespace nexus {
enum Route { UnknownRoute, PairRoute, StatusRoute, InputRoute, LogoutRoute, LibraryRoute, FilesRoute, DashboardsRoute, PluginsRoute, DownloadsRoute };
inline Route route(const char* method,const char* path){
    if(!method||!path)return UnknownRoute;
    if(!std::strcmp(method,"POST")){
        if(!std::strcmp(path,"/v1/pair"))return PairRoute;
        if(!std::strcmp(path,"/v1/input"))return InputRoute;
        if(!std::strcmp(path,"/v1/logout"))return LogoutRoute;
    }
    if(!std::strcmp(method,"GET")){
        if(!std::strcmp(path,"/v1/status"))return StatusRoute;
        if(!std::strcmp(path,"/v1/library"))return LibraryRoute;
        if(!std::strcmp(path,"/v1/files"))return FilesRoute;
        if(!std::strcmp(path,"/v1/dashboards"))return DashboardsRoute;
        if(!std::strcmp(path,"/v1/plugins"))return PluginsRoute;
        if(!std::strcmp(path,"/v1/downloads"))return DownloadsRoute;
    }
    return UnknownRoute;
}
inline int buttonFromText(const char* p){
    if(!p)return -1;
    const char* names[]={"up","down","left","right","a","b","x","y","lb","rb","lt","rt","start","back","guide"};
    for(int i=0;i<ButtonCount;++i)if(!std::strcmp(p,names[i]))return i;
    return -1;
}
// Reference adapter dispatch: TLS and method/path parsing happen OUTSIDE.
// No unimplemented routes are reported as successful.
inline Result dispatch(Platform& platform,Sessions& sessions,bool verifiedTls,Seconds now,
    const char* token,unsigned int n,Route r,const char* button){
    if(r==UnknownRoute||r==PairRoute)return Invalid;
    const unsigned int scope=r==InputRoute?Control:ReadOnly;
    if(!sessions.authorize(verifiedTls,now,token,n,scope))return Unauthorized;
    if(r==LogoutRoute)return sessions.revoke(verifiedTls,token,n)?Ok:Unauthorized;
    if(r==InputRoute)return input(platform,true,buttonFromText(button));
    return Unsupported;
}
inline const char* probeReply(const char* bytes,unsigned int n){
    static const char request[]="NEXUS360_DISCOVER_V1";
    if(!bytes||n!=sizeof(request)-1||std::memcmp(bytes,request,n))return 0;
    // Explicitly not a connectable HTTPS service; no fictitious capability.
    return "{\"protocol\":1,\"name\":\"Nexus360 Native Probe\",\"mode\":\"native-probe\",\"port\":0,\"pairing\":false}";
}
}
#endif
