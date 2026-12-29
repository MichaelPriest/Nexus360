#ifndef NEXUS_UPLOADS_POSIX_H
#define NEXUS_UPLOADS_POSIX_H
#include "uploads.h"
#include "../../xbox360/plugin/session.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cerrno>
#include <openssl/evp.h>
#include <openssl/rand.h>
namespace nexus_uploads {
// Linux-only. Private, operator-selected inbox. No remote filenames, execution or overwrite.
class PosixInbox:public Inbox {
    int root_,fd_;
    EVP_MD_CTX* digest_;
    std::string stage_,hash_,owner_;
    unsigned expected_,received_,completed_;
    unsigned long opened_,last_;
    PosixInbox(const PosixInbox&);PosixInbox& operator=(const PosixInbox&);
    bool owns(const std::string& owner)const{
        return fd_>=0&&owner.size()==owner_.size()&&nexus::equalFixed(
            reinterpret_cast<const unsigned char*>(owner.data()),
            reinterpret_cast<const unsigned char*>(owner_.data()),static_cast<unsigned>(owner.size()));
    }
    void clear(){
        if(fd_>=0){close(fd_);fd_=-1;}
        if(!stage_.empty()){unlinkat(root_,stage_.c_str(),0);stage_.clear();}
        if(digest_){EVP_MD_CTX_free(digest_);digest_=0;}
        if(!owner_.empty())nexus::wipe(&owner_[0],owner_.size());
        owner_.clear();hash_.clear();expected_=received_=0;
    }
public:
    PosixInbox():root_(-1),fd_(-1),digest_(0),expected_(0),received_(0),completed_(0),opened_(0),last_(0){}
    ~PosixInbox(){clear();if(root_>=0)close(root_);}
    bool openLocal(const char* path){
        if(root_>=0||!path||!*path)return false;
        std::string local(path);while(local.size()>1&&local[local.size()-1]=='/')local.erase(local.size()-1);
        root_=open(local.c_str(),O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(root_<0)return false;
        struct stat st,systemRoot;
        if(fstat(root_,&st)!=0||stat("/",&systemRoot)!=0||st.st_uid!=geteuid()||(st.st_mode&0077)||
           (st.st_dev==systemRoot.st_dev&&st.st_ino==systemRoot.st_ino)){
            close(root_);root_=-1;return false;
        }
        return true;
    }
    bool available()const{return root_>=0&&completed_<MaxCompleted;}
    void expire(unsigned long now){
        if(fd_>=0&&(now<last_||now<opened_||now-last_>=IdleSeconds||now-opened_>=TotalSeconds))clear();
    }
    int start(const std::string& owner,unsigned long now,const std::string& hash,unsigned size){
        expire(now);
        if(!available())return 503;
        if(fd_>=0)return 409;
        if(!digest(hash)||size>MaxBytes||owner.size()!=64)return 400;
        const std::string finalName=hash+".bin";
        struct stat existing;
        if(fstatat(root_,finalName.c_str(),&existing,AT_SYMLINK_NOFOLLOW)==0)return 409;
        if(errno!=ENOENT)return 503;
        unsigned char nonce[16];
        if(RAND_bytes(nonce,sizeof(nonce))!=1)return 503;
        std::string stage=".nexus-upload-"+nexus_downloads::hex(nonce,sizeof(nonce));
        fd_=openat(root_,stage.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        if(fd_<0)return 503;
        stage_=stage;digest_=EVP_MD_CTX_new();
        if(!digest_||EVP_DigestInit_ex(digest_,EVP_sha256(),0)!=1){clear();return 503;}
        owner_=owner;hash_=hash;expected_=size;received_=0;last_=opened_=now;
        return 200;
    }
    int append(const std::string& owner,unsigned long now,unsigned offset,const std::vector<unsigned char>& bytes){
        expire(now);
        if(!owns(owner))return 409;
        if(offset!=received_||offset>=expected_)return 416;
        const unsigned remaining=expected_-received_;
        const unsigned count=remaining<ChunkBytes?remaining:static_cast<unsigned>(ChunkBytes);
        if(bytes.size()!=count)return 400;
        size_t done=0;
        while(done<bytes.size()){
            const ssize_t n=write(fd_,&bytes[done],bytes.size()-done);
            if(n<0&&errno==EINTR)continue;
            if(n<=0){clear();return 503;}
            done+=static_cast<size_t>(n);
        }
        if(EVP_DigestUpdate(digest_,&bytes[0],bytes.size())!=1){clear();return 503;}
        received_+=count;last_=now;return 200;
    }
    int finish(const std::string& owner,unsigned long now,std::string& hash){
        expire(now);if(!owns(owner))return 409;
        if(received_!=expected_)return 409;
        unsigned char bytes[EVP_MAX_MD_SIZE];unsigned len=0;
        if(EVP_DigestFinal_ex(digest_,bytes,&len)!=1||len!=32){clear();return 503;}
        if(nexus_downloads::hex(bytes,len)!=hash_){clear();return 422;}
        if(fsync(fd_)!=0){clear();return 503;}
        const std::string finalName=hash_+".bin";
        // Atomic publication without overwriting even if a local file appeared since start.
        if(linkat(root_,stage_.c_str(),root_,finalName.c_str(),0)!=0){
            const int err=errno;clear();return err==EEXIST?409:503;
        }
        hash=hash_;++completed_;clear();return 200;
    }
    int abort(const std::string& owner){
        if(!owns(owner))return 409;
        clear();return 200;
    }
};
}
#endif
