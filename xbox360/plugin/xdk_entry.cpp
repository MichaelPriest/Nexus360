// Experimental XDK translation unit. Not validated against an Xbox SDK or hardware.
// No work in DllMain; a diagnostic loader must call the explicit exports.
// Never advertise HTTPS/control until the secure native transport exists.
#if !defined(NEXUS_XDK)
#error Compile with an authorized Xbox 360 XDK only
#endif
#include "probe_socket.h"
static volatile LONG stopRequested=0;
static HANDLE worker=0;
static DWORD WINAPI ProbeWorker(LPVOID){
    XNetStartupParams params;
    ZeroMemory(&params,sizeof(params));
    params.cfgSizeOfStruct=sizeof(params);
    // Do not set bypass-security flags.
    if(XNetStartup(&params)!=0)return 1;
    WSADATA data;
    if(WSAStartup(MAKEWORD(2,2),&data)!=0){XNetCleanup();return 2;}
    DWORD result=0;
    {
        nexus::ProbeSocket probe;
        if(!probe.open("0.0.0.0",47361))result=3;
        else while(InterlockedCompareExchange(&stopRequested,0,0)==0){
            if(!probe.tick(GetTickCount())){result=4;break;}
        }
    }
    WSACleanup();XNetCleanup();
    return result;
}
// Diagnostic loader must call Start/Stop serially and Stop successfully before unload.
// Not invoked by DashLaunch automatically; no untested production hooks.
extern "C" __declspec(dllexport) BOOL NexusConnectStart(){
    if(worker)return FALSE;
    InterlockedExchange(&stopRequested,0);
    worker=CreateThread(0,0,ProbeWorker,0,0,0);
    return worker!=0;
}
extern "C" __declspec(dllexport) BOOL NexusConnectStop(){
    if(!worker)return TRUE;
    InterlockedExchange(&stopRequested,1);
    if(WaitForSingleObject(worker,3000)!=WAIT_OBJECT_0)return FALSE;
    CloseHandle(worker);worker=0;return TRUE;
}
BOOL WINAPI DllMain(HANDLE,DWORD,LPVOID){return TRUE;}
