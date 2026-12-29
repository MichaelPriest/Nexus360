#include "service.h"
#include <cassert>
#include <cstring>
struct FakeEntropy : nexus::Entropy{
    unsigned int serial;bool fail;
    FakeEntropy():serial(0),fail(false){}
    bool fill(unsigned char* dest,unsigned int n){if(fail)return false;for(unsigned int i=0;i<n;++i)dest[i]=static_cast<unsigned char>(++serial);return true;}
};
struct Controller : nexus::Platform{
    int calls;Controller():calls(0){}
    bool supportsInput()const{return true;}
    bool pulse(nexus::Button){++calls;return true;}
};
int main(){
    using namespace nexus;
    FakeEntropy random; Sessions sessions(random); Controller hw;
    char code[Sessions::CodeLength+1],token[Sessions::TokenLength+1];
    assert(!sessions.openLocal(0,ReadOnly|Admin,code));
    random.fail=true;assert(!sessions.openLocal(0,ReadOnly,code));random.fail=false;
    assert(sessions.openLocal(10,ReadOnly,code));
    assert(!sessions.pair(false,11,code,32,token));assert(sessions.pair(true,11,code,32,token));
    assert(!sessions.pair(true,11,code,32,token)); // caller's output cleared on failure
    assert(sessions.openLocal(12,ReadOnly,code));assert(sessions.pair(true,12,code,32,token));
    assert(!sessions.authorize(false,12,token,64,ReadOnly));
    assert(sessions.authorize(true,12,token,64,ReadOnly));
    assert(dispatch(hw,sessions,true,12,token,64,InputRoute,"a")==Unauthorized&&hw.calls==0);
    assert(dispatch(hw,sessions,true,12,token,64,FilesRoute,0)==Unsupported);
    assert(dispatch(hw,sessions,true,12,token,64,LogoutRoute,0)==Ok);
    assert(!sessions.authorize(true,12,token,64,ReadOnly));
    assert(sessions.openLocal(20,ReadOnly|Control,code));
    assert(sessions.pair(true,20,code,32,token));
    assert(dispatch(hw,sessions,true,20,token,64,InputRoute,"a")==Ok&&hw.calls==1);
    assert(dispatch(hw,sessions,true,20,token,64,InputRoute,"unknown")==Invalid&&hw.calls==1);
    assert(!sessions.authorize(true,3620,token,64,Control));
    assert(sessions.openLocal(30,ReadOnly,code));
    for(int i=0;i<5;++i)assert(!sessions.pair(true,30,"bad",3,token));
    assert(!sessions.pair(true,30,code,32,token));
    assert(sessions.openLocal(40,ReadOnly,code));assert(!sessions.pair(true,340,code,32,token));
    sessions.revokeAll();
    assert(route("GET","/v1/status")==StatusRoute);
    assert(route("GET","/v1/status?x=1")==UnknownRoute);
    assert(route("POST","/v1/files/delete")==UnknownRoute);
    assert(!probeReply("bad",3));
    const char* p=probeReply("NEXUS360_DISCOVER_V1",20);assert(p&&std::strstr(p,"\"pairing\":false"));
}
