#ifndef NEXUS_DOWNLOADS_H
#define NEXUS_DOWNLOADS_H
#include <string>
#include <sstream>
#include <vector>
namespace nexus_downloads {
enum { ChunkBytes=32768, MaxFileBytes=32*1024*1024, MaxOffers=8 };
struct Offer {
    unsigned id,bytes;
    std::string name,sha256;
};
inline bool decimal(const std::string& text,unsigned max,unsigned& out){
    if(text.empty()||text.size()>10||(text.size()>1&&text[0]=='0'))return false;
    unsigned value=0;
    for(size_t i=0;i<text.size();++i){
        if(text[i]<'0'||text[i]>'9')return false;
        const unsigned digit=text[i]-'0';
        if(digit>max||value>(max-digit)/10)return false;
        value=value*10+digit;
    }
    out=value;return true;
}
inline bool chunkPath(const std::string& path,unsigned& id,unsigned& offset){
    const std::string prefix="/v1/downloads/";
    if(path.compare(0,prefix.size(),prefix)!=0)return false;
    const size_t slash=path.find('/',prefix.size());
    return slash!=std::string::npos&&decimal(path.substr(prefix.size(),slash-prefix.size()),MaxOffers,id)&&id>0&&
        decimal(path.substr(slash+1),MaxFileBytes,offset)&&offset%ChunkBytes==0;
}
inline std::string hex(const unsigned char* bytes,size_t n){
    static const char digits[]="0123456789abcdef";
    std::string out;out.reserve(n*2);
    for(size_t i=0;i<n;++i){out+=digits[bytes[i]>>4];out+=digits[bytes[i]&15];}
    return out;
}
struct Source {
    virtual ~Source(){}
    virtual bool available()const=0;
    virtual std::string index()const=0;
    // 200, 404 unknown offer, 409 changed, 416 out of range, 503 unavailable.
    virtual int chunk(unsigned id,unsigned offset,std::string& result)const=0;
};
}
#endif
