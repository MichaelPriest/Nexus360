#ifndef NEXUS_RPC_H
#define NEXUS_RPC_H
#include "http.h"
#include "status.h"
#include "catalog.h"
#include "files.h"
#include "downloads.h"
#include "../../xbox360/plugin/service.h"
namespace nexus_rpc {
struct Reply {
    int status;
    std::string body;
    Reply(int s,const std::string& b):status(s),body(b){}
};
inline std::string wire(const Reply& r){
    const char* reason=r.status==200?"OK":r.status==400?"Bad Request":r.status==401?"Unauthorized":r.status==403?"Forbidden":r.status==404?"Not Found":r.status==409?"Conflict":r.status==416?"Range Not Satisfiable":r.status==503?"Service Unavailable":"Not Implemented";
    std::ostringstream s;s<<"HTTP/1.1 "<<r.status<<" "<<reason<<"\r\nContent-Type: application/json\r\nCache-Control: no-store\r\nConnection: close\r\nContent-Length: "<<r.body.size()<<"\r\n\r\n"<<r.body;
    return s.str();
}
// Only pass verifiedTls=true after successful TLS server handshake.
// A transport must ensure buffer/time bounds before decoding.
inline Reply handle(nexus::Sessions& sessions,bool verifiedTls,nexus::Seconds now,
                   const nexus_http::Request& req,const nexus_status::Snapshot& snap,const nexus_catalog::Catalog* catalog=0,const nexus_files::Source* files=0,const nexus_downloads::Source* downloads=0){
    using namespace nexus;
    if(!verifiedTls)return Reply(401,"{\"error\":\"unauthorized\"}");
    const Route r=route(req.method.c_str(),req.path.c_str());
    if(r==PairRoute){
        std::string code;char token[Sessions::TokenLength+1];
        const bool parsed=nexus_http::singleField(req.body,"code",code);
        bool paired=sessions.pair(true,now,parsed?code.c_str():0,parsed?code.size():0,token);
        Reply reply=paired?Reply(200,std::string("{\"token\":\"")+token+"\",\"expires_in\":3600}"):Reply(403,"{\"error\":\"pairing_denied\"}");
        wipe(token,sizeof(token));if(!code.empty())wipe(&code[0],code.size());
        return reply;
    }
    if(!sessions.authorize(true,now,req.token.c_str(),req.token.size(),ReadOnly))return Reply(401,"{\"error\":\"unauthorized\"}");
    if(downloads&&downloads->available()&&req.method=="GET"){
        if(r==DownloadsRoute)return Reply(200,downloads->index());
        unsigned id=0,offset=0;
        if(nexus_downloads::chunkPath(req.path,id,offset)){
            std::string data;
            const int status=downloads->chunk(id,offset,data);
            return Reply(status,status==200?data:"{\"error\":\"download_unavailable\"}");
        }
    }
    if(r==UnknownRoute)return Reply(404,"{\"error\":\"not_found\"}");
    if(r==StatusRoute)return Reply(200,nexus_status::render(snap,catalog&&catalog->available(),files&&files->available(),downloads&&downloads->available()));
    if(catalog&&catalog->available()){
        if(r==LibraryRoute)return Reply(200,catalog->render(nexus_catalog::Game));
        if(r==DashboardsRoute)return Reply(200,catalog->render(nexus_catalog::Dashboard));
        if(r==PluginsRoute)return Reply(200,catalog->render(nexus_catalog::Plugin));
    }
    if(r==FilesRoute&&files&&files->available()){
        nexus_files::Listing listing;
        if(!files->list(listing))return Reply(503,"{\"error\":\"share_unavailable\"}");
        return Reply(200,listing.render());
    }
    if(r==LogoutRoute){
        if(!nexus_http::emptyObject(req.body))return Reply(400,"{\"error\":\"invalid_request\"}");
        sessions.revoke(true,req.token.c_str(),req.token.size());
        return Reply(200,"{\"ok\":true}");
    }
    return Reply(501,"{\"error\":\"unsupported\"}");
}
}
#endif
