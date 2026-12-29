#ifndef NEXUS_HTTP_H
#define NEXUS_HTTP_H
#include <string>
#include <map>
#include <cctype>
namespace nexus_http {
enum { MaxHead=8192, MaxBody=4096 };
struct Request { std::string method,path,body,token; unsigned int length; Request():length(0){} };
inline bool tokenChar(char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='-';}
inline std::string trim(const std::string& s){
    const std::string::size_type b=s.find_first_not_of(" \t");
    if(b==std::string::npos)return "";
    return s.substr(b,s.find_last_not_of(" \t")-b+1);
}
inline bool parseHead(const std::string& head,Request& req){
    if(head.size()>MaxHead||head.size()<4||head.substr(head.size()-4)!="\r\n\r\n")return false;
    std::string::size_type p=head.find("\r\n"),a=head.find(' '),b=head.find(' ',a==std::string::npos?0:a+1);
    if(a==std::string::npos||b==std::string::npos||b>=p||head.substr(b+1,p-b-1)!="HTTP/1.1")return false;
    req.method=head.substr(0,a);req.path=head.substr(a+1,b-a-1);
    if((req.method!="GET"&&req.method!="POST")||req.path.empty()||req.path[0]!='/'||req.path.size()>128)return false;
    for(unsigned int i=0;i<req.path.size();++i)if(!(tokenChar(req.path[i])||req.path[i]=='/'))return false;
    std::map<std::string,std::string> headers;
    for(a=p+2;a<head.size()-2;){
        p=head.find("\r\n",a);if(p==std::string::npos||p==a)return false;
        const std::string line=head.substr(a,p-a);a=p+2;
        b=line.find(':');if(b==std::string::npos||!b)return false;
        std::string key=line.substr(0,b),val=trim(line.substr(b+1));
        for(unsigned int i=0;i<key.size();++i){if(!tokenChar(key[i]))return false;key[i]=static_cast<char>(std::tolower(static_cast<unsigned char>(key[i])));}
        for(unsigned int i=0;i<val.size();++i)if(static_cast<unsigned char>(val[i])<32||static_cast<unsigned char>(val[i])>126)return false;
        if(headers.count(key))return false;
        headers[key]=val;
    }
    if(!headers.count("host")||headers["host"].empty()||headers.count("transfer-encoding")||headers.count("expect"))return false;
    if(headers.count("content-length")){
        const std::string s=headers["content-length"];if(s.empty()||s.size()>4)return false;
        for(unsigned int i=0;i<s.size();++i){if(s[i]<'0'||s[i]>'9')return false;req.length=req.length*10+(s[i]-'0');}
        if(req.length>MaxBody)return false;
    }
    if(req.method=="POST"&&(!req.length||(headers["content-type"]!="application/json"&&headers["content-type"]!="application/json; charset=utf-8")))return false;
    if(req.method=="GET"&&req.length)return false;
    if(headers.count("authorization")){
        const std::string auth=headers["authorization"];
        if(auth.compare(0,7,"Bearer ")!=0)return false;
        req.token=auth.substr(7);
        if(req.token.size()!=64)return false;
        for(unsigned int i=0;i<req.token.size();++i)if(!((req.token[i]>='a'&&req.token[i]<='f')||(req.token[i]>='0'&&req.token[i]<='9')))return false;
    }
    return true;
}
// Deliberately narrow JSON grammar: one ASCII field with an unescaped safe
// value; no duplicate keys, nested objects, truncation or trailing tokens.
inline void ws(const std::string& s,std::string::size_type& p){while(p<s.size()&&(s[p]==' '||s[p]=='\t'||s[p]=='\r'||s[p]=='\n'))++p;}
inline bool take(const std::string& s,std::string::size_type& p,char c){ws(s,p);if(p>=s.size()||s[p]!=c)return false;++p;return true;}
inline bool stringValue(const std::string& s,std::string::size_type& p,std::string& out){
    if(!take(s,p,'"'))return false;
    const std::string::size_type start=p;
    while(p<s.size()&&s[p]!='"'){if(!tokenChar(s[p])&&s[p]!='_')return false;++p;}
    if(p==s.size())return false;
    out=s.substr(start,p-start);++p;return true;
}
inline bool singleField(const std::string& s,const std::string& key,std::string& out){
    std::string::size_type p=0;std::string k;
    if(!take(s,p,'{')||!stringValue(s,p,k)||k!=key||!take(s,p,':')||!stringValue(s,p,out)||!take(s,p,'}'))return false;
    ws(s,p);return p==s.size();
}
inline bool emptyObject(const std::string& s){std::string::size_type p=0;if(!take(s,p,'{')||!take(s,p,'}'))return false;ws(s,p);return p==s.size();}
}
#endif
