#ifndef NEXUS_DOWNLOADS_POSIX_H
#define NEXUS_DOWNLOADS_POSIX_H
#include "downloads.h"
#include "catalog.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <openssl/evp.h>
#include <algorithm>
#include <cerrno>
namespace nexus_downloads {
class PosixOffers : public Source {
    struct File {Offer offer;int fd;struct stat original;};
    std::vector<File> files_;
    PosixOffers(const PosixOffers&);
    PosixOffers& operator=(const PosixOffers&);
    static bool same(const struct stat& a,const struct stat& b){
        return S_ISREG(b.st_mode)&&b.st_nlink==1&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_size==b.st_size&&
            a.st_mtim.tv_sec==b.st_mtim.tv_sec&&a.st_mtim.tv_nsec==b.st_mtim.tv_nsec&&
            a.st_ctim.tv_sec==b.st_ctim.tv_sec&&a.st_ctim.tv_nsec==b.st_ctim.tv_nsec;
    }
    static bool stable(const File& f){
        struct stat current;return fstat(f.fd,&current)==0&&same(f.original,current);
    }
    static bool readAt(int fd,unsigned offset,unsigned char* data,unsigned count){
        unsigned done=0;
        while(done<count){
            const ssize_t n=pread(fd,data+done,count-done,offset+done);
            if(n<0&&errno==EINTR)continue;
            if(n<=0)return false;
            done+=static_cast<unsigned>(n);
        }
        return true;
    }
    static bool digest(File& f){
        EVP_MD_CTX* ctx=EVP_MD_CTX_new();if(!ctx)return false;
        bool ok=EVP_DigestInit_ex(ctx,EVP_sha256(),0)==1;
        unsigned char buf[ChunkBytes],hash[EVP_MAX_MD_SIZE];unsigned len=0;
        unsigned pos=0;
        while(ok&&pos<f.offer.bytes){
            unsigned count=std::min(static_cast<unsigned>(ChunkBytes),f.offer.bytes-pos);
            ok=readAt(f.fd,pos,buf,count)&&EVP_DigestUpdate(ctx,buf,count)==1;pos+=count;
        }
        ok=ok&&EVP_DigestFinal_ex(ctx,hash,&len)==1&&len==32&&stable(f);
        EVP_MD_CTX_free(ctx);
        if(ok)f.offer.sha256=hex(hash,len);
        return ok;
    }
public:
    PosixOffers(){}
    ~PosixOffers(){for(size_t i=0;i<files_.size();++i)close(files_[i].fd);}
    // Operator chooses each file explicitly, not a directory and never an RPC path.
    bool addLocal(const char* path){
        if(!path||!*path||files_.size()>=MaxOffers)return false;
        std::string name(path);size_t slash=name.find_last_of('/');
        if(slash!=std::string::npos)name=name.substr(slash+1);
        if(!nexus_catalog::utf8Name(name)||name[0]=='.'||name.find('\\')!=std::string::npos)return false;
        File f;f.fd=open(path,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        if(f.fd<0)return false;
        if(fstat(f.fd,&f.original)!=0||!S_ISREG(f.original.st_mode)||f.original.st_nlink!=1||
           f.original.st_size<0||f.original.st_size>MaxFileBytes){close(f.fd);return false;}
        f.offer.id=static_cast<unsigned>(files_.size()+1);f.offer.name=name;
        f.offer.bytes=static_cast<unsigned>(f.original.st_size);
        for(size_t i=0;i<files_.size();++i)if(files_[i].offer.name==name){close(f.fd);return false;}
        if(!digest(f)){close(f.fd);return false;}
        files_.push_back(f);return true;
    }
    bool available()const{return !files_.empty();}
    std::string index()const{
        std::ostringstream out;out<<"{\"source\":\"local_offers\",\"hardware_verified\":false,\"items\":[";
        bool first=true;
        for(size_t i=0;i<files_.size();++i){
            const File& f=files_[i];if(!stable(f))continue;
            if(!first)out<<',';
            first=false;
            out<<"{\"id\":"<<f.offer.id<<",\"name\":"<<nexus_catalog::quote(f.offer.name)<<",\"size_bytes\":"<<f.offer.bytes<<",\"sha256\":\""<<f.offer.sha256<<"\"}";
        }
        out<<"]}";return out.str();
    }
    int chunk(unsigned id,unsigned offset,std::string& result)const{
        if(!id||id>files_.size())return 404;
        const File& f=files_[id-1];
        if(!stable(f))return 409;
        if(offset>=f.offer.bytes||offset%ChunkBytes)return 416;
        const unsigned count=std::min(static_cast<unsigned>(ChunkBytes),f.offer.bytes-offset);
        std::vector<unsigned char> data(count);
        if(!readAt(f.fd,offset,&data[0],count))return 503;
        if(!stable(f))return 409;
        std::ostringstream out;out<<"{\"id\":"<<id<<",\"offset\":"<<offset<<",\"data_hex\":\""<<hex(&data[0],count)<<"\"}";
        result=out.str();return 200;
    }
};
}
#endif
