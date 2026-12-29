#include "../core/guide/guide_model.h"
#include <cassert>
int main() {
    nexus::GuideModel model;
    assert(!model.canRender());
    model.observe(nexus::GuideOpen);
    assert(!model.canRender());
    model.configure(true,true,true);
    model.observe(nexus::GuideOpen);
    assert(!model.canRender());
    model.configure(true,true,false);
    assert(!model.canRender());
    model.observe(nexus::GuideOpen);
    assert(model.canRender());
    model.observe(nexus::GuideClosed);
    assert(!model.canRender());
    model.disable();
    assert(!model.canRender());
    return 0;
}
