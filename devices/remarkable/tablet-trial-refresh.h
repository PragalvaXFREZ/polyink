// Refresh timing and opt-in fast refresh for devices/remarkable/tablet-trial.cpp.
//
// Timing (all modes): aggregate numbers only (count, median, 90th percentile, max), never positions, so no
// handwriting reaches the log. Every number ends where the app hands a frame to the e-paper backend
// (QQuickWindow::frameSwapped). The panel's waveform runs after that, so fast frames with a slow panel
// point to the waveform, and slow frames point to QML or rendering.
//   evdev->read   kernel timestamp of a Marker report to the moment the app reads it (event-loop backlog)
//   handler       time inside one delivered mouse event (QML input handling)
//   input->swap   first input after the previous frame to the next frameSwapped (an upper bound: an input
//                 that changes nothing on screen is charged to the next frame)
//   frame         start of a frame (afterAnimating or beforeSynchronizing) to frameSwapped
//
// Fast refresh (JP_FAST_INK, --physical-display only). Evidence from the firmware-matched SDK's
// libqsgepaper.so (OS 6.0.112), from its exported symbols, moc tables and disassembly:
//   - EPScreenMode / EPScreenModeItem::Mode keys: Pen 0, Mono 1, Animation 2, UI 3, Content 4, Sleep 5,
//     Overlay 6. EPScreenModeMap::uiScreenMode, the mode for every scene area without an EPScreenModeItem,
//     is initialised to 4 (Content), and the mode map's translation table is the identity.
//   - EPFramebufferAcep2::swapBuffers_impl picks a waveform per mode (names from the library's own table:
//     0 INIT, 1 PEN, 2 STANDARD, 3 TEXT, 4 TEXT_GLR, 5 FAST, 6 BEST, 7 A2). Mono uses 3, Animation 7 (A2,
//     1-bit; a whole-screen Animation map refreshes the full panel every frame), Pen goes through
//     sendPenUpdate (PEN). Content and UI depend on EPFB_NO_AUTO_WF and the panel temperature:
//       auto (default, below the threshold): Content -2 and UI -1, resolved in the SWTCON generator:
//         -2 starts at STANDARD (TEXT_GLR when its pixel check allows), -1 starts at FAST and falls back
//         to STANDARD when its pixel check requires it;
//       EPFB_NO_AUTO_WF set: Content 2 (STANDARD), UI 5 (FAST);
//       at or above EPFB_HIGHTEMP_STD_FAST_THRESHOLD: every non-pen area goes out as Content, so a pushed
//         UI mode changes nothing there (the log line includes the temperature for this reason).
//     So a scene without screen-mode items, like Study.qml, starts every refresh at STANDARD; UI is the
//     smallest change that lets the library choose FAST.
//   - EPFramebuffer exposes public slots pushGlobalScreenMode(EPScreenMode) and popGlobalScreenMode().
//     Push copies the current mode map, sets the whole screen to the given mode and adds it to an
//     in-memory stack; swapBuffers uses the top of that stack while it is not empty; pop removes it.
//     Nothing is written to disk or to device settings, and it all ends with the process.
// The framebuffer is reached through the plugin's exported EPFramebuffer::instance() in the already
// loaded libqsgepaper.so (dlopen with RTLD_NOLOAD, so nothing new is loaded), called only after the
// first frame, when the render loop has created it. The slots are called through Qt's metaobject, and
// the mode value is looked up by key name in the library's own metaobject, never hard-coded.
// JP_FAST_INK: pen (default), text-pen, 1 or ui (FAST grayscale), mono, animation. Anything else, or any
// failed step, logs why and keeps the standard refresh.
//
// For text-pen sessions keep Mono under Pen. Standalone pen uses Content on navigation. Restore Pen on
// the first writing contact. Both modes reuse the firmware's normal damage tracking.
#pragma once
#include <QtCore/QByteArray>
#include <QtCore/QElapsedTimer>
#include <QtCore/QMetaEnum>
#include <QtCore/QMetaMethod>
#include <QtCore/QMetaObject>
#include <QtCore/QMetaProperty>
#include <QtCore/QObject>
#include <QtCore/QString>
#include <QtCore/QThread>
#include <QtCore/QTimer>
#include <QtCore/QVariant>
#include <QtQuick/QQuickWindow>
#include <dlfcn.h>
#include <link.h>
#include <sys/time.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <vector>

namespace refresh {

// One timing series: samples in milliseconds for the current period and for the whole run.
struct Series {
    const char *name;
    std::vector<float> period, total;
    explicit Series(const char *n) : name(n) {}
    void add(double ms) {
        if (ms < 0 || ms > 60000) return;  // clock mismatch or a stall long past any trial interest
        if (period.size() < 20000) period.push_back(float(ms));
        if (total.size() < 200000) total.push_back(float(ms));
    }
    static QByteArray summary(const char *name, std::vector<float> v) {
        if (v.empty()) return QByteArray(name) + " -";
        std::sort(v.begin(), v.end());
        auto at = [&](double q) { return v[std::min(v.size() - 1, size_t(q * (v.size() - 1) + 0.5))]; };
        char buf[160];
        std::snprintf(buf, sizeof buf, "%s n %zu p50 %.0f p90 %.0f max %.0f ms", name, v.size(), at(0.5), at(0.9),
                      double(v.back()));
        return buf;
    }
};

struct Timing {
    QElapsedTimer clock;
    Series evdev {"evdev->read"}, handler {"handler"}, inputToSwap {"input->swap"}, frame {"frame"};
    qint64 pendingInput = -1, frameStart = -1;  // ns on clock
    long inputs = 0, frames = 0, inputsInFrames = 0;
    QByteArray mode = "standard";

    Timing() { clock.start(); }
    double sinceMs(qint64 ns) const { return (clock.nsecsElapsed() - ns) / 1e6; }

    // An input event is about to be delivered; returns its start for handled().
    qint64 input() {
        const qint64 now = clock.nsecsElapsed();
        if (pendingInput < 0) pendingInput = now;
        ++inputs;
        return now;
    }
    void handled(qint64 start) { handler.add(sinceMs(start)); }
    // tv: the kernel's timestamp of an evdev report (CLOCK_REALTIME, evdev's default clock).
    void evdevReport(const timeval &tv) {
        timeval now;
        gettimeofday(&now, nullptr);
        evdev.add((now.tv_sec - tv.tv_sec) * 1e3 + (now.tv_usec - tv.tv_usec) / 1e3);
    }
    // afterAnimating opens every frame, so it restarts the clock in case a frame ended without a swap.
    void frameBegins(bool restart) { if (restart || frameStart < 0) frameStart = clock.nsecsElapsed(); }
    void swapped() {
        ++frames;
        if (frameStart >= 0) frame.add(sinceMs(frameStart));
        frameStart = -1;
        if (pendingInput >= 0) {
            inputToSwap.add(sinceMs(pendingInput));
            ++inputsInFrames;
            pendingInput = -1;
        }
    }
    void report(bool final) {
        Series *all[] = {&inputToSwap, &frame, &handler, &evdev};
        bool any = false;
        for (Series *s : all) any = any || !(final ? s->total : s->period).empty();
        if (!any) return;
        QByteArray line = final ? "timing (whole run, refresh " : "timing (refresh ";
        line += mode + "): frames " + QByteArray::number(qlonglong(frames)) + ", inputs " +
                QByteArray::number(qlonglong(inputs));
        for (Series *s : all) line += "; " + Series::summary(s->name, final ? s->total : s->period);
        std::fprintf(stderr, "%s\n", line.constData());
        for (Series *s : all) s->period.clear();
    }
};

inline Timing &timing() {
    static Timing t;
    return t;
}

static int findPlugin(dl_phdr_info *info, size_t, void *out) {
    const char *name = info->dlpi_name;
    const size_t n = name ? std::strlen(name) : 0, k = std::strlen("/libqsgepaper.so");
    if (n >= k && std::strcmp(name + n - k, "/libqsgepaper.so") == 0) {
        *static_cast<QByteArray *>(out) = name;
        return 1;
    }
    return 0;
}

class FastInk {
public:
    QObject *fb = nullptr;
    int popIndex = -1, pushIndex = -1, penMode = -1;
    bool monoPages = false;
    bool navigating = false;
    bool pushed = false;
    QByteArray modeName;

    // Diagnostics for the log, in either refresh mode. Reads only.
    static QByteArray sceneDefault() {
        void *h = pluginHandle();
        if (!h) return "unknown (libqsgepaper not loaded)";
        auto *ui = static_cast<const int *>(dlsym(h, "_ZN15EPScreenModeMap12uiScreenModeE"));
        const QMetaEnum modes = itemModes(h);
        if (!ui) return "unknown";
        const char *key = modes.isValid() ? modes.valueToKey(*ui) : nullptr;
        return QByteArray(key ? key : "?") + " (" + QByteArray::number(*ui) + ")";
    }

    // Returns false with *why set when the fast refresh could not be turned on; nothing changed then.
    bool enable(const QByteArray &request, QByteArray *why) {
        const QByteArray r = request.trimmed().toLower();
        if (r == "1" || r == "ui") modeName = "UI";
        else if (r == "pen" || r == "text-pen") modeName = "Pen";
        else if (r == "mono") modeName = "Mono";
        else if (r == "animation") modeName = "Animation";
        else { *why = "unknown JP_FAST_INK value (use text-pen, pen, ui, mono or animation)"; return false; }

        void *h = pluginHandle();
        QObject *candidate = framebuffer(why);
        if (!candidate) return false;
        const QMetaObject *mo = candidate->metaObject();
        const int push = mo->indexOfMethod("pushGlobalScreenMode(EPScreenMode)");
        const int pop = mo->indexOfMethod("popGlobalScreenMode()");
        if (push < 0 || pop < 0 || mo->method(push).methodType() != QMetaMethod::Slot ||
            mo->method(pop).methodType() != QMetaMethod::Slot) {
            *why = "EPFramebuffer has no pushGlobalScreenMode(EPScreenMode)/popGlobalScreenMode() slots";
            return false;
        }
        const QMetaType param = mo->method(push).parameterMetaType(0);
        if (param.isValid() && param.sizeOf() != qsizetype(sizeof(int))) {
            *why = "EPScreenMode is not int-sized";
            return false;
        }
        // The value by key name: from the parameter's own enum when Qt knows it, else from
        // EPScreenModeItem::Mode, whose keys and values match EPScreenMode in this library.
        int value = -1;
        QByteArray source;
        if (const QMetaObject *enclosing = param.isValid() ? param.metaObject() : nullptr) {
            const int e = enclosing->indexOfEnumerator("EPScreenMode");
            if (e >= 0) {
                bool ok = false;
                value = enclosing->enumerator(e).keyToValue(modeName.constData(), &ok);
                if (!ok) value = -1;
                else source = QByteArray(enclosing->className()) + "::EPScreenMode";
            }
        }
        if (value < 0) {
            const QMetaEnum modes = itemModes(h);
            bool ok = false;
            if (modes.isValid()) value = modes.keyToValue(modeName.constData(), &ok);
            if (!ok) value = -1;
            else source = "EPScreenModeItem::Mode";
        }
        if (value < 0 || value > 6) { *why = "screen mode " + modeName + " not found in the library's metaobjects"; return false; }

        // The base mode stays on the stack during navigation. A writing
        // contact adds Pen above it and the next page turn removes only Pen.
        if (r == "text-pen") {
            bool found = false;
            const auto modes = itemModes(h);
            int mono = modes.isValid() ? modes.keyToValue("Mono", &found) : -1;
            if (!found) { *why = "Mono page mode unavailable"; return false; }
            void *args[] = {nullptr, &mono};
            QMetaObject::metacall(candidate, QMetaObject::InvokeMetaMethod, push, args);
            monoPages = true;
        }
        fb = candidate;
        popIndex = pop;
        pushIndex = push;
        penMode = value;
        navigating = modeName == "Pen";
        if (!navigating) {
            void *args[] = {nullptr, &penMode};
            QMetaObject::metacall(candidate, QMetaObject::InvokeMetaMethod, push, args);
            pushed = true;
        }
        std::fprintf(stderr, "refresh: fast ink on, requested screen mode %s (%d, from %s); %s\n", modeName.constData(),
                     value, source.constData(), facts().constData());
        return true;
    }

    void pageMode() {
        if (!pushed || modeName != "Pen") return;
        void *args[] = {nullptr};
        QMetaObject::metacall(fb, QMetaObject::InvokeMetaMethod, popIndex, args);
        pushed = false;
        navigating = true;
    }
    void writingMode() {
        if (!navigating) return;
        void *args[] = {nullptr, &penMode};
        QMetaObject::metacall(fb, QMetaObject::InvokeMetaMethod, pushIndex, args);
        navigating = false;
        pushed = true;
    }

    void disable() {
        navigating = false;
        void *args[] = {nullptr};
        if (pushed) QMetaObject::metacall(fb, QMetaObject::InvokeMetaMethod, popIndex, args);
        if (monoPages) QMetaObject::metacall(fb, QMetaObject::InvokeMetaMethod, popIndex, args);
        pushed = monoPages = false;
    }

    // The render loop's framebuffer, or null with *why set. Only valid after the first frame.
    static QObject *framebuffer(QByteArray *why) {
        void *h = pluginHandle();
        if (!h) { *why = "libqsgepaper.so is not loaded"; return nullptr; }
        auto instance = reinterpret_cast<QObject *(*)()>(dlsym(h, "_ZN13EPFramebuffer8instanceEv"));
        if (!instance) { *why = "EPFramebuffer::instance() not exported"; return nullptr; }
        QObject *candidate = instance();
        if (!candidate || std::strcmp(candidate->metaObject()->className(), "EPFramebuffer") != 0) {
            *why = "EPFramebuffer::instance() returned no EPFramebuffer";
            return nullptr;
        }
        return candidate;
    }

private:
    static void *pluginHandle() {
        QByteArray path;
        dl_iterate_phdr(findPlugin, &path);
        if (path.isEmpty()) return nullptr;
        // RTLD_NOLOAD: only a handle to the copy Qt already loaded. The extra reference is never dropped,
        // as the plugin stays loaded for the life of the process anyway.
        return dlopen(path.constData(), RTLD_NOW | RTLD_NOLOAD);
    }
    static QMetaEnum itemModes(void *h) {
        auto *item = static_cast<const QMetaObject *>(dlsym(h, "_ZN16EPScreenModeItem16staticMetaObjectE"));
        if (!item) return QMetaEnum();
        const int e = item->indexOfEnumerator("Mode");
        return e >= 0 ? item->enumerator(e) : QMetaEnum();
    }
    // Backend, temperature and FastGrayscale capability, read through the metaobject.
    QByteArray facts() const {
        QByteArray out;
        const QMetaObject *mo = fb->metaObject();
        const int b = mo->indexOfProperty("backend");
        if (b >= 0) {
            const QMetaProperty p = mo->property(b);
            const QVariant v = p.read(fb);
            const char *key = p.isEnumType() ? p.enumerator().valueToKey(v.toInt()) : nullptr;
            out += "backend " + (key ? QByteArray(key) : v.toString().toLatin1());
        }
        const int t = mo->indexOfProperty("temperature");
        if (t >= 0) out += ", temperature " + mo->property(t).read(fb).toString().toLatin1();
        const int has = mo->indexOfMethod("hasCapability(Capability)");
        const int c = mo->indexOfEnumerator("Capability");
        if (has >= 0 && c >= 0 && mo->method(has).returnMetaType() == QMetaType::fromType<bool>()) {
            bool ok = false;
            int cap = mo->enumerator(c).keyToValue("FastGrayscale", &ok);
            if (ok) {
                bool result = false;
                void *args[] = {&result, &cap};
                QMetaObject::metacall(fb, QMetaObject::InvokeMetaMethod, has, args);
                out += QByteArray(", FastGrayscale ") + (result ? "yes" : "no");
            }
        }
        return out.isEmpty() ? QByteArray("no framebuffer facts") : out;
    }
};

class PageTurns {
public:
    QQuickWindow *win;
    FastInk &ink;
    QString key;
    bool seen = false;
    long changes = 0;

    PageTurns(QQuickWindow *window, FastInk &mode) : win(window), ink(mode) {}

    void frameStarting() {
        if (QThread::currentThread() != win->thread()) return;
        const QString now = win->property("screenKey").toString();
        if (seen && now != key) {
            ++changes;
            ink.pageMode();
        }
        seen = true;
        key = now;
    }
};

}  // namespace refresh
