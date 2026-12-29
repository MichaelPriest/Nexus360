#ifndef NEXUS_CORE_H
#define NEXUS_CORE_H
namespace nexus {
enum Button { Up, Down, Left, Right, A, B, X, Y, LB, RB, LT, RT, Start, Back, Guide, ButtonCount };
enum Result { Ok, Unauthorized, Invalid, Unsupported, HardwareError };
// Authentication is provided only by the verified transport, never by an RPC field.
struct Platform {
    virtual ~Platform() {}
    virtual bool supportsInput() const = 0;
    virtual bool pulse(Button button) = 0;
};
inline Result input(Platform& platform, bool authenticated, int button) {
    if (!authenticated) return Unauthorized;
    if (button < 0 || button >= ButtonCount) return Invalid;
    if (!platform.supportsInput()) return Unsupported;
    return platform.pulse(static_cast<Button>(button)) ? Ok : HardwareError;
}
class DisabledPlatform : public Platform {
public:
    bool supportsInput() const { return false; }
    bool pulse(Button) { return false; }
};
}
#endif
