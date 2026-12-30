// Experimental resident-module SOURCE. Requires authorized Xbox 360 XDK and
// a diagnostic loader calling Start/Stop serially. No work in DllMain.
#if !defined(NEXUS_XDK)
#error Compile with an authorized Xbox 360 XDK only
#endif
#include "probe_socket.h"
#include "probe_runtime.h"

static volatile LONG stopRequested=0;
// 0=stopped, 1=starting, 2=waiting LAN, 3=listening, 4=worker failed,
// 5=stop requested but join not yet confirmed. Query does not expose secrets.
static volatile LONG diagnosticState=0;
static HANDLE worker=0;

class XdkProbe : public nexus::ProbeBackend {
    nexus::ProbeSocket socket_;
public:
    bool address(uint32_t& host){
        XNADDR addr;ZeroMemory(&addr,sizeof(addr));
        if(!XNetGetTitleXnAddr(&addr))return false;
        host=ntohl(addr.ina.s_addr);return true;
    }
    bool open(const char* ip,unsigned short port){return socket_.open(ip,port);}
    bool tick(uint32_t now){return socket_.tick(now);}
    void close(){socket_.close();}
};
static DWORD WINAPI ProbeWorker(LPVOID){
    XNetStartupParams params;
    ZeroMemory(&params,sizeof(params));
    params.cfgSizeOfStruct=sizeof(params);
    // No bypass-security flags.
    if(XNetStartup(&params)!=0){InterlockedExchange(&diagnosticState,4);return 1;}
    WSADATA data;
    if(WSAStartup(MAKEWORD(2,2),&data)!=0){
        XNetCleanup();InterlockedExchange(&diagnosticState,4);return 2;
    }
    {
        XdkProbe backend;nexus::ProbeRuntime runtime(backend);
        runtime.start();
        while(InterlockedCompareExchange(&stopRequested,0,0)==0){
            runtime.poll(static_cast<uint32_t>(GetTickCount()));
            InterlockedExchange(&diagnosticState,runtime.state()==nexus::ProbeListening?3:2);
            Sleep(runtime.state()==nexus::ProbeWaiting?100:10);
        }
        runtime.stop();
    }
    WSACleanup();XNetCleanup();
    return 0;
}
// Start/Stop MUST be serialized by the diagnostic loader. Start success means
// worker created, not network ready. Query is an atomic diagnostic snapshot.
extern "C" __declspec(dllexport) BOOL NexusConnectStart(){
    if(worker)return FALSE;
    InterlockedExchange(&stopRequested,0);
    InterlockedExchange(&diagnosticState,1);
    worker=CreateThread(0,0,ProbeWorker,0,0,0);
    if(!worker)InterlockedExchange(&diagnosticState,4);
    return worker!=0;
}
extern "C" __declspec(dllexport) LONG NexusConnectQuery(){
    if(InterlockedCompareExchange(&stopRequested,0,0)!=0&&
       InterlockedCompareExchange(&diagnosticState,0,0)!=0)return 5;
    return InterlockedCompareExchange(&diagnosticState,0,0);
}
extern "C" __declspec(dllexport) BOOL NexusConnectStop(){
    if(!worker){InterlockedExchange(&diagnosticState,0);return TRUE;}
    InterlockedExchange(&stopRequested,1);
    if(WaitForSingleObject(worker,3000)!=WAIT_OBJECT_0)return FALSE;
    CloseHandle(worker);worker=0;
    InterlockedExchange(&diagnosticState,0);
    return TRUE;
}
BOOL WINAPI DllMain(HANDLE,DWORD,LPVOID){return TRUE;}
