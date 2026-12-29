#include "../xbox360/plugin/resident_download_api.h"
#include <cassert>
#include <cstring>
using namespace nexus;
struct EntropyFixture : Entropy {
    unsigned int serial;
    EntropyFixture():serial(0){}
    bool fill(unsigned char* dest,unsigned int n){
        for(unsigned int i=0;i<n;++i) dest[i]=static_cast<unsigned char>(++serial);
        return true;
    }
};
struct BackendFixture : DownloadBackend {
    int io;
    BackendFixture():io(0){}
    bool authorized(const AuthorizedDownload&){return true;}
    TransferStep transfer(const AuthorizedDownload&,uint64_t,unsigned int){++io;return TransferStep(TransferRetry);}
    VerificationOutcome verify(const AuthorizedDownload&,unsigned int){++io;return VerificationFailed;}
    bool publish(const AuthorizedDownload&){++io;return false;}
    bool discard(const AuthorizedDownload&){++io;return true;}
};
int main(){
    BackendFixture backend;ResidentDownloads queue(backend);
    AuthorizedDownload item={};std::memset(item.id,'a',32);std::memset(item.sha256,'a',64);
    std::strcpy(item.title,"Fixture");item.size=12;assert(queue.enqueue(item));
    EntropyFixture random;Sessions sessions(random);
    char code[33],readToken[65],controlToken[65],downloadToken[65];
    assert(sessions.openLocal(1,ReadOnly,code));assert(sessions.pair(true,1,code,32,readToken));
    assert(sessions.openLocal(2,ReadOnly|Control,code));assert(sessions.pair(true,2,code,32,controlToken));
    assert(sessions.openLocal(3,ReadOnly|DownloadControl,code));assert(sessions.pair(true,3,code,32,downloadToken));
    DownloadSnapshot out;
    assert(readResidentDownloads(queue,sessions,false,4,readToken,64,out)==Unauthorized&&out.count==0);
    assert(readResidentDownloads(queue,sessions,true,4,readToken,64,out)==Ok&&out.count==1);
    assert(requestResidentDownloadAction(queue,sessions,true,4,readToken,64,item.id,PauseDownload)==Unauthorized);
    assert(requestResidentDownloadAction(queue,sessions,true,4,controlToken,64,item.id,PauseDownload)==Unauthorized);
    assert(requestResidentDownloadAction(queue,sessions,false,4,downloadToken,64,item.id,PauseDownload)==Unauthorized);
    char unknown[33]={};std::memset(unknown,'b',32);
    assert(requestResidentDownloadAction(queue,sessions,true,4,downloadToken,64,unknown,PauseDownload)==Invalid);
    assert(requestResidentDownloadAction(queue,sessions,true,4,downloadToken,64,item.id,ResumeDownload)==Invalid);
    assert(requestResidentDownloadAction(queue,sessions,true,4,downloadToken,64,item.id,PauseDownload)==Ok);
    assert(queue.snapshot().rows[0].state==Queued&&backend.io==0);
    queue.tick(ActivityGame,true,true,true);
    assert(queue.snapshot().rows[0].state==Paused&&backend.io==0);
    assert(sessions.revoke(true,downloadToken,64));
    assert(requestResidentDownloadAction(queue,sessions,true,5,downloadToken,64,item.id,ResumeDownload)==Unauthorized);
    assert(readResidentDownloads(queue,sessions,true,3601,readToken,64,out)==Unauthorized&&out.count==0);
    assert(backend.io==0);
}
