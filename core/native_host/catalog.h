#ifndef NEXUS_CATALOG_H
#define NEXUS_CATALOG_H
#include <cstdio>
#include <string>
#include <vector>
#include <set>
#include <sstream>
namespace nexus_catalog {
// Owner-supplied inventory, never a filesystem browser or an execution target.
enum Kind { Game, Dashboard, Plugin };
struct Item { Kind kind; std::string id,name; };
inline bool utf8Name(const std::string& s) {
    if(s.empty()||s.size()>128)return false;
    for(size_t i=0;i<s.size();){
        unsigned char c=s[i++];unsigned n=0;unsigned cp=0;
        if(c<0x80){if(c<32||c==127)return false;continue;}
        if(c>=0xc2&&c<=0xdf){n=1;cp=c&31;}
        else if(c>=0xe0&&c<=0xef){n=2;cp=c&15;}
        else if(c>=0xf0&&c<=0xf4){n=3;cp=c&7;}
        else return false;
        if(i+n>s.size())return false;
        for(unsigned j=0;j<n;++j){unsigned char d=s[i++];if((d&0xc0)!=0x80)return false;cp=(cp<<6)|(d&63);}
        if((n==2&&cp<0x800)||(n==3&&cp<0x10000)||cp>0x10ffff||(cp>=0xd800&&cp<=0xdfff)||(cp>=0x80&&cp<=0x9f))return false;
    }
    return true;
}
inline bool validId(Kind kind,const std::string& id){
    if(id.empty()||id.size()>32||(kind==Game&&id.size()!=8))return false;
    for(size_t i=0;i<id.size();++i){
        char c=id[i];bool hex=(c>='0'&&c<='9')||(c>='A'&&c<='F');
        if(kind==Game?!hex:!(hex||(c>='A'&&c<='Z')||(c>='a'&&c<='z')||c=='-'||c=='_'))return false;
    }return true;
}
inline std::string quote(const std::string& s){
    std::string out="\"";
    for(size_t i=0;i<s.size();++i){if(s[i]=='"'||s[i]=='\\')out+='\\';out+=s[i];}
    return out+'"';
}
class Catalog {
    std::vector<Item> items_;
    bool available_;
public:
    enum { MaxBytes=24576, MaxItems=128 };
    Catalog():available_(false){}
    bool available()const{return available_;}
    bool parse(const std::string& data){
        // Atomic replacement; a rejected manifest cannot expose partial entries.
        available_=false;items_.clear();
        if(data.size()>MaxBytes)return false;
        std::vector<Item> parsed;std::set<std::string> ids;
        std::istringstream in(data);std::string line;
        if(!std::getline(in,line))return false;
        if(!line.empty()&&line[line.size()-1]=='\r')line.erase(line.size()-1);
        if(line!="NEXUS-CATALOG-1")return false;
        while(std::getline(in,line)){
            if(!line.empty()&&line[line.size()-1]=='\r')line.erase(line.size()-1);
            if(line.empty())continue;
            size_t a=line.find('\t'),b=a==std::string::npos?a:line.find('\t',a+1);
            if(a==std::string::npos||b==std::string::npos||parsed.size()>=MaxItems)return false;
            const std::string type=line.substr(0,a);
            Item item;
            if(type=="game")item.kind=Game;else if(type=="dashboard")item.kind=Dashboard;else if(type=="plugin")item.kind=Plugin;else return false;
            item.id=line.substr(a+1,b-a-1);item.name=line.substr(b+1);
            if(!validId(item.kind,item.id)||!utf8Name(item.name)||!ids.insert(type+":"+item.id).second)return false;
            parsed.push_back(item);
        }
        items_.swap(parsed);available_=true;return true;
    }
    bool load(const char* path){
        available_=false;items_.clear();
        FILE* f=std::fopen(path,"rb");if(!f)return false;
        std::string data;char buf[512];
        for(;;){size_t count=std::fread(buf,1,sizeof(buf),f);data.append(buf,count);if(data.size()>MaxBytes||count<sizeof(buf))break;}
        bool ok=!std::ferror(f);if(std::fclose(f)!=0)ok=false;
        return ok&&parse(data);
    }
    std::string render(Kind kind)const{
        std::string result="{\"source\":\"owner_manifest\",\"hardware_verified\":false,\"items\":[";
        bool first=true;
        for(size_t i=0;i<items_.size();++i){
            const Item& item=items_[i];if(item.kind!=kind)continue;
            if(!first)result+=',';
            first=false;
            result+="{\"id\":"+quote(item.id)+",\"name\":"+quote(item.name)+"}";
        }
        return result+"]}";
    }
};
}
#endif
