#ifndef NEXUS_SESSION_H
#define NEXUS_SESSION_H
#include <cstring>
namespace nexus {
// Clock is supplied by the platform (monotonic seconds); no wall clock or weak RNG.
typedef unsigned long Seconds;
enum Scope { ReadOnly=1, Control=2, Files=4, Admin=8, DownloadControl=16 };
class Entropy {
public:
    virtual ~Entropy() {}
    // Must use a vetted cryptographic RNG. False means fail closed.
    virtual bool fill(unsigned char* dest, unsigned int count)=0;
};
inline void wipe(void* data, unsigned int size) {
    volatile unsigned char* p=static_cast<volatile unsigned char*>(data);
    while(size--) *p++=0;
}
inline bool equalFixed(const unsigned char* a,const unsigned char* b,unsigned int n) {
    unsigned char diff=0;
    for(unsigned int i=0;i<n;++i) diff|=a[i]^b[i];
    return diff==0;
}
inline void hex(const unsigned char* bytes,unsigned int n,char* out) {
    const char digits[]="0123456789abcdef";
    for(unsigned int i=0;i<n;++i){out[2*i]=digits[bytes[i]>>4];out[2*i+1]=digits[bytes[i]&15];}
    out[2*n]=0;
}
class Sessions {
public:
    enum { MaxSessions=4, CodeLength=32, TokenLength=64, PairSeconds=300, SessionSeconds=3600, MaxAttempts=5 };
private:
    struct Entry { char token[TokenLength+1]; Seconds issued; unsigned int scopes; bool active; };
    Entropy& entropy_;
    Entry entries_[MaxSessions];
    char code_[CodeLength+1];
    Seconds opened_;
    unsigned int attempts_, approvedScopes_;
    bool window_;
    Sessions(const Sessions&);
    Sessions& operator=(const Sessions&);
    static bool validAge(Seconds now,Seconds since,Seconds duration) {
        return now>=since && now-since<duration;
    }
    void clearEntry(unsigned int i){wipe(&entries_[i],sizeof(Entry));}
    void closeWindow(){wipe(code_,sizeof(code_));window_=false;attempts_=0;approvedScopes_=0;}
public:
    explicit Sessions(Entropy& entropy):entropy_(entropy),opened_(0),attempts_(0),approvedScopes_(0),window_(false) {
        std::memset(entries_,0,sizeof(entries_));std::memset(code_,0,sizeof(code_));
    }
    ~Sessions(){revokeAll();}
    bool canPair(Seconds now) const {return window_&&validAge(now,opened_,PairSeconds)&&attempts_<MaxAttempts;}
    // Called only from a trusted LOCAL UI; never an RPC or UDP message.
    bool openLocal(Seconds now,unsigned int scopes,char (&display)[CodeLength+1]) {
        closeWindow();wipe(display,sizeof(display));
        // Read/control and explicit download-control consent for the host model.
        // File/admin grants stay disabled; native download transport is not enabled.
        if (!(scopes & ReadOnly) || (scopes & ~(ReadOnly|Control|DownloadControl))) return false;
        unsigned char bytes[16];
        if(!entropy_.fill(bytes,sizeof(bytes))){wipe(bytes,sizeof(bytes));return false;}
        hex(bytes,sizeof(bytes),code_);wipe(bytes,sizeof(bytes));
        std::memcpy(display,code_,sizeof(code_));
        opened_=now;approvedScopes_=scopes;window_=true;return true;
    }
    // Invoke from TLS transport only, after verifying the channel; plaintext must never reach this method.
    bool pair(bool verifiedTls, Seconds now,const char* supplied,unsigned int size,char (&out)[TokenLength+1]) {
        wipe(out,sizeof(out));
        if(!verifiedTls || !window_) return false;
        if(!validAge(now,opened_,PairSeconds)){closeWindow();return false;}
        ++attempts_;
        if(!supplied || size!=CodeLength || !equalFixed(reinterpret_cast<const unsigned char*>(supplied),reinterpret_cast<const unsigned char*>(code_),CodeLength)){
            if(attempts_>=MaxAttempts) closeWindow();
            return false;
        }
        unsigned int slot=MaxSessions;
        for(unsigned int i=0;i<MaxSessions;++i){
            if(entries_[i].active&&!validAge(now,entries_[i].issued,SessionSeconds))clearEntry(i);
            if(!entries_[i].active&&slot==MaxSessions)slot=i;
        }
        if(slot==MaxSessions){closeWindow();return false;}
        unsigned char bytes[32];
        if(!entropy_.fill(bytes,sizeof(bytes))){wipe(bytes,sizeof(bytes));closeWindow();return false;}
        hex(bytes,sizeof(bytes),out);wipe(bytes,sizeof(bytes));
        // Guard against duplicate token if the platform RNG fails in a detectable way.
        for(unsigned int i=0;i<MaxSessions;++i) if(entries_[i].active&&equalFixed(reinterpret_cast<unsigned char*>(entries_[i].token),reinterpret_cast<unsigned char*>(out),TokenLength)){
            wipe(out,sizeof(out));closeWindow();return false;
        }
        Entry& e=entries_[slot];std::memcpy(e.token,out,sizeof(out));e.issued=now;e.scopes=approvedScopes_;e.active=true;
        closeWindow();return true;
    }
    bool authorize(bool verifiedTls,Seconds now,const char* token,unsigned int n,unsigned int scope) {
        if(!verifiedTls||!token||n!=TokenLength||!scope||(scope&~(ReadOnly|Control|DownloadControl)))return false;
        bool found=false;
        for(unsigned int i=0;i<MaxSessions;++i){
            Entry& e=entries_[i];
            if(e.active&&!validAge(now,e.issued,SessionSeconds))clearEntry(i);
            if(e.active&&equalFixed(reinterpret_cast<unsigned char*>(e.token),reinterpret_cast<const unsigned char*>(token),TokenLength)&&(e.scopes&scope)==scope)found=true;
        }
        return found;
    }
    bool revoke(bool verifiedTls,const char* token,unsigned int n) {
        if(!verifiedTls||!token||n!=TokenLength)return false;
        bool removed=false;
        for(unsigned int i=0;i<MaxSessions;++i)if(entries_[i].active&&equalFixed(reinterpret_cast<unsigned char*>(entries_[i].token),reinterpret_cast<const unsigned char*>(token),TokenLength)){
            clearEntry(i);removed=true;
        }
        return removed;
    }
    void revokeAll(){closeWindow();wipe(entries_,sizeof(entries_));}
};
}
#endif
