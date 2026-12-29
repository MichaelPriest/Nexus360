#ifndef NEXUS_PROBE_SOCKET_H
#define NEXUS_PROBE_SOCKET_H
#include "service.h"
#if defined(NEXUS_XDK)
#include <xtl.h>
#include <winsockx.h>
#else
#include <sys/socket.h>
#if defined(__XSDK__)
#include <poll.h>
#else
#include <sys/select.h>
#endif
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <cerrno>
#endif
namespace nexus {
// The XSDK libc does not declare inet_addr. Strict dotted-decimal parsing
// is independent of libc resolver functions and never resolves a hostname.
inline bool ipv4Host(const char* text,unsigned int& result){
    if(!text)return false;
    unsigned int address=0;
    for(unsigned i=0;i<4;++i){
        unsigned int value=0,digits=0;
        while(*text>='0'&&*text<='9'){
            if(++digits>3)return false;
            value=value*10+static_cast<unsigned int>(*text++-'0');
            if(value>255)return false;
        }
        if(!digits)return false;
        address=(address<<8)|value;
        if(i<3){if(*text!='.')return false;++text;}
    }
    if(*text||address==0xffffffffU)return false;
    result=address;return true;
}
class ProbeSocket {
#if defined(NEXUS_XDK)
    typedef SOCKET Socket;
    typedef int AddressLength;
#else
    typedef int Socket;
    typedef socklen_t AddressLength;
#endif
    Socket fd_;
    bool hasReplied_;
    unsigned long lastReply_;
    ProbeSocket(const ProbeSocket&);
    ProbeSocket& operator=(const ProbeSocket&);
    static Socket invalidSocket(){
#if defined(NEXUS_XDK)
        return INVALID_SOCKET;
#else
        return -1;
#endif
    }
public:
    ProbeSocket():fd_(invalidSocket()),hasReplied_(false),lastReply_(0){}
    ~ProbeSocket(){close();}
    bool open(const char* bindAddress,unsigned short port){
        close();
        if(!bindAddress||!port)return false;
        struct sockaddr_in addr;std::memset(&addr,0,sizeof(addr));
        addr.sin_family=AF_INET;addr.sin_port=htons(port);
        unsigned int host=0;
        if(!ipv4Host(bindAddress,host))return false;
        addr.sin_addr.s_addr=htonl(host);
        fd_=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
        if(fd_==invalidSocket())return false;
        if(bind(fd_,reinterpret_cast<struct sockaddr*>(&addr),sizeof(addr))!=0){close();return false;}
        hasReplied_=false;lastReply_=0;return true;
    }
    // Bounded wait; caller owns the loop and network startup/cleanup.
    bool tick(unsigned long nowMs,const char* trustedReply=0){
        if(fd_==invalidSocket())return false;
#if defined(__XSDK__)
        // XSDK documents a 64-descriptor fd_set; poll also handles larger FDs.
        struct pollfd p={fd_,POLLIN,0};int ready=poll(&p,1,100);
        if(ready>0&&!(p.revents&POLLIN))return false;
#else
        fd_set read;FD_ZERO(&read);FD_SET(fd_,&read);
        struct timeval tv;tv.tv_sec=0;tv.tv_usec=100000;
#if defined(NEXUS_XDK)
        int ready=select(0,&read,0,0,&tv);
#else
        int ready=select(fd_+1,&read,0,0,&tv);
#endif
#endif
        if(ready<0){
#if !defined(NEXUS_XDK)
            if(errno==EINTR)return true;
#endif
            return false;
        }
        if(!ready)return true;
        char packet[256];
        struct sockaddr_in source;AddressLength len=sizeof(source);
        const int got=recvfrom(fd_,packet,sizeof(packet),0,reinterpret_cast<struct sockaddr*>(&source),&len);
        if(got<=0)return true;
        // Ignore non-exact requests and limit replies to 5/s globally.
        const char* response=probeReply(packet,static_cast<unsigned int>(got));
        if(!response||(hasReplied_&&nowMs-lastReply_<200))return true;
        // Only an explicitly configured, locally ready service may override the diagnostic reply.
        if(trustedReply)response=trustedReply;
        const int sent=sendto(fd_,response,std::strlen(response),0,reinterpret_cast<struct sockaddr*>(&source),len);
        if(sent>0){hasReplied_=true;lastReply_=nowMs;}
        return true;
    }
    void close(){
        if(fd_!=invalidSocket()){
#if defined(NEXUS_XDK)
            closesocket(fd_);
#else
            ::close(fd_);
#endif
            fd_=invalidSocket();
        }
    }
};
}
#endif
