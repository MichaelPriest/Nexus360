#include "probe_runtime.h"
#include <cassert>
#include <cstring>
using namespace nexus;
struct Mock : ProbeBackend {
    uint32_t ip;
    bool ready,bindOk,tickOk,active;
    unsigned int addresses,opens,closes,ticks;
    char lastIp[16];
    Mock():ip(0xc0a80102),ready(false),bindOk(true),tickOk(true),active(false),
      addresses(0),opens(0),closes(0),ticks(0){lastIp[0]=0;}
    bool address(uint32_t& v){++addresses;v=ip;return ready;}
    bool open(const char* ip,unsigned short port){
        assert(!active&&port==47361);++opens;std::strcpy(lastIp,ip);active=bindOk;return bindOk;
    }
    bool tick(uint32_t){assert(active);++ticks;return tickOk;}
    void close(){assert(active);++closes;active=false;}
};
int main(){
    Mock m;ProbeRuntime runtime(m);
    assert(!privateLan(0)&&!privateLan(0x08080808)&&!privateLan(0x7f000001));
    assert(privateLan(0x0a000001)&&privateLan(0xac100001)&&privateLan(0xac1fffff));
    assert(!privateLan(0xac200001)&&privateLan(0xa9fe0101)&&!privateLan(0xa9feff01));
    runtime.poll(0);assert(m.addresses==0);
    assert(runtime.start()&&!runtime.start());
    const uint32_t nearWrap=0xfffffff0u;
    runtime.poll(nearWrap);assert(m.addresses==1&&runtime.state()==ProbeWaiting);
    m.ready=true;runtime.poll(25);assert(m.opens==0);
    m.bindOk=false;runtime.poll(240);assert(runtime.stats().bindFailures==1&&m.opens==1&&!m.active);
    runtime.poll(250);assert(m.opens==1);
    m.bindOk=true;runtime.poll(490);
    assert(runtime.state()==ProbeListening&&runtime.stats().binds==1&&m.active);
    assert(std::strcmp(m.lastIp,"192.168.1.2")==0&&m.ticks==1);
    m.ip=0xc0a80103;runtime.poll(1490);
    assert(runtime.stats().losses==1&&runtime.stats().binds==2&&m.closes==1);
    assert(std::strcmp(m.lastIp,"192.168.1.3")==0);
    m.tickOk=false;runtime.poll(1491);assert(!m.active&&runtime.state()==ProbeWaiting);
    m.tickOk=true;runtime.poll(1740);assert(!m.active);
    runtime.poll(1741);assert(m.active&&runtime.stats().binds==3);
    m.ip=0x08080808;runtime.poll(2741);assert(!m.active&&runtime.state()==ProbeWaiting);
    runtime.stop();runtime.stop();assert(runtime.state()==ProbeStopped);
    assert(runtime.start());assert(runtime.stats().binds==0);
    m.ip=0x0a000001;runtime.poll(0);assert(m.active);
    runtime.stop();assert(!m.active&&m.closes==4);
}
