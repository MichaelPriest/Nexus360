#include "rpc.h"
#include <cassert>
struct Entropy : nexus::Entropy {
    unsigned s; Entropy():s(0){}
    bool fill(unsigned char* p,unsigned n){for(unsigned i=0;i<n;i++)p[i]=static_cast<unsigned char>(++s);return true;}
};
int main(){
    nexus_status::Snapshot s;
    assert(nexus_status::render(s).find("\"storage_bytes\":null")!=std::string::npos);
    s.mode="xsdk-lab";s.storageKnown=nexus_status::diskBytes(4096,100,60,s.storageBytes,s.freeBytes);
    s.controllersKnown=true;s.controllers=2;s.languageKnown=true;s.language=9;s.linkKnown=true;s.linkActive=true;
    assert(s.storageKnown&&s.storageBytes==409600&&s.freeBytes==245760);
    std::string body=nexus_status::render(s);
    assert(body.find("\"controller_count\":2")!=std::string::npos);
    assert(body.find("\"storage_free_bytes\":245760")!=std::string::npos);
    assert(body.find("\"network_link\":true")!=std::string::npos);
    assert(body.find("\"hardware_verified\":false")!=std::string::npos);
    uint64_t a=0,b=0;
    assert(!nexus_status::diskBytes(4096,2,3,a,b));
    assert(!nexus_status::diskBytes(4096,std::numeric_limits<uint64_t>::max(),0,a,b));
    assert(!nexus_status::diskBytes(0,2,1,a,b));
    nexus_catalog::Catalog catalog;
    assert(!catalog.available());
    assert(catalog.parse("NEXUS-CATALOG-1\r\ngame\tABCDEF01\tJogo\r\nplugin\taddon\tExtensao\n"));
    assert(catalog.available());
    assert(catalog.render(nexus_catalog::Game).find("ABCDEF01")!=std::string::npos);
    assert(catalog.render(nexus_catalog::Game).find("addon")==std::string::npos);
    assert(!catalog.parse("NEXUS-CATALOG-1\ngame\tABCDEF01\tOne\ngame\tABCDEF01\tTwo\n"));
    assert(!catalog.available());
    assert(!catalog.parse("NEXUS-CATALOG-1\nplugin\t../secret\tTest\n"));
    assert(!catalog.parse("NEXUS-CATALOG-1\nplugin\tvalid\tBad\xC0\x80\n"));
    assert(!catalog.parse(std::string(nexus_catalog::Catalog::MaxBytes+1,'a')));
    assert(catalog.parse("NEXUS-CATALOG-1\ngame\tABCDEF01\tJogo\n"));
    Entropy entropy;nexus::Sessions sessions(entropy);
    char code[nexus::Sessions::CodeLength+1],token[nexus::Sessions::TokenLength+1];
    assert(sessions.openLocal(10,nexus::ReadOnly,code));
    assert(sessions.pair(true,10,code,32,token));
    nexus_http::Request request;request.method="GET";request.path="/v1/status";request.token=token;
    assert(nexus_rpc::handle(sessions,false,11,request,s).status==401);
    assert(nexus_rpc::handle(sessions,true,11,request,s).status==200);
    request.path="/v1/library";
    assert(nexus_rpc::handle(sessions,true,11,request,s).status==501);
    assert(nexus_rpc::handle(sessions,true,11,request,s,&catalog).status==200);
    assert(nexus_rpc::handle(sessions,false,11,request,s,&catalog).status==401);
    request.method="POST";request.path="/v1/input";request.body="{\"button\":\"a\"}";
    assert(nexus_rpc::handle(sessions,true,11,request,s).status==501);
    request.path="/v1/logout";request.body="{}";
    assert(nexus_rpc::handle(sessions,true,11,request,s).status==200);
    request.method="GET";request.path="/v1/status";
    assert(nexus_rpc::handle(sessions,true,11,request,s).status==401);
}
