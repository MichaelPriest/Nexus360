// Linux laboratory TLS integration for the C++ plugin core. NOT an Xbox binary.
#include "rpc.h"
#include "files_posix.h"
#include "downloads_posix.h"
#include "uploads_posix.h"
#include "../../xbox360/plugin/service.h"
#include "../../xbox360/plugin/probe_socket.h"
#include <openssl/ssl.h>
#include <openssl/rand.h>
#include <openssl/x509.h>
#include <cstdio>
#include <cstdlib>
#include <csignal>
#include <ctime>
#include <cerrno>
#include <sstream>
#include <poll.h>
#include <fcntl.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
static volatile sig_atomic_t stopRequested=0;
static void stop(int){stopRequested=1;}
static unsigned long nowMs(){struct timespec ts;if(clock_gettime(CLOCK_MONOTONIC,&ts)!=0)std::abort();return static_cast<unsigned long>(ts.tv_sec)*1000+ts.tv_nsec/1000000;}
struct CryptoEntropy:nexus::Entropy{bool fill(unsigned char* p,unsigned int n){return RAND_bytes(p,static_cast<int>(n))==1;}};
struct Socket {int fd;explicit Socket(int value):fd(value){}~Socket(){if(fd>=0)::close(fd);}private:Socket(const Socket&);Socket& operator=(const Socket&);};
struct Context {SSL_CTX* ctx;Context():ctx(SSL_CTX_new(TLS_server_method())){}~Context(){SSL_CTX_free(ctx);}private:Context(const Context&);Context& operator=(const Context&);};
struct Channel {SSL* ssl;explicit Channel(SSL_CTX* c):ssl(SSL_new(c)){}~Channel(){SSL_free(ssl);}private:Channel(const Channel&);Channel& operator=(const Channel&);};
static bool waitFd(int fd,short event,unsigned long deadline){
    while(!stopRequested){
        const unsigned long now=nowMs();if(now>=deadline)return false;
        struct pollfd p={fd,event,0};const int n=poll(&p,1,static_cast<int>(deadline-now));
        if(n<0&&errno==EINTR)continue;
        return n>0&&(p.revents&event)!=0;
    }return false;
}
static bool again(SSL* ssl,int result,int fd,unsigned long deadline){
    const int error=SSL_get_error(ssl,result);
    if(error==SSL_ERROR_WANT_READ)return waitFd(fd,POLLIN,deadline);
    if(error==SSL_ERROR_WANT_WRITE)return waitFd(fd,POLLOUT,deadline);
    return false;
}
static bool handshake(SSL* ssl,int fd,unsigned long deadline){
    while(!stopRequested&&nowMs()<deadline){const int n=SSL_accept(ssl);if(n==1)return true;if(!again(ssl,n,fd,deadline))return false;}return false;
}
static bool readChunk(SSL* ssl,int fd,unsigned long deadline,std::string& data){
    char buf[1024];
    while(!stopRequested&&nowMs()<deadline){
        const int r=SSL_read(ssl,buf,sizeof(buf));if(r>0){data.append(buf,r);nexus::wipe(buf,sizeof(buf));return true;}
        if(!again(ssl,r,fd,deadline))break;
    }
    nexus::wipe(buf,sizeof(buf));return false;
}
static bool writeAll(SSL* ssl,int fd,unsigned long deadline,const std::string& data){
    std::string::size_type offset=0;
    while(offset<data.size()&&!stopRequested&&nowMs()<deadline){
        const int r=SSL_write(ssl,data.data()+offset,static_cast<int>(data.size()-offset));
        if(r>0)offset+=r;else if(!again(ssl,r,fd,deadline))return false;
    }
    return offset==data.size();
}
static void serve(SSL_CTX* context,int fd,nexus::Sessions& sessions,const nexus_catalog::Catalog& catalog,const nexus_files::Source& files,const nexus_downloads::Source& downloads,nexus_uploads::Inbox* uploads){
    const int flags=fcntl(fd,F_GETFL,0);if(flags<0||fcntl(fd,F_SETFL,flags|O_NONBLOCK)<0)return;
    Channel channel(context);if(!channel.ssl||SSL_set_fd(channel.ssl,fd)!=1)return;
    const unsigned long deadline=nowMs()+5000;
    if(!handshake(channel.ssl,fd,deadline))return;
    std::string data;
    std::string::size_type split=std::string::npos;
    while((split=data.find("\r\n\r\n"))==std::string::npos){
        if(data.size()>=nexus_http::MaxHead||!readChunk(channel.ssl,fd,deadline,data))return;
    }
    nexus_http::Request req;
    nexus_rpc::Reply reply(400,"{\"error\":\"invalid_request\"}");
    if(nexus_http::parseHead(data.substr(0,split+4),req)){
        const std::string::size_type expected=split+4+req.length;
        while(data.size()<expected)if(!readChunk(channel.ssl,fd,deadline,data))return;
        if(data.size()==expected){
            req.body=data.substr(split+4);
            const nexus_status::Snapshot snap;
            reply=nexus_rpc::handle(sessions,true,nowMs()/1000,req,snap,&catalog,&files,&downloads,uploads);
        }
    }
    std::string wire=nexus_rpc::wire(reply);writeAll(channel.ssl,fd,deadline,wire);
    if(!req.token.empty())nexus::wipe(&req.token[0],req.token.size());
    if(!req.body.empty())nexus::wipe(&req.body[0],req.body.size());
    if(!data.empty())nexus::wipe(&data[0],data.size());
    if(!reply.body.empty())nexus::wipe(&reply.body[0],reply.body.size());
    if(!wire.empty())nexus::wipe(&wire[0],wire.size());
}
int main(int argc,char** argv){
    // Only local operator configuration can expose a directory.
    const char* share=0;const char* inboxPath=0;
    nexus_uploads::PosixInbox inbox;
    nexus_downloads::PosixOffers downloads;
    std::vector<std::string> offeredPaths;
    while(argc>=7){
        if(std::strcmp(argv[argc-2],"--share")==0){
            if(share)return 2;
            share=argv[argc-1];argc-=2;
        }else if(std::strcmp(argv[argc-2],"--inbox")==0){
            if(inboxPath)return 2;
            inboxPath=argv[argc-1];argc-=2;
        }else if(std::strcmp(argv[argc-2],"--offer")==0){
            offeredPaths.push_back(argv[argc-1]);
            if(offeredPaths.size()>nexus_downloads::MaxOffers)return 11;
            argc-=2;
        }else break;
    }
    nexus_files::PosixShare files;
    if(argc!=5&&argc!=6&&argc!=7){std::fprintf(stderr,"Usage: nexus-tls IPv4 port cert.pem key.pem [discovery-udp-port [catalog.tsv]] [--share DIRECTORY] [--offer FILE]... [--inbox DIRECTORY]\n");return 2;}
    char* end=0;const long port=std::strtol(argv[2],&end,10);if(!end||*end||port<1||port>65535)return 2;
    nexus_catalog::Catalog catalog;
    if(argc==7&&!catalog.load(argv[6])){std::fprintf(stderr,"Invalid catalog\n");return 9;}
    if(share&&!files.openLocal(share)){std::fprintf(stderr,"Invalid local share\n");return 10;}
    for(std::vector<std::string>::reverse_iterator it=offeredPaths.rbegin();it!=offeredPaths.rend();++it)
        if(!downloads.addLocal(it->c_str())){std::fprintf(stderr,"Invalid download offer\n");return 11;}
    if(inboxPath&&!inbox.openLocal(inboxPath)){std::fprintf(stderr,"Invalid private upload inbox\n");return 12;}
    Context context;
    if(!context.ctx||SSL_CTX_set_min_proto_version(context.ctx,TLS1_2_VERSION)!=1||
       SSL_CTX_use_certificate_chain_file(context.ctx,argv[3])!=1||SSL_CTX_use_PrivateKey_file(context.ctx,argv[4],SSL_FILETYPE_PEM)!=1||
       SSL_CTX_check_private_key(context.ctx)!=1)return 3;
    SSL_CTX_set_options(context.ctx,SSL_OP_NO_COMPRESSION|SSL_OP_NO_RENEGOTIATION);
    SSL_CTX_set_session_cache_mode(context.ctx,SSL_SESS_CACHE_OFF);
    SSL_CTX_set_num_tickets(context.ctx,0);
    Socket listener(socket(AF_INET,SOCK_STREAM,IPPROTO_TCP));if(listener.fd<0)return 4;
    struct sockaddr_in addr;std::memset(&addr,0,sizeof(addr));addr.sin_family=AF_INET;addr.sin_port=htons(static_cast<unsigned short>(port));
    if(inet_pton(AF_INET,argv[1],&addr.sin_addr)!=1||bind(listener.fd,reinterpret_cast<struct sockaddr*>(&addr),sizeof(addr))!=0||listen(listener.fd,4)!=0)return 4;
    unsigned char digest[EVP_MAX_MD_SIZE];unsigned int n=0;char fingerprint[EVP_MAX_MD_SIZE*2+1];
    if(X509_digest(SSL_CTX_get0_certificate(context.ctx),EVP_sha256(),digest,&n)!=1||n!=32)return 5;
    nexus::hex(digest,n,fingerprint);
    CryptoEntropy entropy;nexus::Sessions sessions(entropy);char code[nexus::Sessions::CodeLength+1];
    if(!sessions.openLocal(nowMs()/1000,nexus::ReadOnly,code))return 6;
    nexus::ProbeSocket discovery;std::string discoveryJson,closedJson;
    if(argc>=6){
        char* udpEnd=0;const long udpPort=std::strtol(argv[5],&udpEnd,10);
        if(!udpEnd||*udpEnd||udpPort<1||udpPort>65535||!discovery.open(argv[1],static_cast<unsigned short>(udpPort)))return 7;
        std::ostringstream reply;reply<<"{\"protocol\":1,\"name\":\"Nexus360 C++ Lab\",\"mode\":\"cpp-host\",\"port\":"<<port<<",\"pairing\":true}";
        discoveryJson=reply.str();
        closedJson=discoveryJson;closedJson.replace(closedJson.find("true"),4,"false");
    }
    std::signal(SIGTERM,stop);std::signal(SIGINT,stop);std::signal(SIGPIPE,SIG_IGN);
    std::printf("TLS SHA256: %s\nPairing code: %s\nMode: cpp-host (%s, no Xbox hardware)\n",fingerprint,code,inboxPath?"opt-in upload inbox":"read-only");std::fflush(stdout);nexus::wipe(code,sizeof(code));
    while(!stopRequested){
        inbox.expire(nowMs()/1000);
        if(!discoveryJson.empty()&&!discovery.tick(nowMs(),sessions.canPair(nowMs()/1000)?discoveryJson.c_str():closedJson.c_str()))return 8;
        if(!waitFd(listener.fd,POLLIN,nowMs()+100))continue;
        Socket peer(accept(listener.fd,0,0));if(peer.fd>=0)serve(context.ctx,peer.fd,sessions,catalog,files,downloads,inboxPath?&inbox:0);
    }
    return 0;
}
