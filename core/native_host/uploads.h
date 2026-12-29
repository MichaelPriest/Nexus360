#ifndef NEXUS_UPLOADS_H
#define NEXUS_UPLOADS_H
#include "downloads.h"
#include <vector>
namespace nexus_uploads {
enum { ChunkBytes=1536, MaxBytes=1024*1024, MaxCompleted=8, IdleSeconds=60, TotalSeconds=600 };
inline int nibble(char c){return c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:-1;}
inline bool digest(const std::string& s){
    if(s.size()!=64)return false;
    for(size_t i=0;i<s.size();++i)if(nibble(s[i])<0)return false;
    return true;
}
inline bool manifest(const std::string& value,std::string& hash,unsigned& size){
    if(value.size()<66||value[64]!='-')return false;
    hash=value.substr(0,64);
    return digest(hash)&&nexus_downloads::decimal(value.substr(65),MaxBytes,size);
}
inline bool decode(const std::string& value,std::vector<unsigned char>& bytes){
    if(value.empty()||value.size()%2||value.size()>2*ChunkBytes)return false;
    bytes.clear();
    for(size_t i=0;i<value.size();i+=2){
        const int a=nibble(value[i]),b=nibble(value[i+1]);
        if(a<0||b<0)return false;
        bytes.push_back(static_cast<unsigned char>((a<<4)|b));
    }
    return true;
}
struct Inbox {
    virtual ~Inbox(){}
    virtual bool available()const=0;
    virtual int start(const std::string& owner,unsigned long now,const std::string& hash,unsigned size)=0;
    virtual int append(const std::string& owner,unsigned long now,unsigned offset,const std::vector<unsigned char>& bytes)=0;
    virtual int finish(const std::string& owner,unsigned long now,std::string& hash)=0;
    virtual int abort(const std::string& owner)=0;
};
}
#endif
