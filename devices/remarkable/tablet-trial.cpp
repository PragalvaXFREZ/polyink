// Interactive Study.qml for a supervised trial on the Paper Pro display, with an Exit to notebooks button.
// tablet-study.cpp stays the offscreen-only renderer. This launcher picks its platform from its mode
// argument alone; QT_QPA_PLATFORM and Qt's -platform option are always overridden.
//
// Scale: the e-paper scene graph backend (libqsgepaper) draws QWindow::geometry() and ignores the device
// pixel ratio, so QT_SCALE_FACTOR=2 drew an 810 x 1080 scene into the panel's top-left quarter while input
// was mapped at scale 2. Every Qt scale variable is cleared here and the window covers the native
// 1620 x 2160 panel at scale 1. Study.qml sizes itself from its width (its `u` unit), so it fills the panel.
//
// Usage: tablet-trial MODE study-data.json Study.qml [--heartbeat FILE] [--max-seconds N]
//                     [--marker DEVICE [--marker-map auto|swap|noswap[,flipx][,flipy]]]
// Modes:
//   --selftest          offscreen at 1620 x 2160. Writes with mouse and synthetic Marker events, erases with the
//                       synthetic Marker tail and writes again, checks that touch on the writing area is ignored
//                       while a Marker is in use, taps Exit over the zoom overlay and expects a clean exit.
//   --offscreen         offscreen at 1620 x 2160, idle until Exit or --max-seconds.
//   --physical-display  e-paper panel. Refuses while Xochitl runs and requires --heartbeat and --max-seconds,
//                       so only the supervisor (tablet-trial-run) can start it.
// Exit codes: 0 Exit to notebooks, 2 usage, 3 data, 4 platform, 5 QML, 6 self-test failed, 7 QML warnings,
//             10 panel not at native scale, 11 time limit, 12 Xochitl running, 13 Marker device unusable,
//             14 JP_STORE unusable. SIGTERM saves pending ink, then ends the process by that signal (status 143).
//
// Ink storage (tablet-trial-store.h): QML gets `inkStore` with load(key) and save(key, value). JP_STORE=/abs/dir
// keeps it as one JSON file per key, written atomically by a worker thread and flushed on Exit, the time limit
// and SIGTERM. Unset, ink stays in memory. The self-test never touches JP_STORE; it checks a disk roundtrip in a
// temporary directory under the working directory and removes it.
//
// Refresh (tablet-trial-refresh.h): aggregate input and frame timing goes to stderr every 10 s and at the
// end, never with positions. JP_FAST_INK=text-pen|1|ui|pen|mono|animation asks libqsgepaper for a faster global
// screen mode on --physical-display; any failure keeps the standard refresh. Without it the scene refreshes
// in the library's default Content mode. The optional text-pen session places Mono under Pen, so navigation returns
// to the text waveform. Both modes use backend damage tracking.
#include <QtCore/QDir>
#include <QtCore/QElapsedTimer>
#include <QtCore/QFile>
#include "tablet-course.h"
#include <QtCore/QSocketNotifier>
#include <QtCore/QTemporaryDir>
#include <QtCore/QTimer>
#include <QtCore/QUrl>
#include <QtGui/QFont>
#include <QtGui/QGuiApplication>
#include <QtGui/QMouseEvent>
#include <QtGui/QPointingDevice>
#include <QtGui/QScreen>
#include <QtGui/qpa/qwindowsysteminterface.h>
#include <QtQml/QQmlAbstractUrlInterceptor>
#include <QtQml/QQmlApplicationEngine>
#include <QtQml/QQmlComponent>
#include <QtQml/QQmlContext>
#include <QtQml/QQmlExpression>
#include <QtQuick/QQuickItem>
#include <QtQuick/QQuickWindow>
#include <linux/input.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <csignal>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include "tablet-trial-refresh.h"
#include "tablet-trial-store.h"

static QStringList qmlWarnings;

static int fail(int code, const char *why) {
    std::fprintf(stderr, "tablet-trial: %s\n", why);
    return code;
}

static void onMessage(QtMsgType type, const QMessageLogContext &ctx, const QString &msg) {
    std::fprintf(stderr, "%s\n", msg.toLocal8Bit().constData());
    if (type != QtDebugMsg && (msg.contains(".qml") || QString::fromLatin1(ctx.file).contains(".qml")))
        qmlWarnings << msg;
}

// Study.qml loads only local files. Anything else is refused, so the trial cannot reach the network.
struct LocalOnly : QQmlAbstractUrlInterceptor {
    QUrl intercept(const QUrl &url, DataType) override {
        if (url.isEmpty() || url.isLocalFile() || url.scheme() == QLatin1String("qrc")) return url;
        std::fprintf(stderr, "tablet-trial: refused non-local URL %s\n", qPrintable(url.toString()));
        return QUrl::fromLocalFile(QStringLiteral("/nonexistent/network-refused"));
    }
};

// SIGTERM only writes to this pipe; the event loop does the rest.
static int termPipe[2] = {-1, -1};
static void onTerm(int) {
    const char c = 1;
    (void)!::write(termPipe[1], &c, 1);
}

static bool xochitlRunning() {
    for (const QString &pid : QDir(QStringLiteral("/proc")).entryList(QDir::Dirs)) {
        QFile comm(QStringLiteral("/proc/%1/comm").arg(pid));
        if (comm.open(QIODevice::ReadOnly) && comm.readAll().trimmed() == "xochitl") return true;
    }
    return false;
}

// isVisible() is the effective visibility, so items inside a hidden overlay are not found.
static QQuickItem *findItem(QQuickItem *item, const QString &name) {
    if (item->isVisible() && item->objectName() == name) return item;
    for (auto *child : item->childItems())
        if (auto *found = findItem(child, name)) return found;
    return nullptr;
}

static QRectF sceneRect(QQuickItem *item) {
    return item ? item->mapRectToScene(QRectF(0, 0, item->width(), item->height())) : QRectF();
}

// The innermost named item under a scene point, for the contact log.
static QString nameAt(QQuickItem *root, QPointF p) {
    QString name = QStringLiteral("window");
    for (QQuickItem *item = root; item;) {
        if (!item->objectName().isEmpty()) name = item->objectName();
        item = item->childAt(item->mapFromScene(p).x(), item->mapFromScene(p).y());
    }
    return name;
}

static void sendMouse(QQuickWindow *w, QEvent::Type type, QPointF p, Qt::MouseButtons buttons) {
    const Qt::MouseButton button = type == QEvent::MouseMove ? Qt::NoButton : Qt::LeftButton;
    QMouseEvent ev(type, p, w->mapToGlobal(p), button, buttons, Qt::NoModifier);
    const qint64 start = refresh::timing().input();
    QCoreApplication::sendEvent(w, &ev);
    refresh::timing().handled(start);
}

// Reads the Marker's evdev node and turns contact into mouse press, move and release on the window.
// The stock e-paper platform delivers touch only. On the Paper Pro ("Elan marker input", ABS_X 0..11180,
// ABS_Y 0..15340) the digitiser's origin and axes match the portrait panel, so auto mapping does not swap
// or flip. The first contacts are logged raw, mapped and with the item they land on.
//
// Marker Plus tail: the Elan node reports BTN_TOOL_RUBBER (key capabilities 1c03 0 0 0 0 0: BTN_TOUCH,
// BTN_TOOL_PEN, BTN_TOOL_RUBBER, BTN_STYLUS, BTN_STYLUS2). A contact keeps the tool it started with. A tail
// contact sets Study.qml's root `erasing` before its press and clears it after its release, so the same
// mouse press, move and release erase instead of ink. The tail never reaches a control: a tail contact
// that starts off the writing area, or a tail on a Study.qml without `erasing`, is swallowed until it lifts.
// A switch between tip and tail, or the tail leaving range, during a contact releases it there and waits for
// a lift. The tip keeps writing without BTN_TOOL_PEN, as some digitisers never report it.
// Kernel buffer overruns (SYN_DROPPED) are resynchronised from the device state.
struct Marker : QObject {
    enum Tool { None, Pen, Rubber };
    QQuickWindow *win;
    int fd = -1;
    int minX = 0, maxX = 1, minY = 0, maxY = 1;
    bool swap = false, flipX = false, flipY = false;
    int x = 0, y = 0;
    bool touching = false, moved = false, penIn = false, rubberIn = false, dropping = false;
    bool held = false;      // the current contact is swallowed until it lifts
    Tool stroke = None;     // the tool of the contact being delivered as mouse events
    const bool canErase;    // Study.qml has a root `erasing` property
    int strokes = 0, erases = 0, swallowed = 0, moves = 0;
    QElapsedTimer clock;
    qint64 lastEvent = -1000000;  // ms on clock
    std::function<void(QPointF)> penContact;
    std::function<void()> arrived;            // the pen came near the screen
    std::function<bool(QPointF)> erasable;    // a scene point on the writing area

    explicit Marker(QQuickWindow *w)
        : win(w), canErase(w->metaObject()->indexOfProperty("erasing") >= 0) { clock.start(); }

    bool inRange() const { return penIn || rubberIn; }
    void outOfRange() { penIn = rubberIn = false; }
    // Digitisers that never report a tool bit write as the tip.
    Tool tool() const { return rubberIn ? Rubber : Pen; }

    // Pen near the screen: in range, in contact, or active in the last 600 ms (covers digitisers that never
    // report BTN_TOOL_PEN and a stuck in-range flag both, as the timeout still ends it).
    bool near() const {
        const qint64 idle = clock.elapsed() - lastEvent;
        return idle < 600 || ((inRange() || touching) && idle < 5000);
    }

    bool configure(const QString &spec) {
        bool autoSwap = true;
        for (const QString &part : spec.split(QLatin1Char(','), Qt::SkipEmptyParts)) {
            if (part == QLatin1String("auto")) autoSwap = true;
            else if (part == QLatin1String("swap")) { autoSwap = false; swap = true; }
            else if (part == QLatin1String("noswap")) { autoSwap = false; swap = false; }
            else if (part == QLatin1String("flipx")) flipX = true;
            else if (part == QLatin1String("flipy")) flipY = true;
            else return false;
        }
        // A digitiser wider than tall on a portrait window is assumed to be rotated by 90 degrees.
        if (autoSwap) swap = (maxX - minX) > (maxY - minY);
        return true;
    }

    bool open(const QString &path) {
        fd = ::open(QFile::encodeName(path).constData(), O_RDONLY | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0) return false;
        input_absinfo ax {}, ay {};
        if (ioctl(fd, EVIOCGABS(ABS_X), &ax) < 0 || ioctl(fd, EVIOCGABS(ABS_Y), &ay) < 0) return false;
        minX = ax.minimum; maxX = ax.maximum; minY = ay.minimum; maxY = ay.maximum;
        if (maxX <= minX || maxY <= minY) return false;
        auto *notifier = new QSocketNotifier(fd, QSocketNotifier::Read, this);
        connect(notifier, &QSocketNotifier::activated, this, [this] {
            input_event ev[64];
            ssize_t n;
            while ((n = ::read(fd, ev, sizeof ev)) > 0)
                for (ssize_t i = 0; i < n / ssize_t(sizeof *ev); ++i) {
                    if (ev[i].type == EV_SYN && ev[i].code == SYN_REPORT) refresh::timing().evdevReport(ev[i].time);
                    feed(ev[i].type, ev[i].code, ev[i].value);
                }
        });
        return true;
    }

    QPointF mapRaw(int rx, int ry) const {
        double nx = double(rx - minX) / (maxX - minX), ny = double(ry - minY) / (maxY - minY);
        if (swap) std::swap(nx, ny);
        if (flipX) nx = 1 - nx;
        if (flipY) ny = 1 - ny;
        return QPointF(nx * win->width(), ny * win->height());
    }
    QPointF map() const { return mapRaw(x, y); }

    void feed(int type, int code, int value) {
        if (type == EV_SYN && code == SYN_DROPPED) { dropping = true; return; }
        // After an overrun the kernel's events up to the next report are incomplete: drop them and read the
        // device state instead.
        if (dropping) {
            if (type == EV_SYN && code == SYN_REPORT) { dropping = false; resync(); flush(); }
            return;
        }
        if (type == EV_ABS && code == ABS_X) { x = value; moved = true; }
        else if (type == EV_ABS && code == ABS_Y) { y = value; moved = true; }
        else if (type == EV_KEY && code == BTN_TOUCH) touching = value;
        else if (type == EV_KEY && code == BTN_TOOL_PEN) penIn = value;
        else if (type == EV_KEY && code == BTN_TOOL_RUBBER) rubberIn = value;
        else if (type == EV_SYN && code == SYN_REPORT) flush();
    }

    void resync() {
        std::fprintf(stderr, "marker: events dropped, resynchronising\n");
        if (fd < 0) return;
        unsigned char keys[KEY_MAX / 8 + 1] = {};
        if (ioctl(fd, EVIOCGKEY(sizeof keys), keys) >= 0) {
            auto bit = [&](int c) { return bool((keys[c / 8] >> (c % 8)) & 1); };
            touching = bit(BTN_TOUCH);
            penIn = bit(BTN_TOOL_PEN);
            rubberIn = bit(BTN_TOOL_RUBBER);
        }
        input_absinfo a {};
        if (ioctl(fd, EVIOCGABS(ABS_X), &a) >= 0) x = a.value;
        if (ioctl(fd, EVIOCGABS(ABS_Y), &a) >= 0) y = a.value;
        moved = true;
    }

    void begin(QPointF p, Tool t) {
        if (t == Rubber) {
            const bool onWriting = canErase && erasable && erasable(p);
            if (erases + swallowed < 3 && !win->property("setupOpen").toBool())
                std::fprintf(stderr, "marker: tail contact raw %d,%d mapped %.0f,%.0f on %s%s\n", x, y, p.x(), p.y(),
                             qPrintable(nameAt(win->contentItem(), p)),
                             onWriting ? "" : canErase ? ", off the writing area, ignored" : ", no erasing in Study.qml, ignored");
            if (!onWriting) { held = true; ++swallowed; return; }
            ++erases;
            win->setProperty("erasing", true);  // before the press, so the press already erases
        } else if (strokes < 3 && !win->property("setupOpen").toBool()) {
            std::fprintf(stderr, "marker: contact raw %d,%d mapped %.0f,%.0f on %s\n", x, y, p.x(), p.y(),
                         qPrintable(nameAt(win->contentItem(), p)));
        }
        if (t == Pen) {
            if (penContact) penContact(p);
            ++strokes;
        }
        stroke = t;
        sendMouse(win, QEvent::MouseButtonPress, p, Qt::LeftButton);
    }

    void end(QPointF p) {
        const Tool t = stroke;
        stroke = None;
        sendMouse(win, QEvent::MouseButtonRelease, p, Qt::NoButton);
        if (t == Rubber) win->setProperty("erasing", false);  // after the release has been handled
    }

    void flush() {
        const bool wasNearBefore = near();
        lastEvent = clock.elapsed();
        if (!wasNearBefore && arrived) arrived();
        const QPointF p = map();
        const Tool now = tool();
        if (stroke != None && (!touching || now != stroke)) {
            if (touching) {
                std::fprintf(stderr, "marker: tool changed during contact, released\n");
                held = true;
            }
            end(p);
        } else if (stroke != None && moved) {
            ++moves;
            sendMouse(win, QEvent::MouseMove, p, Qt::LeftButton);
        }
        if (!touching) held = false;
        else if (stroke == None && !held) begin(p, now);
        moved = false;
    }
};

// Counts pointer input by source and keeps the hand from writing while a Marker is in use: with a Marker,
// a touch sequence is dropped whole if it starts on the writing area or while the pen is near, and a
// touch already under way is cancelled when the pen arrives. Touch on the Exit button always passes.
// A finger pressed and lifted on Exit leaves the session here, whatever else is touching the screen.
struct InputGuard : QObject {
    QQuickWindow *win;
    QQuickItem *exitButton = nullptr;
    Marker *marker = nullptr;  // null: no Marker, touch writes as before
    std::function<void()> exitRequested;
    std::function<void()> controlContact;
    int touches = 0, mice = 0, tablets = 0, blocked = 0, logged = 0;
    bool blocking = false, live = false, liveOnExit = false, mouseBlocked = false;
    QList<int> onExitIds;  // touch points pressed on Exit
    const QPointingDevice *touchDevice = nullptr;

    explicit InputGuard(QQuickWindow *w) : win(w) {}

    static bool hitsWritingSurface(QQuickItem *item, QPointF p) {
        if (!item->isVisible()) return false;
        const bool inside = item->contains(item->mapFromScene(p));
        if (!inside && item->clip()) return false;
        if (item->property("writingSurface").toBool()) return inside;
        for (auto *child : item->childItems())
            if (hitsWritingSurface(child, p)) return true;
        return false;
    }

    bool onWriting(QPointF p) const {
        auto *root = win->contentItem();
        if (auto *note = findItem(root, QStringLiteral("note")); sceneRect(note).contains(p)) return false;
        if (auto *zoom = findItem(root, QStringLiteral("zoomInk"))) return sceneRect(zoom).contains(p);
        return hitsWritingSurface(root, p);
    }

    void penArrived() {
        if (live && !liveOnExit && touchDevice) {
            std::fprintf(stderr, "guard: Marker near, cancelling touch\n");
            QWindowSystemInterface::handleTouchCancelEvent<QWindowSystemInterface::SynchronousDelivery>(win, touchDevice);
            live = false;
            blocking = true;
            ++blocked;
        }
    }

    bool onExit(QPointF p) const { return exitButton && exitButton->isVisible() && sceneRect(exitButton).contains(p); }

    void watchExit(QTouchEvent *t) {
        for (const QEventPoint &pt : t->points()) {
            if (pt.state() == QEventPoint::State::Pressed && onExit(pt.scenePosition())) onExitIds << pt.id();
            else if (pt.state() == QEventPoint::State::Released && onExitIds.removeAll(pt.id()) &&
                     onExit(pt.scenePosition()) && exitRequested) {
                std::fprintf(stderr, "touch: Exit lifted\n");
                exitRequested();
            }
        }
        if (t->type() == QEvent::TouchCancel || t->type() == QEvent::TouchEnd) onExitIds.clear();
    }

    bool eventFilter(QObject *, QEvent *e) override {
        if (e->type() == QEvent::TouchBegin || e->type() == QEvent::TouchUpdate || e->type() == QEvent::TouchEnd ||
            e->type() == QEvent::TouchCancel) {
            refresh::timing().input();
            watchExit(static_cast<QTouchEvent *>(e));
        }
        switch (e->type()) {
        case QEvent::TouchBegin: {
            auto *t = static_cast<QTouchEvent *>(e);
            ++touches;
            touchDevice = t->pointingDevice();
            const QPointF p = t->points().isEmpty() ? QPointF() : t->points().first().scenePosition();
            const bool exitAt = onExit(p);
            blocking = marker && !exitAt && (marker->near() || onWriting(p));
            // Neither key labels nor coordinates belong in the log during name entry.
            if (logged++ < 3 && !win->property("setupOpen").toBool())
                std::fprintf(stderr, "touch: begin %.0f,%.0f on %s%s\n", p.x(), p.y(),
                             qPrintable(nameAt(win->contentItem(), p)), blocking ? ", ignored" : "");
            if (blocking) { ++blocked; e->accept(); return true; }
            if (marker && controlContact) controlContact();
            live = true;
            liveOnExit = exitAt;
            return false;
        }
        case QEvent::TouchUpdate:
            if (blocking) e->accept();
            return blocking;
        case QEvent::TouchEnd:
        case QEvent::TouchCancel: {
            const bool drop = blocking;
            blocking = live = liveOnExit = false;
            if (drop) e->accept();
            return drop;
        }
        case QEvent::MouseButtonPress:
        case QEvent::MouseMove:
        case QEvent::MouseButtonRelease: {
            // Mouse events Qt made from a touch it was not given: held to the same rule as the touch, decided
            // at the press and kept until the release, so a press that went through never loses its release.
            auto *m = static_cast<QMouseEvent *>(e);
            if (e->type() == QEvent::MouseButtonPress) ++mice;
            if (!marker || m->source() == Qt::MouseEventNotSynthesized) break;
            if (e->type() == QEvent::MouseButtonPress)
                mouseBlocked = !onExit(m->scenePosition()) &&
                               (blocking || marker->near() || onWriting(m->scenePosition()));
            const bool drop = mouseBlocked;
            if (e->type() == QEvent::MouseButtonRelease) mouseBlocked = false;
            if (drop) { e->accept(); return true; }
            break;
        }
        case QEvent::TabletPress: ++tablets; break;
        default: break;
        }
        return false;
    }
};

int main(int argc, char **argv) {
    if (argc < 4) return fail(2, "usage: tablet-trial --selftest|--offscreen|--physical-display data.json Study.qml [options]");
    const QByteArray mode = argv[1];
    const bool physical = mode == "--physical-display", selftest = mode == "--selftest";
    if (!physical && !selftest && mode != "--offscreen") return fail(2, "unknown mode");
    const QString dataPath = QString::fromLocal8Bit(argv[2]);
    const QUrl qml = QUrl::fromLocalFile(QString::fromLocal8Bit(argv[3]));
    QString heartbeatPath, markerPath, markerMap = QStringLiteral("auto");
    int maxSeconds = 0;
    for (int i = 4; i < argc; ++i) {
        const QByteArray opt = argv[i];
        if (i + 1 >= argc) return fail(2, "option without value");
        const QString value = QString::fromLocal8Bit(argv[++i]);
        if (opt == "--heartbeat") heartbeatPath = value;
        else if (opt == "--max-seconds") maxSeconds = value.toInt();
        else if (opt == "--marker") markerPath = value;
        else if (opt == "--marker-map") markerMap = value;
        else return fail(2, "unknown option");
    }
    if (physical && (heartbeatPath.isEmpty() || maxSeconds <= 0 || maxSeconds > 3600))
        return fail(2, "--physical-display needs --heartbeat and --max-seconds up to 3600");
    if (physical && xochitlRunning()) return fail(12, "Xochitl is running; refusing to claim the display");

    // The platform comes from the mode only. Qt's own -platform argument is never passed through.
    qputenv("QT_QPA_PLATFORM", physical ? "epaper" : "offscreen");
    qputenv("QT_QUICK_BACKEND", physical ? "epaper" : "software");
    qunsetenv("QT_QPA_PLATFORM_PLUGIN_PATH");
    qunsetenv("QT_QPA_GENERIC_PLUGINS");
    // Native pixels only: libqsgepaper ignores the device pixel ratio, so any Qt scaling misplaces the scene.
    for (const char *var : {"QT_SCALE_FACTOR", "QT_SCREEN_SCALE_FACTORS", "QT_AUTO_SCREEN_SCALE_FACTOR",
                            "QT_ENABLE_HIGHDPI_SCALING", "QT_SCALE_FACTOR_ROUNDING_POLICY", "QT_USE_PHYSICAL_DPI"})
        qunsetenv(var);
    // AA_SynthesizeMouseForUnhandledTouchEvents stays on: without it Qt Quick's MouseAreas ignore finger taps.
    qInstallMessageHandler(onMessage);
    QElapsedTimer startup;
    startup.start();
    int qtArgc = 1;
    QGuiApplication app(qtArgc, argv);
    const QString platform = QGuiApplication::platformName();
    if (platform != QLatin1String(physical ? "epaper" : "offscreen")) return fail(4, "unexpected platform");

    // Panel: 1620 x 2160 pixels at scale 1. Offscreen runs use the same window size.
    QScreen *screen = QGuiApplication::primaryScreen();
    const QRect geo = screen->geometry();
    const qreal dpr = screen->devicePixelRatio();
    std::printf("platform %s, Qt %s, screen %dx%d, dpr %.3g, %.0fx%.0f mm\n", qPrintable(platform), qVersion(),
                geo.width(), geo.height(), dpr, screen->physicalSize().width(), screen->physicalSize().height());
    std::fflush(stdout);
    if (std::abs(dpr - 1) > 0.01) return fail(10, "screen is scaled; expected device pixel ratio 1");
    if (physical && (geo.width() < 1200 || geo.height() <= geo.width()))
        return fail(10, "panel is not a native portrait screen");
    if (physical && geo.size() != QSize(1620, 2160))
        std::fprintf(stderr, "tablet-trial: panel is %dx%d, not 1620x2160; filling it anyway\n", geo.width(), geo.height());

    QFile file(dataPath);
    if (!file.open(QIODevice::ReadOnly)) return fail(3, "cannot read data file");
    QFont::insertSubstitution(QStringLiteral("Hiragino Mincho ProN"), QStringLiteral("Noto Sans JP"));

    // Declared before the engine, so the disk outlives QML.
    std::unique_ptr<store::Disk> disk;
    QVariantMap storedTexts;
    const QString storeDir = qEnvironmentVariable("JP_STORE");
    if (storeDir.isEmpty()) {
        std::printf("store: memory only (JP_STORE unset)\n");
    } else if (selftest) {
        std::printf("store: JP_STORE ignored by the self-test; memory only\n");
    } else {
        QByteArray why;
        if (!store::Disk::prepare(storeDir, &why)) return fail(14, why.constData());
        disk = std::make_unique<store::Disk>(QDir::cleanPath(storeDir));
        int skipped = 0;
        storedTexts = disk->readAll(&skipped);
        std::printf("store: %s, %d keys loaded, %d skipped\n", qPrintable(disk->dir()), int(storedTexts.size()), skipped);
    }
    std::fflush(stdout);

    QQmlApplicationEngine engine;
    LocalOnly localOnly;
    engine.addUrlInterceptor(&localOnly);
    if (!loadCourseData(engine, file)) return fail(3, "data file lacks lessons, strokes or strokeCredit");
    auto *ctx = engine.rootContext();
    QString storeError;
    QObject *inkStore = store::create(engine, storedTexts, &storeError);
    if (!inkStore) return fail(5, qPrintable(storeError));
    inkStore->setParent(&engine);
    ctx->setContextProperty("inkStore", inkStore);
    // Saves reach the disk worker from the event loop, after the input event that caused them.
    QTimer storeDrain;
    storeDrain.setSingleShot(true);
    storeDrain.setInterval(0);
    if (disk) {
        QObject::connect(inkStore, SIGNAL(saved()), &storeDrain, SLOT(start()));
        QObject::connect(&storeDrain, &QTimer::timeout, [&] { store::drain(inkStore, *disk); });
    }
    engine.load(qml);
    if (engine.rootObjects().isEmpty()) return fail(5, "Study.qml did not load");
    auto *window = qobject_cast<QQuickWindow *>(engine.rootObjects().first());
    if (!window) return fail(5, "root object is not a window");
    window->setTitle(QStringLiteral("Japanese Paper trial"));
    if (physical) {
        window->setGeometry(geo);
        window->showFullScreen();
    } else {
        window->resize(1620, 2160);
    }

    auto *exitButton = findItem(window->contentItem(), QStringLiteral("navExit"));
    if (!exitButton) return fail(5, "study navigation has no Exit control");

    InputGuard guard(window);
    guard.exitButton = exitButton;
    guard.exitRequested = [&] { app.quit(); };
    window->installEventFilter(&guard);
    Marker marker(window);
    if (!markerPath.isEmpty()) {
        if (!marker.open(markerPath)) return fail(13, "cannot open Marker device");
        if (!marker.configure(markerMap)) return fail(2, "bad --marker-map");
        marker.arrived = [&] { guard.penArrived(); };
        marker.erasable = [&](QPointF p) { return guard.onWriting(p); };
        guard.marker = &marker;
        std::printf("marker %s, x %d..%d, y %d..%d, swap %d, flipx %d, flipy %d, tail %s; touch on the writing area ignored\n",
                    qPrintable(markerPath), marker.minX, marker.maxX, marker.minY, marker.maxY, marker.swap,
                    marker.flipX, marker.flipY, marker.canErase ? "erases" : "ignored (no erasing in Study.qml)");
    }

    // Timing for every mode; fast refresh only on the panel, after the first frame has created the framebuffer.
    refresh::FastInk fastInk;
    refresh::PageTurns pages(window, fastInk);
    guard.controlContact = [&] { fastInk.pageMode(); };
    marker.penContact = [&](QPointF p) {
        if (fastInk.modeName != "Pen") return;
        if (guard.onWriting(p)) fastInk.writingMode();
        else fastInk.pageMode();
    };
    const QByteArray fastRequest = qgetenv("JP_FAST_INK");
    bool firstFrame = true;
    // The e-paper render loop emits afterAnimating and, through syncSceneGraph, beforeSynchronizing. Checking
    // screenKey in both is idempotent and allows either callback to restore the page mode.
    QObject::connect(window, &QQuickWindow::afterAnimating, window, [&] {
        refresh::timing().frameBegins(true);
        pages.frameStarting();
    }, Qt::DirectConnection);
    QObject::connect(window, &QQuickWindow::beforeSynchronizing, window, [&] {
        refresh::timing().frameBegins(false);
        pages.frameStarting();
    }, Qt::DirectConnection);
    QObject::connect(window, &QQuickWindow::frameSwapped, window, [&] {
        refresh::timing().swapped();
        if (!firstFrame) return;
        firstFrame = false;
        std::fprintf(stderr, "startup: first study frame %lld ms\n", static_cast<long long>(startup.elapsed()));
        if (!physical) {
            if (!fastRequest.isEmpty()) std::fprintf(stderr, "refresh: JP_FAST_INK ignored off the panel\n");
            return;
        }
        // Outside the swap, so the push and the refresh it requests run from the event loop.
        QTimer::singleShot(0, window, [&] {
            std::fprintf(stderr, "refresh: scene default mode %s\n", refresh::FastInk::sceneDefault().constData());
            QByteArray why = "JP_FAST_INK not set";
            if (!fastRequest.isEmpty() && fastInk.enable(fastRequest, &why)) {
                refresh::timing().mode = "fast " + fastInk.modeName;
                if (fastInk.modeName == "Pen") {
                    std::fprintf(stderr, "refresh: %s for pages, Pen for writing\n", fastInk.monoPages ? "Mono (TEXT)" : "Content");
                }
            } else {
                std::fprintf(stderr, "refresh: standard (%s)\n", why.constData());
            }
        });
    }, Qt::DirectConnection);
    QTimer timingReport;
    QObject::connect(&timingReport, &QTimer::timeout, [] { refresh::timing().report(false); });
    timingReport.start(10000);

    int code = -1;
    auto finish = [&](int c, const char *why) {
        if (code >= 0) return;
        code = c;
        fastInk.disable();
        refresh::timing().report(true);
        std::fprintf(stderr, "refresh: %ld screen changes\n", pages.changes);
        std::printf("exit: %s, touch %d (ignored %d), mouse %d, tablet %d, marker strokes %d, erases %d (tail ignored %d)\n",
                    why, guard.touches, guard.blocked, guard.mice, guard.tablets, marker.strokes, marker.erases,
                    marker.swallowed);
        std::fflush(stdout);
        app.exit(c);
    };
    QObject::connect(&app, &QGuiApplication::aboutToQuit, [&] { finish(0, "notebooks"); });

    // SIGTERM (supervisor stop, reload, deadline): leave the event loop, save the ink, then die by the signal.
    bool terminated = false;
    if (::pipe2(termPipe, O_CLOEXEC | O_NONBLOCK) != 0) return fail(4, "cannot create the signal pipe");
    QSocketNotifier termNotifier(termPipe[0], QSocketNotifier::Read);
    QObject::connect(&termNotifier, &QSocketNotifier::activated, [&] {
        char buf[16];
        while (::read(termPipe[0], buf, sizeof buf) > 0) {}
        terminated = true;
        finish(143, "terminated");
    });
    struct sigaction term {};
    term.sa_handler = onTerm;
    sigemptyset(&term.sa_mask);
    term.sa_flags = SA_RESTART;
    sigaction(SIGTERM, &term, nullptr);

    if (maxSeconds > 0) QTimer::singleShot(maxSeconds * 1000, &app, [&] { finish(11, "time limit"); });

    // Heartbeat from the GUI thread: if the event loop stalls, the file stops changing.
    int beats = 0;
    QTimer heartbeat;
    auto beat = [&] {
        QFile f(heartbeatPath);
        if (f.open(QIODevice::WriteOnly | QIODevice::Truncate)) f.write(QByteArray::number(++beats) + '\n');
    };
    if (!heartbeatPath.isEmpty()) {
        QObject::connect(&heartbeat, &QTimer::timeout, beat);
        heartbeat.start(2000);
        beat();
    }

    // Where the window and Exit ended up, for the trial log.
    QTimer::singleShot(500, &app, [&] {
        const QRectF e = sceneRect(exitButton);
        std::printf("window %dx%d, dpr %.3g, exit button %.0f,%.0f %.0fx%.0f\n", window->width(), window->height(),
                    window->effectiveDevicePixelRatio(), e.x(), e.y(), e.width(), e.height());
        std::fflush(stdout);
    });

    // Self-test. Only `ink`, `row0` and the Exit button are required; other checks are skipped when Study.qml
    // lacks the item, so its layout can change without blocking the trial.
    Marker fake(window);
    QPointingDevice touchDevice(QStringLiteral("selftest touch"), 9001, QInputDevice::DeviceType::TouchScreen,
                                QPointingDevice::PointerType::Finger, QInputDevice::Capability::Position, 10, 0);
    auto selfFail = [&](const QString &why) {
        std::fprintf(stderr, "selftest: %s\n", qPrintable(why));
        code = 6;
        app.exit(6);
    };
    if (selftest) {
        QWindowSystemInterface::registerInputDevice(&touchDevice);
        // Disk store roundtrip in a throwaway directory: QML JS values in, a fresh store reads them back.
        QTimer::singleShot(300, &app, [&, selfFail] {
            QTemporaryDir tmp(QDir::currentPath() + QStringLiteral("/jp-store-selftest-XXXXXX"));
            if (!tmp.isValid()) { selfFail(QStringLiteral("cannot create the store test directory")); return; }
            const QString first = QStringLiteral("[[[0.25,0.5],[0.75,1]],[[0.1,0.2],[0.3,0.4],[0.5,0.6]]]");
            const QString second = QStringLiteral("{\"strokes\":[[[0,0],[1,1]]],\"label\":\"\u3046\",\"n\":3,\"ok\":true,\"none\":null}");
            auto eval = [&](QObject *s, const QString &js) {
                QQmlContext scope(engine.rootContext());
                scope.setContextProperty(QStringLiteral("s"), s);
                QQmlExpression e(&scope, nullptr, js);
                const QVariant v = e.evaluate();
                return e.hasError() ? QStringLiteral("error: ") + e.error().toString() : v.toString();
            };
            QString err;
            int files = 0;
            QString got;
            {
                store::Disk d(tmp.path());
                std::unique_ptr<QObject> s(store::create(engine, {}, &err));
                if (!s) { selfFail(err); return; }
                const QString saved = eval(s.get(), QStringLiteral(
                    "[s.save('z0-1', [[[9, 9]]]), s.save('z0-1', %1), s.save('../x/\u3046', %2),"
                    " JSON.stringify(s.load('z0-1')) === JSON.stringify(%1)].join()").arg(first, second));
                if (saved != QLatin1String("true,true,true,true")) { selfFail(QStringLiteral("store save: ") + saved); return; }
                const int drained = store::drain(s.get(), d);
                const bool closed = d.close(5000);
                if (drained != 2 || !closed || d.written() != 2 || d.failed() != 0) {
                    selfFail(QStringLiteral("store did not write two keys: drained %1, closed %2, written %3, failed %4")
                                 .arg(drained).arg(closed).arg(d.written()).arg(d.failed()));
                    return;
                }
                for (const QString &f : QDir(tmp.path()).entryList(QDir::Files | QDir::Hidden)) {
                    if (!f.startsWith(QLatin1Char('k')) || !f.endsWith(QLatin1String(".json"))) {
                        selfFail(QStringLiteral("unexpected file in the store: ") + f); return;
                    }
                    ++files;
                }
            }
            {
                store::Disk d(tmp.path());
                int skipped = 0;
                const QVariantMap texts = d.readAll(&skipped);
                std::unique_ptr<QObject> s(store::create(engine, texts, &err));
                if (!s) { selfFail(err); return; }
                got = eval(s.get(), QStringLiteral(
                    "[JSON.stringify(s.load('z0-1')) === JSON.stringify(%1),"
                    " JSON.stringify(s.load('../x/\u3046')) === JSON.stringify(%2),"
                    " s.load('missing') === null, Array.isArray(s.load('z0-1'))].join()").arg(first, second));
                if (files != 2 || texts.size() != 2 || skipped != 0 || got != QLatin1String("true,true,true,true")) {
                    selfFail(QStringLiteral("store roundtrip: %1 files, %2 keys, %3 skipped, %4")
                                 .arg(files).arg(texts.size()).arg(skipped).arg(got));
                    return;
                }
            }
            tmp.remove();
            std::printf("selftest: store roundtrip of 2 keys in %d files, missing key null\n", files);
            std::fflush(stdout);
        });
        // Navigation: home, then the first lesson, which must be the kana worksheet.
        QTimer::singleShot(500, &app, [&, selfFail] {
            if (code >= 0) return;
            for (const char *js : {"finishSetup('')", "goHome()", "openLesson(0, 0)"}) {
                QQmlExpression e(engine.rootContext(), window, QLatin1String(js));
                e.evaluate();
                if (e.hasError()) { selfFail(QLatin1String(js) + QStringLiteral(" failed: ") + e.error().toString()); return; }
            }
            if (window->property("zoomRow").toInt() >= 0) QMetaObject::invokeMethod(window, "closeZoom");
            QQmlExpression kana(engine.rootContext(), window, QStringLiteral("page === 0 && lessons[page].kind === \"HIRAGANA\""));
            if (!kana.evaluate().toBool() || kana.hasError()) { selfFail(QStringLiteral("openLesson(0, 0) did not show the kana page")); return; }
            std::printf("selftest: home, then lesson 0 (kana)\n");
            std::fflush(stdout);
        });
        QTimer::singleShot(800, &app, [&] {
            if (code >= 0) return;
            auto *root = window->contentItem();
            auto count = [&](const char *key) {
                QQmlExpression e(engine.rootContext(), window,
                                 QStringLiteral("(book[%1] || []).length").arg(QLatin1String(key)));
                return e.evaluate().toInt();
            };
            auto check = [&](bool ok, const char *why) {
                if (!ok) { std::fprintf(stderr, "selftest: %s\n", why); code = 6; app.exit(6); }
                return ok;
            };
            using State = QEventPoint::State;
            auto point = [&](int id, QPointF p, State state) {
                QWindowSystemInterface::TouchPoint t;
                t.id = id;
                t.state = state;
                t.pressure = state == State::Released ? 0 : 1;
                t.area = QRectF(0, 0, 8, 8);
                t.area.moveCenter(window->mapToGlobal(p));
                t.normalPosition = QPointF(p.x() / window->width(), p.y() / window->height());
                return t;
            };
            auto touches = [&](const QList<QWindowSystemInterface::TouchPoint> &points) {
                QWindowSystemInterface::handleTouchEvent<QWindowSystemInterface::SynchronousDelivery>(
                    window, &touchDevice, points);
            };
            auto touch = [&](QPointF p, State state) { touches({point(1, p, state)}); };
            QQuickItem *sheet = findItem(root, QStringLiteral("ink")), *row = findItem(root, QStringLiteral("row0"));
            if (!check(sheet && row, "worksheet items ink or row0 missing")) return;
            if (!check(window->width() == 1620 && window->height() == 2160, "window is not 1620 x 2160")) return;
            const QRectF exitRect = sceneRect(exitButton), win(0, 0, window->width(), window->height());
            std::printf("exit button %.0f,%.0f %.0fx%.0f\n", exitRect.x(), exitRect.y(), exitRect.width(), exitRect.height());
            if (!check(win.contains(exitRect), "exit button outside the window") ||
                !check(!exitRect.intersects(sceneRect(sheet)), "exit button overlaps the writing area") ||
                !check(exitRect.height() >= 88, "exit button under 10 mm tall"))
                return;
            for (const char *name : {"prev", "next"}) {
                QQuickItem *item = findItem(root, QLatin1String(name));
                if (!item) std::printf("selftest: no %s button, overlap check skipped\n", name);
                else if (!check(!exitRect.intersects(sceneRect(item)), "exit button overlaps a footer button")) return;
            }

            // Mouse ink, as Qt Quick turns touch into presses on the MouseArea.
            const QRectF s = sceneRect(sheet);
            const QPointF a = s.topLeft() + QPointF(s.width() * 0.4, s.height() * 0.1);
            sendMouse(window, QEvent::MouseButtonPress, a, Qt::LeftButton);
            for (int k = 1; k <= 5; ++k) sendMouse(window, QEvent::MouseMove, a + QPointF(12 * k, 8 * k), Qt::LeftButton);
            sendMouse(window, QEvent::MouseButtonRelease, a + QPointF(60, 40), Qt::NoButton);
            if (!check(count("page") == 1, "mouse stroke did not ink")) return;

            // Marker with the Paper Pro's digitiser range: portrait, so auto mapping neither swaps nor flips.
            fake.maxX = 11180; fake.maxY = 15340;
            if (!check(fake.configure(QStringLiteral("auto")) && !fake.swap, "auto map swapped a portrait digitiser")) return;
            const QPointF logged = fake.mapRaw(3124, 3705);
            std::printf("selftest: logged contact raw 3124,3705 maps to %.0f,%.0f on %s\n", logged.x(), logged.y(),
                        qPrintable(nameAt(root, logged)));
            // screenKey drives the panel's clean full refresh: writing must leave it alone, navigation must change it.
            const QString sheetScreen = window->property("screenKey").toString();
            if (!check(!sheetScreen.isEmpty(), "Study.qml has no screenKey")) return;
            guard.marker = &fake;
            fake.arrived = [&] { guard.penArrived(); };
            fake.erasable = [&](QPointF p) { return guard.onWriting(p); };
            auto feedTool = [&](QPointF p, int touching, bool rubber) {
                fake.feed(EV_KEY, BTN_TOOL_PEN, !rubber);
                fake.feed(EV_KEY, BTN_TOOL_RUBBER, rubber);
                fake.feed(EV_ABS, ABS_X, int(std::lround(p.x() / window->width() * fake.maxX)));
                fake.feed(EV_ABS, ABS_Y, int(std::lround(p.y() / window->height() * fake.maxY)));
                fake.feed(EV_KEY, BTN_TOUCH, touching);
                fake.feed(EV_SYN, SYN_REPORT, 0);
            };
            auto feedAt = [&](QPointF p, int touching) { feedTool(p, touching, false); };
            const QPointF b = s.topLeft() + QPointF(s.width() * 0.4, s.height() * 0.5);
            feedAt(b, 1);
            for (int k = 1; k <= 5; ++k) feedAt(b + QPointF(10 * k, 10 * k), 1);
            feedAt(b + QPointF(50, 50), 0);
            const QPointF mapped = fake.map();
            if (!check(count("page") == 2 && fake.strokes == 1 && fake.moves >= 5, "Marker stroke did not ink") ||
                !check(std::abs(mapped.x() - b.x() - 50) < 2 && std::abs(mapped.y() - b.y() - 50) < 2,
                       "Marker mapping misplaced the stroke"))
                return;
            fake.feed(EV_KEY, BTN_TOOL_PEN, 0);
            fake.feed(EV_SYN, SYN_REPORT, 0);
            if (!check(window->property("screenKey").toString() == sheetScreen, "writing on the sheet changed screenKey"))
                return;

            // Marker tail taps on controls: swallowed whole, `erasing` untouched and no ink on the sheet.
            if (!check(fake.canErase, "Study.qml has no root erasing property")) return;
            auto erasing = [&] { return window->property("erasing").toBool(); };
            auto tailTap = [&](QPointF p) {
                feedTool(p, 0, true);
                feedTool(p, 1, true);
                const bool set = erasing();
                feedTool(p, 0, true);
                return !set && !erasing();
            };
            if (QQuickItem *hide = findItem(root, QStringLiteral("hide"))) {
                const bool before = window->property("hiddenModels").toBool();
                if (!check(tailTap(sceneRect(hide).center()) && window->property("hiddenModels").toBool() == before,
                           "tail tap fired the hide button"))
                    return;
            }
            if (!check(tailTap(sceneRect(row).center()) && window->property("zoomRow").toInt() == -1,
                       "tail tap opened row0") ||
                !check(count("page") == 2 && fake.erases == 0 && fake.swallowed >= 1, "tail tap reached the sheet"))
                return;
            fake.feed(EV_KEY, BTN_TOOL_RUBBER, 0);
            fake.feed(EV_SYN, SYN_REPORT, 0);

            // A hand on the writing area, with the pen just lifted and again with the pen long gone: no ink.
            const QPointF h = s.topLeft() + QPointF(s.width() * 0.6, s.height() * 0.7);
            for (int pass = 0; pass < 2; ++pass) {
                if (pass == 1) fake.lastEvent = fake.clock.elapsed() - 60000;
                touch(h, QEventPoint::State::Pressed);
                touch(h + QPointF(40, 30), QEventPoint::State::Updated);
                touch(h + QPointF(40, 30), QEventPoint::State::Released);
            }
            if (!check(count("page") == 2 && guard.blocked >= 2, "touch inked the writing area while a Marker is in use"))
                return;

            // A finger already down on a button when the pen arrives: the press is cancelled, no click.
            if (QQuickItem *hide = findItem(root, QStringLiteral("hide"))) {
                fake.lastEvent = fake.clock.elapsed() - 60000;
                fake.outOfRange();
                const bool before = window->property("hiddenModels").toBool();
                const QPointF t = sceneRect(hide).center();
                touch(t, State::Pressed);
                feedAt(b, 0);
                touch(t, QEventPoint::State::Released);
                if (!check(window->property("hiddenModels").toBool() == before, "touch was not cancelled when the pen arrived"))
                    return;
            } else {
                std::printf("selftest: no hide button, touch cancel check skipped\n");
            }

            // A finger that presses row0 and lifts over the ink must not leave a grab behind: a finger tap on the
            // hide button still works afterwards (skipped without that button).
            fake.lastEvent = fake.clock.elapsed() - 60000;
            fake.outOfRange();
            touch(sceneRect(row).center(), State::Pressed);
            touch(h, State::Updated);
            touch(h, State::Released);
            if (QQuickItem *hide = findItem(root, QStringLiteral("hide"))) {
                const bool before = window->property("hiddenModels").toBool();
                for (int k = 0; k < 2; ++k) {
                    touch(sceneRect(hide).center(), State::Pressed);
                    touch(sceneRect(hide).center(), State::Released);
                    if (!check(window->property("hiddenModels").toBool() == (k == 0 ? !before : before),
                               "finger tap on a button failed after a drag over the ink"))
                        return;
                }
            }
            if (!check(window->property("zoomRow").toInt() == -1 && count("page") == 2, "drag from row0 changed the sheet"))
                return;

            // Open the zoom overlay, which swallows taps. Write in it if it has its own ink, then tap Exit with a
            // finger: it must win and leave the session.
            const QPointF r = sceneRect(row).center();
            sendMouse(window, QEvent::MouseButtonPress, r, Qt::LeftButton);
            sendMouse(window, QEvent::MouseButtonRelease, r, Qt::NoButton);
            if (!check(window->property("zoomRow").toInt() == 0, "zoom did not open from row0")) return;
            const QString zoomScreen = window->property("screenKey").toString();
            if (!check(zoomScreen != sheetScreen, "opening zoom did not change screenKey")) return;
            for (const auto &name : {QStringLiteral("zoomInk"), QStringLiteral("prevKana"), QStringLiteral("nextKana")}) {
                auto *control = findItem(root, name);
                if (!check(control && control->isVisible() && !exitRect.intersects(sceneRect(control)),
                           "missing zoom control or overlap with Exit")) return;
            }
            if (QQuickItem *zoomInk = findItem(root, QStringLiteral("zoomInk"))) {
                const QRectF z = sceneRect(zoomInk);
                const QPointF c = z.center();
                feedAt(c, 1);
                for (int k = 1; k <= 3; ++k) feedAt(c + QPointF(10 * k, 0), 1);
                feedAt(c + QPointF(30, 0), 0);
                if (!check(count("zoomKey") == 1, "Marker stroke did not ink the zoom pad")) return;

                // Marker tail on the zoom pad. `erasing` is set at the press and cleared after the release; the
                // tail removes ink and never draws, a flip to the tip or the tail leaving range during a contact
                // releases it without ink, and the tip writes again afterwards.
                auto points = [&] {
                    QQmlExpression e(engine.rootContext(), window,
                                     QStringLiteral("(book[zoomKey] || []).reduce((n, s) => n + s.length, 0)"));
                    return e.evaluate().toInt();
                };
                const int inked = points(), tips = fake.strokes;
                const QPointF e0 = c + QPointF(15, -30), e1 = c + QPointF(15, 30);
                feedTool(e0, 0, true);
                if (!check(!erasing(), "erasing set while the tail only hovers")) return;
                feedTool(e0, 1, true);
                const bool erasingAtPress = erasing();
                for (int k = 1; k <= 12; ++k) feedTool(e0 + (e1 - e0) * (k / 12.0), 1, true);
                feedTool(e1, 0, true);
                const int erased = points();
                if (!check(erasingAtPress, "erasing was not set for the tail press") ||
                    !check(!erasing(), "erasing stayed set after the tail lifted") ||
                    !check(fake.erases == 1 && fake.strokes == tips, "tail contact was not delivered as one erase") ||
                    !check(erased < inked, "tail did not remove ink"))
                    return;
                const QPointF blank = c + QPointF(0, z.height() * 0.25);
                feedTool(blank, 1, true);
                feedTool(blank + QPointF(10, 0), 1, false);  // flipped to the tip without lifting
                feedTool(blank + QPointF(20, 0), 1, false);
                feedTool(blank + QPointF(20, 0), 0, false);
                if (!check(!erasing() && points() <= erased && fake.strokes == tips, "tool switch during contact drew ink"))
                    return;
                feedTool(blank, 1, true);
                fake.feed(EV_KEY, BTN_TOOL_RUBBER, 0);  // tail out of range while touch still reads down
                fake.feed(EV_SYN, SYN_REPORT, 0);
                feedTool(blank + QPointF(20, 0), 1, false);
                feedTool(blank + QPointF(20, 0), 0, false);
                if (!check(!erasing() && points() <= erased && fake.strokes == tips, "tail leaving range during contact drew ink"))
                    return;
                const int strokesBefore = count("zoomKey");
                const QPointF d = c + QPointF(0, -z.height() * 0.25);
                feedAt(d, 1);
                for (int k = 1; k <= 5; ++k) feedAt(d + QPointF(10 * k, 0), 1);
                feedAt(d + QPointF(50, 0), 0);
                if (!check(count("zoomKey") == strokesBefore + 1 && fake.strokes == tips + 1 && !erasing() &&
                           points() > erased, "tip did not write after the tail"))
                    return;
                if (!check(window->property("screenKey").toString() == zoomScreen,
                           "writing or erasing on the zoom pad changed screenKey"))
                    return;
                std::printf("selftest: tail erased %d of %d points, tail taps ignored, tip writes again\n",
                            inked - erased, inked);
                std::printf("selftest: screenKey steady while writing and erasing, changed when zoom opened\n");
            } else {
                check(false, "no zoomInk for the tail test");
                return;
            }
            // A palm resting on the writing pad and the pen just lifted, then a second finger taps Exit.
            QQuickItem *pad = findItem(root, QStringLiteral("zoomInk"));
            const QPointF palm = pad ? sceneRect(pad).center() : h;
            const QPointF e = exitRect.center();
            feedAt(b, 0);
            touches({point(1, palm, State::Pressed)});
            touches({point(1, palm, State::Stationary), point(2, e, State::Pressed)});
            touches({point(1, palm, State::Stationary), point(2, e, State::Released)});
            if (!check(window->property("zoomRow").toInt() == 0, "tap reached the zoom overlay instead of Exit")) return;
            std::printf("selftest: ink %d, marker moves %d, touch ignored %d, zoom open, exit tapped\n", count("page"),
                        fake.moves, guard.blocked);
            std::fflush(stdout);
        });
        QTimer::singleShot(10000, &app, [&] { code = 6; std::fprintf(stderr, "selftest: Exit did not quit\n"); app.exit(6); });
    }

    const int rc = app.exec();
    if (code < 0) code = rc;
    if (disk) {
        store::drain(inkStore, *disk);
        const bool done = disk->close(3000);
        std::fprintf(stderr, "store: %d files written, %d failed%s\n", disk->written(), disk->failed(),
                     done ? "" : ", still writing at exit");
    }
    if (terminated) {
        std::fflush(stdout);
        std::signal(SIGTERM, SIG_DFL);
        std::raise(SIGTERM);
    }
    if (code == 0 && !qmlWarnings.isEmpty()) return fail(7, "QML warnings");
    return code;
}
