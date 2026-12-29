// Standalone diagnostic TITLE, not a DashLaunch plugin. No control or mutations.
#include "../plugin/probe_socket.h"
#include <xsdk/net.h>
#include <xsdk/log.h>
#include <xsdk/thread.h>
#include <ctime>
#include <cstdio>
static unsigned long monotonicMs() {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)!=0) return 0;
    return static_cast<unsigned long>(t.tv_sec)*1000+t.tv_nsec/1000000;
}
int main() {
    xsdk_log_write("Nexus360 Probe: foreground UDP diagnostic, no pairing or hardware control.");
    // Only advertise a diagnostic endpoint after a valid LAN address is obtained.
    struct in_addr addr = {};
    int rc=0;
    for (int attempt=0;attempt<40;++attempt) {
        rc=xsdk_net_address(&addr);
        if(rc==0&&addr.s_addr!=INADDR_ANY)break;
        xsdk_thread_sleep(250);
    }
    if(rc!=0||addr.s_addr==INADDR_ANY){xsdk_log_write("No IPv4 address; exiting.");return 1;}
    char ip[16];
    const unsigned long host=ntohl(addr.s_addr);
    std::snprintf(ip,sizeof(ip),"%lu.%lu.%lu.%lu",(host>>24)&255UL,(host>>16)&255UL,(host>>8)&255UL,host&255UL);
    nexus::ProbeSocket probe;
    if(!probe.open(ip,47361)){xsdk_log_write("UDP bind failed; exiting.");return 3;}
    xsdk_log_write("Listening on %s UDP 47361 for 60 seconds; pair=false.",ip);
    unsigned long start=monotonicMs();
    if(!start)return 4;
    // The probe is intentionally finite and foreground-only. No resident hooks.
    while(true) {
        const unsigned long now=monotonicMs();
        if(!now||now-start>=60000)break;
        if(!probe.tick(now)){xsdk_log_write("UDP error; exiting.");return 5;}
    }
    xsdk_log_write("Diagnostic complete; socket closed.");
    return 0;
}
