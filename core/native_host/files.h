#ifndef NEXUS_FILES_H
#define NEXUS_FILES_H
#include "catalog.h"
#include <algorithm>
#include <stdint.h>
namespace nexus_files {
struct Entry {
    std::string name;
    bool directory;
    uint64_t bytes;
    Entry(const std::string& n,bool d,uint64_t b):name(n),directory(d),bytes(b){}
};
inline bool visibleName(const std::string& name){
    return nexus_catalog::utf8Name(name)&&name[0]!='.'&&name.find('/')==std::string::npos&&name.find('\\')==std::string::npos;
}
inline bool less(const Entry& a,const Entry& b){
    if(a.directory!=b.directory)return a.directory;
    return a.name<b.name;
}
struct Listing {
    enum { MaxEntries=128, MaxExamined=512 };
    std::vector<Entry> items;
    bool truncated;
    Listing():truncated(false){}
    std::string render()const{
        std::ostringstream out;
        out<<"{\"source\":\"local_share\",\"hardware_verified\":false,\"truncated\":"<<(truncated?"true":"false")<<",\"items\":[";
        for(size_t i=0;i<items.size();++i){
            if(i)out<<',';
            const Entry& e=items[i];
            out<<"{\"name\":"<<nexus_catalog::quote(e.name)<<",\"kind\":\""<<(e.directory?"directory":"file")<<"\",\"size_bytes\":";
            if(e.directory)out<<"null";else out<<e.bytes;
            out<<'}';
        }
        out<<"]}";return out.str();
    }
};
// Only called after verified TLS and authentication. No path or filename from RPC.
struct Source {
    virtual ~Source(){}
    virtual bool available()const=0;
    virtual bool list(Listing& out)const=0;
};
}
#endif
