// Foreground authenticated read-only XSDK lab. Never use as a resident module.
#include "platform.h"
#include "../../core/native_host/rpc.h"
#include "../plugin/probe_socket.h"
#include <mbedtls/ctr_drbg.h>
#include <mbedtls/entropy.h>
#include <mbedtls/ssl.h>
#include <mbedtls/net_sockets.h>
#include <mbedtls/x509_crt.h>
#include <mbedtls/pk.h>
#include <poll.h>
#include <xsdk/log.h>
#include <xsdk/thread.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cstdio>
#include <cerrno>
#include <ctime>
#if defined(MBEDTLS_USE_PSA_CRYPTO)
#include <psa/crypto.h>
#endif

static uint64_t ms(){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)!=0)return 0;
    return static_cast<uint64_t>(t.tv_sec)*1000+t.tv_nsec/1000000;
}
struct Boot {
    unsigned char seed[48];
    Boot(){std::memset(seed,0,sizeof(seed));}
    ~Boot(){nexus::wipe(seed,sizeof(seed));}
    bool consume(){
        // Consume only the user's dedicated one-shot lab bundle. No other files touched.
        const char* source="game:/nexus-seed.bin";const char* used="game:/nexus-seed.used";
        struct stat st;
        if(stat(used,&st)==0||errno!=ENOENT)return false;
        FILE* f=std::fopen(source,"rb");if(!f)return false;
        const bool valid=std::fread(seed,1,sizeof(seed),f)==sizeof(seed)&&std::fgetc(f)==EOF&&!std::ferror(f);
        if(std::fclose(f)!=0||!valid)return false;
        unsigned char a=0,b=0;
        for(unsigned i=0;i<32;++i)a|=seed[i];
        for(unsigned i=32;i<48;++i)b|=seed[i];
        if(!a||!b)return false;
        // No network until the bootstrap is consumed; interruption must fail closed.
        if(std::rename(source,used)!=0)return false;
        if(unlink(used)!=0)return false;
        return true;
    }
};
struct Context {
    mbedtls_entropy_context entropy;mbedtls_ctr_drbg_context random;
    mbedtls_ssl_config config;mbedtls_x509_crt cert;mbedtls_pk_context key;
    Context(){mbedtls_entropy_init(&entropy);mbedtls_ctr_drbg_init(&random);mbedtls_ssl_config_init(&config);mbedtls_x509_crt_init(&cert);mbedtls_pk_init(&key);}
    ~Context(){mbedtls_pk_free(&key);mbedtls_x509_crt_free(&cert);mbedtls_ssl_config_free(&config);mbedtls_ctr_drbg_free(&random);mbedtls_entropy_free(&entropy);}
    bool start(const unsigned char* seed){
#if defined(MBEDTLS_USE_PSA_CRYPTO)
        if(psa_crypto_init()!=PSA_SUCCESS)return false;
#endif
        // External 256-bit PC CSPRNG seed is mandatory in addition to platform entropy.
        // Xenia's kernel entropy is documented as deterministic, so never reuse bundles.
        return mbedtls_ctr_drbg_seed(&random,mbedtls_entropy_func,&entropy,seed,32)==0 &&
            mbedtls_x509_crt_parse_file(&cert,"game:/nexus-cert.pem")==0 &&
            mbedtls_pk_parse_keyfile(&key,"game:/nexus-key.pem",0,mbedtls_ctr_drbg_random,&random)==0 &&
            mbedtls_ssl_config_defaults(&config,MBEDTLS_SSL_IS_SERVER,MBEDTLS_SSL_TRANSPORT_STREAM,MBEDTLS_SSL_PRESET_DEFAULT)==0 &&
            configure();
    }
private:
    bool configure(){
        mbedtls_ssl_conf_min_tls_version(&config,MBEDTLS_SSL_VERSION_TLS1_2);
        mbedtls_ssl_conf_max_tls_version(&config,MBEDTLS_SSL_VERSION_TLS1_2);
        // Client authenticates server via manually compared certificate fingerprint.
        // Server authenticates client via single-use local code and session token.
        mbedtls_ssl_conf_authmode(&config,MBEDTLS_SSL_VERIFY_NONE);
        mbedtls_ssl_conf_rng(&config,mbedtls_ctr_drbg_random,&random);
        return mbedtls_ssl_conf_own_cert(&config,&cert,&key)==0;
    }
};
struct PairEntropy : nexus::Entropy {
    mbedtls_ctr_drbg_context& random;unsigned char first[16];bool available;
    PairEntropy(mbedtls_ctr_drbg_context& r,const unsigned char* code):random(r),available(true){std::memcpy(first,code,16);}
    ~PairEntropy(){nexus::wipe(first,sizeof(first));}
    bool fill(unsigned char* p,unsigned n){
        // Imported code is itself a PC CSPRNG output. No deterministic fallback.
        if(available){
            if(n!=16)return false;
            std::memcpy(p,first,16);nexus::wipe(first,sizeof(first));available=false;return true;
        }
        return mbedtls_ctr_drbg_random(&random,p,n)==0;
    }
};
struct Net {mbedtls_net_context context;Net(){mbedtls_net_init(&context);}~Net(){mbedtls_net_free(&context);}};
struct Channel {mbedtls_ssl_context ssl;Channel(){mbedtls_ssl_init(&ssl);}~Channel(){mbedtls_ssl_free(&ssl);}};
static bool wait(Net& peer,int rc,uint64_t deadline){
    const uint64_t now=ms();if(!now||now>=deadline)return false;
    const short flags=rc==MBEDTLS_ERR_SSL_WANT_READ?POLLIN:rc==MBEDTLS_ERR_SSL_WANT_WRITE?POLLOUT:0;
    if(!flags)return false;
    struct pollfd p={peer.context.fd,flags,0};
    const int ready=poll(&p,1,static_cast<int>(deadline-now));
    return ready>0&&(p.revents&flags);
}
static bool readChunk(Channel& ch,Net& peer,uint64_t deadline,std::string& data){
    unsigned char buf[1024];
    while(ms()&&ms()<deadline){
        const int rc=mbedtls_ssl_read(&ch.ssl,buf,sizeof(buf));
        if(rc>0){data.append(reinterpret_cast<const char*>(buf),rc);nexus::wipe(buf,sizeof(buf));return true;}
        if(!wait(peer,rc,deadline))break;
    }
    nexus::wipe(buf,sizeof(buf));return false;
}
static void serve(Context& c,Net& peer,nexus::Sessions& sessions,const nexus_catalog::Catalog& catalog){
    if(mbedtls_net_set_nonblock(&peer.context)!=0)return;
    Channel ch;if(mbedtls_ssl_setup(&ch.ssl,&c.config)!=0)return;
    mbedtls_ssl_set_bio(&ch.ssl,&peer.context,mbedtls_net_send,mbedtls_net_recv,0);
    const uint64_t start=ms();if(!start)return;const uint64_t deadline=start+5000;
    for(;;){
        if(!ms()||ms()>=deadline)return;
        const int rc=mbedtls_ssl_handshake(&ch.ssl);if(rc==0)break;if(!wait(peer,rc,deadline))return;
    }
    std::string data;std::string::size_type split;
    while((split=data.find("\r\n\r\n"))==std::string::npos){
        if(data.size()>=nexus_http::MaxHead||!readChunk(ch,peer,deadline,data))return;
    }
    nexus_http::Request req;nexus_rpc::Reply reply(400,"{\"error\":\"invalid_request\"}");
    if(nexus_http::parseHead(data.substr(0,split+4),req)){
        const std::string::size_type expected=split+4+req.length;
        while(data.size()<expected)if(!readChunk(ch,peer,deadline,data))return;
        if(data.size()==expected){
            req.body=data.substr(split+4);
            const nexus::Seconds now=static_cast<nexus::Seconds>(ms()/1000);
            nexus_status::Snapshot snap;snap.mode="xsdk-lab";
            if(nexus::route(req.method.c_str(),req.path.c_str())==nexus::StatusRoute&&
               sessions.authorize(true,now,req.token.c_str(),req.token.size(),nexus::ReadOnly))snap=nexus_xsdk::snapshot();
            reply=nexus_rpc::handle(sessions,true,now,req,snap,&catalog);
        }
    }
    std::string wire=nexus_rpc::wire(reply);std::size_t offset=0;
    while(offset<wire.size()&&ms()&&ms()<deadline){
        const int rc=mbedtls_ssl_write(&ch.ssl,reinterpret_cast<const unsigned char*>(wire.data()+offset),wire.size()-offset);
        if(rc>0)offset+=rc;else if(!wait(peer,rc,deadline))break;
    }
    if(offset==wire.size())mbedtls_ssl_close_notify(&ch.ssl);
    if(!req.token.empty())nexus::wipe(&req.token[0],req.token.size());
    if(!req.body.empty())nexus::wipe(&req.body[0],req.body.size());
    if(!data.empty())nexus::wipe(&data[0],data.size());
    if(!wire.empty())nexus::wipe(&wire[0],wire.size());
    if(!reply.body.empty())nexus::wipe(&reply.body[0],reply.body.size());
}
int main(){
    nexus_catalog::Catalog catalog;
    // Optional owner-supplied manifest; no scan of console storage.
    catalog.load("game:/nexus-catalog.tsv");
    Boot boot;
    if(!boot.consume()){xsdk_log_write("NexusLab: fresh one-time bundle required; no network opened.");return 1;}
    Context c;if(!c.start(boot.seed)){xsdk_log_write("NexusLab: TLS initialization failed.");return 2;}
    PairEntropy entropy(c.random,boot.seed+32);nexus::wipe(boot.seed,sizeof(boot.seed));
    nexus::Sessions sessions(entropy);
    struct in_addr addr={};int rc=0;
    for(int i=0;i<40;++i){rc=xsdk_net_address(&addr);if(rc==0&&addr.s_addr!=INADDR_ANY)break;xsdk_thread_sleep(250);}
    if(rc!=0||addr.s_addr==INADDR_ANY)return 3;
    char ip[16];const unsigned long h=ntohl(addr.s_addr);
    std::snprintf(ip,sizeof(ip),"%lu.%lu.%lu.%lu",(h>>24)&255UL,(h>>16)&255UL,(h>>8)&255UL,h&255UL);
    Net listener;if(mbedtls_net_bind(&listener.context,ip,"47360",MBEDTLS_NET_PROTO_TCP)!=0||mbedtls_net_set_nonblock(&listener.context)!=0)return 4;
    nexus::ProbeSocket probe;if(!probe.open(ip,47361))return 5;
    const uint64_t start=ms();if(!start)return 6;char code[nexus::Sessions::CodeLength+1];
    if(!sessions.openLocal(static_cast<nexus::Seconds>(start/1000),nexus::ReadOnly,code))return 7;
    nexus::wipe(code,sizeof(code)); // User already has it from trusted PC provisioning. No secret logging.
    xsdk_log_write("NexusLab: authenticated read-only service on %s for five minutes; use the one-time PC bundle.",ip);
    const char* open="{\"protocol\":1,\"name\":\"Nexus360 XSDK Lab\",\"mode\":\"xsdk-lab\",\"port\":47360,\"pairing\":true}";
    const char* closed="{\"protocol\":1,\"name\":\"Nexus360 XSDK Lab\",\"mode\":\"xsdk-lab\",\"port\":47360,\"pairing\":false}";
    while(ms()&&ms()-start<300000){
        if(!probe.tick(static_cast<unsigned long>(ms()),sessions.canPair(static_cast<nexus::Seconds>(ms()/1000))?open:closed))return 8;
        struct pollfd p={listener.context.fd,POLLIN,0};
        const int ready=poll(&p,1,100);
        if(ready<0)return 9;
        if(ready>0&&(p.revents&POLLIN)){
            Net peer;if(mbedtls_net_accept(&listener.context,&peer.context,0,0,0)==0)serve(c,peer,sessions,catalog);
        }
    }
    sessions.revokeAll();xsdk_log_write("NexusLab: diagnostic finished.");return 0;
}
