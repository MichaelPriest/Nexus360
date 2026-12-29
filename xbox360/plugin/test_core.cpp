#include "core.h"
#include <cassert>
struct Fake : nexus::Platform {
    int calls;
    Fake():calls(0){}
    bool supportsInput() const {return true;}
    bool pulse(nexus::Button) {++calls;return true;}
};
int main() {
    Fake f;
    assert(nexus::input(f,false,nexus::A)==nexus::Unauthorized && f.calls==0);
    assert(nexus::input(f,true,-1)==nexus::Invalid && f.calls==0);
    assert(nexus::input(f,true,nexus::ButtonCount)==nexus::Invalid && f.calls==0);
    assert(nexus::input(f,true,nexus::A)==nexus::Ok && f.calls==1);
    nexus::DisabledPlatform p;
    assert(nexus::input(p,true,nexus::A)==nexus::Unsupported);
}
