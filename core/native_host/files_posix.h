#ifndef NEXUS_FILES_POSIX_H
#define NEXUS_FILES_POSIX_H
#include "files.h"
#include <fcntl.h>
#include <dirent.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cerrno>
namespace nexus_files {
// Host-only adapter. Retain authorized directory descriptor; no symlink traversal.
class PosixShare : public Source {
    int root_;
    PosixShare(const PosixShare&);
    PosixShare& operator=(const PosixShare&);
public:
    PosixShare():root_(-1){}
    ~PosixShare(){if(root_>=0)close(root_);}
    bool openLocal(const char* path){
        if(root_>=0||!path||!*path)return false;
        std::string local(path);
        while(local.size()>1&&local[local.size()-1]=='/')local.erase(local.size()-1);
        root_=open(local.c_str(),O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(root_<0)return false;
        struct stat selected,systemRoot;
        if(fstat(root_,&selected)!=0||stat("/",&systemRoot)!=0||
           (selected.st_dev==systemRoot.st_dev&&selected.st_ino==systemRoot.st_ino)){
            close(root_);root_=-1;return false;
        }
        return true;
    }
    bool available()const{return root_>=0;}
    bool list(Listing& out)const{
        if(!available())return false;
        // Independent directory cursor on every request. Never open contents.
        const int fd=openat(root_,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(fd<0)return false;
        DIR* dir=fdopendir(fd);if(!dir){close(fd);return false;}
        Listing next;bool ok=true;unsigned examined=0;
        for(;;){
            errno=0;struct dirent* entry=readdir(dir);
            if(!entry){if(errno)ok=false;break;}
            if(++examined>Listing::MaxExamined){next.truncated=true;break;}
            const std::string name=entry->d_name;
            if(!visibleName(name))continue;
            struct stat st;
            if(fstatat(fd,name.c_str(),&st,AT_SYMLINK_NOFOLLOW)!=0)continue;
            const bool directory=S_ISDIR(st.st_mode);
            if(!directory&&(!S_ISREG(st.st_mode)||st.st_nlink!=1||st.st_size<0))continue;
            if(next.items.size()>=Listing::MaxEntries){next.truncated=true;break;}
            next.items.push_back(Entry(name,directory,directory?0:static_cast<uint64_t>(st.st_size)));
        }
        if(closedir(dir)!=0)ok=false;
        if(!ok)return false;
        std::sort(next.items.begin(),next.items.end(),less);
        out=next;return true;
    }
};
}
#endif
