// Host diagnostic executable only, no console APIs.
#include "probe_socket.h"
#include <cstdio>
#include <cstdlib>
#include <csignal>
#include <ctime>
static volatile sig_atomic_t stopRequested=0;
static void stop(int){stopRequested=1;}
int main(int argc,char** argv){
    if(argc!=3){std::fprintf(stderr,"Usage: nexus-probe IPv4 port\n");return 2;}
    char* end=0;const long port=std::strtol(argv[2],&end,10);
    if(!end||*end||port<1||port>65535)return 2;
    nexus::ProbeSocket probe;
    if(!probe.open(argv[1],static_cast<unsigned short>(port)))return 3;
    std::signal(SIGTERM,stop);std::signal(SIGINT,stop);
    std::puts("Nexus native probe: diagnostic only; no pairing or remote control");std::fflush(stdout);
    while(!stopRequested){
        struct timespec ts;
        if(clock_gettime(CLOCK_MONOTONIC,&ts)!=0)return 4;
        const unsigned long ms=static_cast<unsigned long>(ts.tv_sec)*1000+ts.tv_nsec/1000000;
        if(!probe.tick(ms))return 5;
    }
    return 0;
}
