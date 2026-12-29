#include "../core/native_host/resident_local_backend.h"
#include <cassert>
#include <cstdlib>
#include <dirent.h>
#include <string>
#include <vector>

using namespace nexus;
struct Fixture {
    std::string root,source,stage;
    Fixture(){
        char path[]="/tmp/nexus-local-XXXXXX";
        char* tmp=::mkdtemp(path);assert(tmp);root=tmp;source=root+"/source";stage=root+"/stage";
        assert(::mkdir(source.c_str(),0700)==0&&::mkdir(stage.c_str(),0700)==0);
    }
    static void clear(const std::string& path){
        DIR* d=::opendir(path.c_str());assert(d);struct dirent* e;
        while((e=::readdir(d))!=0)
            if(std::strcmp(e->d_name,".")&&std::strcmp(e->d_name,".."))
                assert(::unlink((path+"/"+e->d_name).c_str())==0);
        ::closedir(d);assert(::rmdir(path.c_str())==0);
    }
    ~Fixture(){clear(source);clear(stage);assert(::rmdir(root.c_str())==0);}
    static void put(const std::string& path,const std::vector<unsigned char>& bytes){
        int fd=::open(path.c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0);
        assert(::write(fd,&bytes[0],bytes.size())==static_cast<ssize_t>(bytes.size()));assert(::close(fd)==0);
    }
    static std::vector<unsigned char> get(const std::string& path){
        int fd=::open(path.c_str(),O_RDONLY);assert(fd>=0);
        struct stat info;assert(::fstat(fd,&info)==0);
        std::vector<unsigned char> bytes(static_cast<size_t>(info.st_size));
        assert(!bytes.empty());assert(::read(fd,&bytes[0],bytes.size())==static_cast<ssize_t>(bytes.size()));
        ::close(fd);return bytes;
    }
    std::string input(const AuthorizedDownload& a){return source+"/"+a.id+".src";}
    std::string partial(const AuthorizedDownload& a){return stage+"/"+a.id+"."+a.sha256+".part";}
    std::string output(const AuthorizedDownload& a){return stage+"/"+a.id+".bin";}
};
static AuthorizedDownload item(char ident,const std::vector<unsigned char>& bytes){
    AuthorizedDownload a={};std::memset(a.id,ident,32);std::strcpy(a.title,"Authorized local fixture");a.size=bytes.size();
    unsigned char digest[EVP_MAX_MD_SIZE];unsigned int n=0;
    assert(EVP_Digest(&bytes[0],bytes.size(),digest,&n,EVP_sha256(),0)==1&&n==32);
    const char digits[]="0123456789abcdef";
    for(unsigned int i=0;i<32;++i){a.sha256[i*2]=digits[digest[i]>>4];a.sha256[i*2+1]=digits[digest[i]&15];}
    return a;
}
static DownloadRow row(const ResidentDownloads& queue){DownloadSnapshot snapshot=queue.snapshot();assert(snapshot.count==1);return snapshot.rows[0];}

static void resume_and_publish(){
    Fixture f;std::vector<unsigned char> bytes(150000);
    for(unsigned int i=0;i<bytes.size();++i)bytes[i]=static_cast<unsigned char>(i%251);
    AuthorizedDownload a=item('a',bytes);Fixture::put(f.input(a),bytes);
    {
        ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.ready());
        ResidentDownloads queue(backend);assert(!queue.enqueue(a));assert(backend.registerApproved(a));
        AuthorizedDownload forged=a;forged.sha256[0]=forged.sha256[0]=='a'?'b':'a';assert(!queue.enqueue(forged));
        assert(queue.enqueue(a));queue.tick(ActivityGame,true,true,true);
        assert(row(queue).state==Transferring&&Fixture::get(f.partial(a)).size()==16384);
        assert(::access(f.output(a).c_str(),F_OK)!=0);
    }
    {
        ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.registerApproved(a));
        ResidentDownloads queue(backend);assert(queue.enqueue(a));assert(row(queue).state==Paused&&row(queue).progress==10);
        queue.tick(ActivityDashboard,true,true,true);assert(Fixture::get(f.partial(a)).size()==16384);
        assert(queue.postById(a.id,ResumeDownload));queue.tick(ActivityDashboard,true,true,true);
        for(unsigned int i=0;i<20&&row(queue).state!=Verifying;++i)queue.tick(ActivityGame,true,true,true);
        assert(row(queue).state==Verifying&&row(queue).progress==99);
        queue.tick(ActivityGame,true,true,true);assert(::access(f.output(a).c_str(),F_OK)!=0);
        for(unsigned int i=0;i<8&&row(queue).state!=Completed;++i)queue.tick(ActivityDashboard,true,true,true);
        assert(row(queue).state==Completed&&row(queue).progress==100);
        assert(Fixture::get(f.output(a))==bytes);assert(::access(f.partial(a).c_str(),F_OK)!=0);
        assert(!backend.discard(a));assert(!backend.registerApproved(a));
    }
    ResidentLocalBackend again(f.source.c_str(),f.stage.c_str());assert(!again.registerApproved(a));
}
static void rejects_mismatch_and_no_overwrite(){
    Fixture f;std::vector<unsigned char> bytes(50000,42),different(50000,11);
    AuthorizedDownload a=item('b',bytes);Fixture::put(f.input(a),different);
    ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.registerApproved(a));ResidentDownloads q(backend);
    assert(q.enqueue(a));q.tick(ActivityDashboard,true,true,true);q.tick(ActivityDashboard,true,true,true);
    assert(row(q).state==Failed&&::access(f.output(a).c_str(),F_OK)!=0);
    assert(backend.discard(a)&&::access(f.partial(a).c_str(),F_OK)!=0);

    AuthorizedDownload b=item('c',bytes);Fixture::put(f.input(b),bytes);
    assert(backend.registerApproved(b));ResidentDownloads other(backend);
    assert(other.enqueue(b));other.tick(ActivityDashboard,true,true,true);other.tick(ActivityDashboard,true,true,true);
    assert(row(other).state==Verifying);
    Fixture::put(f.output(b),different);
    other.tick(ActivityDashboard,true,true,true);
    assert(row(other).state==Failed&&Fixture::get(f.output(b))==different);
}
static void symlink_cancel_and_full_recovery(){
    Fixture f;std::vector<unsigned char> bytes(70000,17);
    AuthorizedDownload a=item('d',bytes);Fixture::put(f.input(a),bytes);
    assert(::symlink(f.input(a).c_str(),f.partial(a).c_str())==0);
    {
        ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.registerApproved(a));
        ResidentDownloads q(backend);assert(!q.enqueue(a));assert(Fixture::get(f.input(a))==bytes);
    }
    assert(::unlink(f.partial(a).c_str())==0);
    Fixture::put(f.partial(a),bytes);
    {
        ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.registerApproved(a));
        ResidentDownloads q(backend);assert(q.enqueue(a)&&row(q).state==Verifying);
        for(unsigned int i=0;i<5&&row(q).state!=Completed;++i)q.tick(ActivityDashboard,true,true,true);
        assert(row(q).state==Completed&&Fixture::get(f.output(a))==bytes);
    }
    AuthorizedDownload b=item('e',bytes);Fixture::put(f.input(b),bytes);
    ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.registerApproved(b));ResidentDownloads q(backend);
    assert(q.enqueue(b));q.tick(ActivityGame,true,true,true);assert(q.postById(b.id,CancelDownload));
    q.tick(ActivityGame,true,true,true);assert(row(q).state==Cancelling&&::access(f.partial(b).c_str(),F_OK)==0);
    q.tick(ActivityDashboard,true,true,true);assert(row(q).state==Cancelled&&::access(f.partial(b).c_str(),F_OK)!=0);
    assert(Fixture::get(f.input(b))==bytes);
    // Unknown source symlinks and nonprivate destination roots are refused.
    AuthorizedDownload c=item('f',bytes);assert(::symlink(f.input(b).c_str(),f.input(c).c_str())==0);
    assert(!backend.registerApproved(c));assert(::chmod(f.stage.c_str(),0755)==0);
    ResidentLocalBackend insecure(f.source.c_str(),f.stage.c_str());assert(!insecure.ready());
    assert(::chmod(f.stage.c_str(),0700)==0);
}
static void detects_stage_replacement(){
    Fixture f;std::vector<unsigned char> bytes(500,12),changed(500,15);
    AuthorizedDownload a=item('a',bytes);Fixture::put(f.input(a),bytes);
    ResidentLocalBackend backend(f.source.c_str(),f.stage.c_str());assert(backend.registerApproved(a));
    ResidentDownloads q(backend);assert(q.enqueue(a));
    q.tick(ActivityDashboard,true,true,true);q.tick(ActivityDashboard,true,true,true);
    assert(row(q).state==Verifying);
    // A same-length replacement after successful verification must never publish.
    assert(::unlink(f.partial(a).c_str())==0);Fixture::put(f.partial(a),changed);
    q.tick(ActivityDashboard,true,true,true);
    assert(row(q).state==Failed&&::access(f.output(a).c_str(),F_OK)!=0);
    assert(Fixture::get(f.partial(a))==changed);
}
int main(){detects_stage_replacement();resume_and_publish();rejects_mismatch_and_no_overwrite();symlink_cancel_and_full_recovery();}
