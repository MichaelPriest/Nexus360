// Foreground diagnostic of the proposed service lifecycle. NOT a resident XEX.
#include "../plugin/probe_socket.h"
#include "../plugin/probe_runtime.h"
#include <xsdk/net.h>
#include <xsdk/log.h>
#include <xsdk/thread.h>
#include <atomic>
#include <pthread.h>
#include <ctime>

static bool monotonicMs(uint32_t& out){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)!=0)return false;
    out=static_cast<uint32_t>(static_cast<uint64_t>(t.tv_sec)*1000u+t.tv_nsec/1000000);
    return true;
}
class XsdkProbe : public nexus::ProbeBackend {
    nexus::ProbeSocket socket_;
public:
    bool address(uint32_t& host) override {
        struct in_addr addr={};
        if(xsdk_net_address(&addr)!=0)return false;
        host=ntohl(addr.s_addr);return true;
    }
    bool open(const char* ip,unsigned short port) override {return socket_.open(ip,port);}
    bool tick(uint32_t now) override {return socket_.tick(now);}
    void close() override {socket_.close();}
};
struct Cycle {
    std::atomic<bool> stop;
    bool healthy;
    Cycle():stop(false),healthy(false){}
};
static void* worker(void* context){
    Cycle& cycle=*static_cast<Cycle*>(context);
    XsdkProbe backend;nexus::ProbeRuntime runtime(backend);
    if(!runtime.start())return nullptr;
    nexus::ProbeState previous=nexus::ProbeStopped;
    bool clockOk=true;
    while(!cycle.stop.load()){
        uint32_t now;
        if(!monotonicMs(now)){clockOk=false;break;}
        runtime.poll(now);
        if(runtime.state()!=previous){
            previous=runtime.state();
            xsdk_log_write("Alpha worker state=%u binds=%u losses=%u",
                static_cast<unsigned int>(previous),runtime.stats().binds,runtime.stats().losses);
        }
        // Poll already waits up to 100 ms when listening; yield even on traffic.
        xsdk_thread_sleep(previous==nexus::ProbeWaiting?100:10);
    }
    runtime.stop();
    const nexus::ProbeStats stats=runtime.stats();
    cycle.healthy=clockOk&&stats.binds>0;
    xsdk_log_write("Alpha worker stopped; binds=%u losses=%u bind failures=%u",
        stats.binds,stats.losses,stats.bindFailures);
    return nullptr;
}
int main(){
    xsdk_log_write("Nexus Alpha foreground diagnostic: two start/stop cycles; no pairing, control or resident hooks.");
    for(unsigned int n=1;n<=2;++n){
        Cycle cycle;pthread_t thread;
        if(pthread_create(&thread,nullptr,worker,&cycle)!=0){
            xsdk_log_write("Worker creation failed.");return 1;
        }
        xsdk_log_write("Cycle %u started; UDP discovery for 30 seconds when LAN is ready.",n);
        uint32_t start=0,now=0;
        const bool initialClock=monotonicMs(start);
        bool clockOk=initialClock;
        while(clockOk){
            clockOk=monotonicMs(now);
            if(!clockOk||static_cast<uint32_t>(now-start)>=30000u)break;
            xsdk_thread_sleep(100);
        }
        cycle.stop.store(true);
        // Do not destroy the worker's context before a confirmed join.
        // On unexpected join failure keep this title alive, do not unload.
        if(pthread_join(thread,nullptr)!=0){
            xsdk_log_write("Join failed; stop requested, do not install or reuse this build.");
            for(;;)xsdk_thread_sleep(1000);
        }
        if(!clockOk||!cycle.healthy){xsdk_log_write("Cycle failed; check LAN and logs.");return 2;}
        xsdk_log_write("Cycle %u joined and socket closed.",n);
        if(n==1)xsdk_thread_sleep(500);
    }
    xsdk_log_write("Alpha foreground lifecycle PASS. Residency NOT tested.");
    return 0;
}
