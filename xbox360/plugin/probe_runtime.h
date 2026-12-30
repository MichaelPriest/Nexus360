#ifndef NEXUS_PROBE_RUNTIME_H
#define NEXUS_PROBE_RUNTIME_H
#include <stdint.h>
#include <cstdio>

namespace nexus {
// One worker owns the runtime and all backend calls. External stop requests
// must be marshalled to that worker, which closes before its thread returns.
enum ProbeState { ProbeStopped, ProbeWaiting, ProbeListening };
struct ProbeStats {
    unsigned int binds, losses, bindFailures;
    ProbeStats():binds(0),losses(0),bindFailures(0){}
};
class ProbeBackend {
public:
    virtual ~ProbeBackend(){}
    // Return a host-order address. Never supply a public or wildcard bind.
    virtual bool address(uint32_t& host)=0;
    virtual bool open(const char* ip,unsigned short port)=0;
    virtual bool tick(uint32_t now)=0; // bounded wait <= 100 ms on probe socket
    virtual void close()=0;
};
inline bool privateLan(uint32_t host) {
    return (host>>24)==10 || (host>>20)==0xac1 ||
        (host>>16)==0xc0a8 || ((host>>16)==0xa9fe &&
            ((host>>8)&255u)!=0 && ((host>>8)&255u)!=255);
}
class ProbeRuntime {
    ProbeBackend& backend_;
    const unsigned short port_;
    ProbeState state_;
    uint32_t bound_, lastCheck_;
    bool checked_;
    ProbeStats stats_;
    ProbeRuntime(const ProbeRuntime&);
    ProbeRuntime& operator=(const ProbeRuntime&);
    static void increase(unsigned int& n){if(n!=~0u)++n;}
    void lose(){
        if(state_==ProbeListening){backend_.close();increase(stats_.losses);}
        state_=ProbeWaiting;bound_=0;
    }
public:
    explicit ProbeRuntime(ProbeBackend& backend,unsigned short port=47361)
        :backend_(backend),port_(port),state_(ProbeStopped),bound_(0),lastCheck_(0),checked_(false){}
    ~ProbeRuntime(){stop();}
    bool start(){
        if(state_!=ProbeStopped||!port_)return false;
        stats_=ProbeStats();checked_=false;bound_=0;state_=ProbeWaiting;return true;
    }
    void stop(){
        if(state_==ProbeListening)backend_.close();
        state_=ProbeStopped;bound_=0;checked_=false;
    }
    ProbeState state()const{return state_;}
    ProbeStats stats()const{return stats_;}
    uint32_t boundAddress()const{return bound_;}
    // Monotonic unsigned milliseconds, including 32-bit clock wrap.
    // No retry bursts. Caller yields between polls while waiting.
    void poll(uint32_t now){
        if(state_==ProbeStopped)return;
        uint32_t interval=state_==ProbeListening?1000u:250u;
        if(!checked_||static_cast<uint32_t>(now-lastCheck_)>=interval){
            checked_=true;lastCheck_=now;
            uint32_t addr=0;
            if(!backend_.address(addr)||!privateLan(addr)){
                lose();return;
            }
            if(state_==ProbeListening&&addr!=bound_)lose();
            if(state_==ProbeWaiting){
                char ip[16];
                std::sprintf(ip,"%u.%u.%u.%u",static_cast<unsigned int>(addr>>24),
                    static_cast<unsigned int>((addr>>16)&255u),
                    static_cast<unsigned int>((addr>>8)&255u),
                    static_cast<unsigned int>(addr&255u));
                if(!backend_.open(ip,port_)){increase(stats_.bindFailures);return;}
                state_=ProbeListening;bound_=addr;increase(stats_.binds);
            }
        }
        if(state_==ProbeListening&&!backend_.tick(now)){
            lose();lastCheck_=now;
        }
    }
};
}
#endif
