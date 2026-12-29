#ifndef NEXUS_RESIDENT_LOCAL_BACKEND_H
#define NEXUS_RESIDENT_LOCAL_BACKEND_H
// POSIX laboratory only: authorized local files, no HTTP, XDK or console.
#include "../guide/resident_downloads.h"
#include <openssl/evp.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>

namespace nexus {
class ResidentLocalBackend : public DownloadBackend {
    enum { Capacity=8, MaxBlock=65536 };
    struct Slot {
        AuthorizedDownload item;
        int source, stage;
        EVP_MD_CTX* hash;
        uint64_t checked;
        bool verified, closed;
        struct stat stamp;
        Slot():source(-1),stage(-1),hash(0),checked(0),verified(false),closed(false){}
        ~Slot(){if(source>=0)::close(source);if(stage>=0)::close(stage);if(hash)EVP_MD_CTX_free(hash);}
    };
    Slot slots_[Capacity];
    unsigned int count_;
    int sourceRoot_, privateRoot_;
    ResidentLocalBackend(const ResidentLocalBackend&);
    ResidentLocalBackend& operator=(const ResidentLocalBackend&);

    static bool hex(const char* p,unsigned int n){
        if(p[n])return false;
        for(unsigned int i=0;i<n;++i)if(!((p[i]>='0'&&p[i]<='9')||(p[i]>='a'&&p[i]<='f')))return false;
        return true;
    }
    static bool valid(const AuthorizedDownload& item){
        return hex(item.id,32)&&hex(item.sha256,64)&&item.title[0]&&!item.title[96]&&
            item.size>0&&item.size<=(static_cast<uint64_t>(1)<<40);
    }
    static bool same(const AuthorizedDownload& a,const AuthorizedDownload& b){
        return valid(b)&&!std::strcmp(a.id,b.id)&&!std::strcmp(a.sha256,b.sha256)&&
            !std::strcmp(a.title,b.title)&&a.size==b.size;
    }
    static void sourceName(const AuthorizedDownload& item,char (&out)[40]){
        std::snprintf(out,sizeof(out),"%s.src",item.id);
    }
    static void stageName(const AuthorizedDownload& item,char (&out)[104]){
        std::snprintf(out,sizeof(out),"%s.%s.part",item.id,item.sha256);
    }
    static void finalName(const AuthorizedDownload& item,char (&out)[40]){
        std::snprintf(out,sizeof(out),"%s.bin",item.id);
    }
    static bool regular(int fd,struct stat& info){
        return fd>=0&&::fstat(fd,&info)==0&&S_ISREG(info.st_mode)&&info.st_size>=0;
    }
    static bool privateFile(int fd,struct stat& info){
        return regular(fd,info)&&info.st_uid==::geteuid()&&(info.st_mode&077)==0&&info.st_nlink==1;
    }
    static bool inodeSame(const struct stat& a,const struct stat& b){
        return a.st_dev==b.st_dev&&a.st_ino==b.st_ino;
    }
    static bool unchanged(const struct stat& a,const struct stat& b){
        return inodeSame(a,b)&&a.st_size==b.st_size&&a.st_mtim.tv_sec==b.st_mtim.tv_sec&&
            a.st_mtim.tv_nsec==b.st_mtim.tv_nsec&&a.st_ctim.tv_sec==b.st_ctim.tv_sec&&
            a.st_ctim.tv_nsec==b.st_ctim.tv_nsec;
    }
    bool pathMatches(const Slot& slot,const struct stat& info) const{
        char name[104];stageName(slot.item,name);struct stat path;
        return ::fstatat(privateRoot_,name,&path,AT_SYMLINK_NOFOLLOW)==0&&
            S_ISREG(path.st_mode)&&inodeSame(path,info);
    }
    bool finalAbsent(const AuthorizedDownload& item) const{
        char name[40];finalName(item,name);struct stat info;
        return ::fstatat(privateRoot_,name,&info,AT_SYMLINK_NOFOLLOW)!=0&&errno==ENOENT;
    }
    Slot* find(const AuthorizedDownload& item){
        if(!valid(item))return 0;
        for(unsigned int i=0;i<count_;++i)if(same(slots_[i].item,item))return &slots_[i];
        return 0;
    }
    // Existing staging is opened without following symlinks. No creation on
    // recovery; a new stage is created only at an actual transfer step.
    bool openStage(Slot& slot,bool create){
        if(slot.stage>=0)return true;
        char name[104];stageName(slot.item,name);
        int fd=::openat(privateRoot_,name,O_RDWR|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        if(fd<0&&errno==ENOENT&&create)
            fd=::openat(privateRoot_,name,O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        if(fd<0)return false;
        struct stat info;
        if(!privateFile(fd,info)||static_cast<uint64_t>(info.st_size)>slot.item.size){
            ::close(fd);errno=EINVAL;return false;
        }
        slot.stage=fd;return true;
    }
    static bool readFull(int fd,void* data,unsigned int size,uint64_t offset){
        unsigned char* p=static_cast<unsigned char*>(data);unsigned int done=0;
        while(done<size){
            ssize_t n=::pread(fd,p+done,size-done,static_cast<off_t>(offset+done));
            if(n<0&&errno==EINTR)continue;
            if(n<=0)return false;
            done+=static_cast<unsigned int>(n);
        }
        return true;
    }
    static bool writeFull(int fd,const void* data,unsigned int size,uint64_t offset){
        const unsigned char* p=static_cast<const unsigned char*>(data);unsigned int done=0;
        while(done<size){
            ssize_t n=::pwrite(fd,p+done,size-done,static_cast<off_t>(offset+done));
            if(n<0&&errno==EINTR)continue;
            if(n<=0)return false;
            done+=static_cast<unsigned int>(n);
        }
        return true;
    }
    static void clearHash(Slot& slot){
        if(slot.hash)EVP_MD_CTX_free(slot.hash);
        slot.hash=0;slot.checked=0;slot.verified=false;
    }
public:
    ResidentLocalBackend(const char* sourceRoot,const char* privateRoot):count_(0),sourceRoot_(-1),privateRoot_(-1){
        if(!sourceRoot||!privateRoot||sizeof(off_t)<8)return;
        sourceRoot_=::open(sourceRoot,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        privateRoot_=::open(privateRoot,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        struct stat a,b;
        if(sourceRoot_<0||privateRoot_<0||::fstat(sourceRoot_,&a)!=0||::fstat(privateRoot_,&b)!=0||
            inodeSame(a,b)||b.st_uid!=::geteuid()||(b.st_mode&077)!=0){
            if(sourceRoot_>=0)::close(sourceRoot_);
            if(privateRoot_>=0)::close(privateRoot_);
            sourceRoot_=privateRoot_=-1;
        }
    }
    ~ResidentLocalBackend(){if(sourceRoot_>=0)::close(sourceRoot_);if(privateRoot_>=0)::close(privateRoot_);}
    bool ready()const{return sourceRoot_>=0&&privateRoot_>=0;}
    // Called only by the local operator's manifest loader, never an RPC.
    // Bind ID -> exact source file (ID.src) and trusted size/hash.
    bool registerApproved(const AuthorizedDownload& item){
        if(!ready()||count_==Capacity||!valid(item)||!finalAbsent(item))return false;
        for(unsigned int i=0;i<count_;++i)if(!std::strcmp(slots_[i].item.id,item.id))return false;
        char name[40];sourceName(item,name);
        int fd=::openat(sourceRoot_,name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        struct stat info;
        if(!regular(fd,info)||static_cast<uint64_t>(info.st_size)!=item.size){
            if(fd>=0)::close(fd);
            return false;
        }
        Slot& slot=slots_[count_++];slot.item=item;slot.source=fd;return true;
    }
    bool authorized(const AuthorizedDownload& item){
        Slot* slot=find(item);return slot&&!slot->closed&&finalAbsent(item);
    }
    bool recoverOffset(const AuthorizedDownload& item,uint64_t& offset){
        offset=0;Slot* slot=find(item);
        if(!slot||slot->closed||!finalAbsent(item))return false;
        if(!openStage(*slot,false))return errno==ENOENT;
        struct stat info;
        if(!privateFile(slot->stage,info)||!pathMatches(*slot,info)||
            static_cast<uint64_t>(info.st_size)>item.size)return false;
        offset=static_cast<uint64_t>(info.st_size);return true;
    }
    TransferStep transfer(const AuthorizedDownload& item,uint64_t offset,unsigned int budget){
        Slot* slot=find(item);
        if(!slot||slot->closed||slot->verified||slot->hash||budget==0||budget>MaxBlock||
            offset>item.size||budget>item.size-offset||!finalAbsent(item))return TransferStep(TransferFailure);
        if(!openStage(*slot,true))return TransferStep(TransferFailure);
        struct stat info,sourceInfo;
        if(!privateFile(slot->stage,info)||!pathMatches(*slot,info)||
            static_cast<uint64_t>(info.st_size)!=offset||!regular(slot->source,sourceInfo)||
            static_cast<uint64_t>(sourceInfo.st_size)!=item.size)return TransferStep(TransferFailure);
        unsigned char buffer[MaxBlock];
        if(!readFull(slot->source,buffer,budget,offset))return TransferStep(TransferFailure);
        if(!writeFull(slot->stage,buffer,budget,offset)||::fdatasync(slot->stage)!=0||::fsync(privateRoot_)!=0){
            // Never acknowledge partial writes. If rollback itself fails the
            // next run still must verify the entire payload before publication.
            (void)::ftruncate(slot->stage,static_cast<off_t>(offset));(void)::fdatasync(slot->stage);
            return TransferStep(TransferFailure);
        }
        return TransferStep(TransferProgress,budget);
    }
    VerificationOutcome verify(const AuthorizedDownload& item,unsigned int budget){
        Slot* slot=find(item);
        if(!slot||slot->closed||budget==0||budget>MaxBlock||!openStage(*slot,false))return VerificationFailed;
        struct stat info;
        if(!privateFile(slot->stage,info)||!pathMatches(*slot,info)||
            static_cast<uint64_t>(info.st_size)!=item.size)return VerificationFailed;
        if(slot->verified)return unchanged(info,slot->stamp)?VerificationPassed:VerificationFailed;
        if(!slot->hash){
            slot->stamp=info;slot->hash=EVP_MD_CTX_new();slot->checked=0;
            if(!slot->hash||EVP_DigestInit_ex(slot->hash,EVP_sha256(),0)!=1){clearHash(*slot);return VerificationFailed;}
        }
        if(!unchanged(info,slot->stamp)){clearHash(*slot);return VerificationFailed;}
        unsigned char buffer[MaxBlock];
        uint64_t left=item.size-slot->checked;
        unsigned int n=left<budget?static_cast<unsigned int>(left):budget;
        if(!readFull(slot->stage,buffer,n,slot->checked)||EVP_DigestUpdate(slot->hash,buffer,n)!=1){
            clearHash(*slot);return VerificationFailed;
        }
        slot->checked+=n;
        if(!privateFile(slot->stage,info)||!unchanged(info,slot->stamp)){clearHash(*slot);return VerificationFailed;}
        if(slot->checked<item.size)return VerificationMore;
        unsigned char digest[EVP_MAX_MD_SIZE];unsigned int size=0;
        bool ok=EVP_DigestFinal_ex(slot->hash,digest,&size)==1&&size==32;
        char actual[65];const char digits[]="0123456789abcdef";
        if(ok){for(unsigned int i=0;i<32;++i){actual[i*2]=digits[digest[i]>>4];actual[i*2+1]=digits[digest[i]&15];}actual[64]=0;ok=std::strcmp(actual,item.sha256)==0;}
        clearHash(*slot);slot->verified=ok;
        return ok?VerificationPassed:VerificationFailed;
    }
    bool publish(const AuthorizedDownload& item){
        Slot* slot=find(item);struct stat info;
        if(!slot||slot->closed||!slot->verified||!privateFile(slot->stage,info)||
            !unchanged(info,slot->stamp)||!pathMatches(*slot,info)||!finalAbsent(item))return false;
        char part[104],dest[40];stageName(item,part);finalName(item,dest);
        // Same directory hard-link publication is atomic and never overwrites.
        // After a failure past link, leave verified output intact for audit.
        if(::linkat(privateRoot_,part,privateRoot_,dest,0)!=0)return false;
        slot->closed=true;
        if(::fsync(privateRoot_)!=0)return false;
        if(::unlinkat(privateRoot_,part,0)!=0)return false;
        return ::fsync(privateRoot_)==0;
    }
    bool discard(const AuthorizedDownload& item){
        Slot* slot=find(item);struct stat info;
        if(!slot||slot->closed||!finalAbsent(item))return false;
        if(!openStage(*slot,false)){
            if(errno!=ENOENT)return false;
            slot->closed=true;return true;
        }
        if(!privateFile(slot->stage,info)||!pathMatches(*slot,info))return false;
        char part[104];stageName(item,part);
        if(::unlinkat(privateRoot_,part,0)!=0)return false;
        slot->closed=true;clearHash(*slot);
        return ::fsync(privateRoot_)==0;
    }
};
}
#endif
