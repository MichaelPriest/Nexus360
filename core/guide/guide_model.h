#ifndef NEXUS_GUIDE_MODEL_H
#define NEXUS_GUIDE_MODEL_H
namespace nexus {
enum GuideVisibility { GuideUnknown, GuideClosed, GuideOpen };
enum GuideMode { GuideRemoteOnly, GuideNativeObserved, GuideExtensionReady };
class GuideModel {
    GuideVisibility visibility_;
    GuideMode mode_;
public:
    GuideModel(): visibility_(GuideUnknown), mode_(GuideRemoteOnly) {}
    void configure(bool kernelVerified, bool uiVerified, bool conflict) {
        mode_ = (!conflict && kernelVerified && uiVerified) ? GuideExtensionReady : GuideRemoteOnly;
        visibility_ = GuideUnknown;
    }
    void observe(GuideVisibility value) {
        visibility_ = value;
        if (mode_ != GuideExtensionReady)
            mode_ = value == GuideUnknown ? GuideRemoteOnly : GuideNativeObserved;
    }
    void disable() { mode_ = GuideRemoteOnly; visibility_ = GuideUnknown; }
    bool canRender() const { return mode_ == GuideExtensionReady && visibility_ == GuideOpen; }
    GuideVisibility visibility() const { return visibility_; }
    GuideMode mode() const { return mode_; }
};
}
#endif
