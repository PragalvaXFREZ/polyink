// Offscreen render of the real Study.qml on the Paper Pro, without claiming the panel.
// Usage: tablet-study study-data.json Study.qml out.png
// The data file holds lessons, strokes and strokeCredit, generated on the Mac by study.py --export.
// Exit codes: 2 usage, 3 unreadable data, 4 platform is not offscreen, 5 QML failed to load,
// 6 worksheet incomplete, 7 QML warnings, 8 screenshot failed, 9 watchdog timeout.
#include <QtCore/QFile>
#include "tablet-course.h"
#include <QtCore/QTimer>
#include <QtCore/QUrl>
#include <QtGui/QFont>
#include <QtGui/QFontInfo>
#include <QtGui/QGuiApplication>
#include <QtGui/QImage>
#include <QtQml/QQmlApplicationEngine>
#include <QtQml/QQmlContext>
#include <QtQuick/QQuickItem>
#include <QtQuick/QQuickWindow>
#include <cstdio>
#include <cstdlib>

static QStringList qmlWarnings;

static int fail(int code, const char *why) {
    std::fprintf(stderr, "tablet-study: %s\n", why);
    return code;
}

static void onMessage(QtMsgType type, const QMessageLogContext &ctx, const QString &msg) {
    std::fprintf(stderr, "%s\n", msg.toLocal8Bit().constData());
    if (type != QtDebugMsg && (msg.contains(".qml") || QString::fromLatin1(ctx.file).contains(".qml")))
        qmlWarnings << msg;
}

static int countVisible(QQuickItem *item, const QString &name) {
    int n = item->isVisible() && item->objectName() == name;
    for (auto *child : item->childItems()) n += countVisible(child, name);
    return n;
}

int main(int argc, char **argv) {
    if (argc != 4) return fail(2, "usage: tablet-study study-data.json Study.qml out.png");
    const QString dataPath = QString::fromLocal8Bit(argv[1]);
    const QUrl qml = QUrl::fromLocalFile(QString::fromLocal8Bit(argv[2]));
    const QString outPath = QString::fromLocal8Bit(argv[3]);

    // Never let the environment or arguments select the e-paper or any other display plugin.
    qputenv("QT_QPA_PLATFORM", "offscreen");
    qputenv("QT_QUICK_BACKEND", "software");
    qunsetenv("QT_QPA_PLATFORM_PLUGIN_PATH");
    qInstallMessageHandler(onMessage);
    int qtArgc = 1;
    QGuiApplication app(qtArgc, argv);
    if (QGuiApplication::platformName() != QStringLiteral("offscreen"))
        return fail(4, "platform is not offscreen");

    QFile file(dataPath);
    if (!file.open(QIODevice::ReadOnly)) return fail(3, "cannot read data file");

    // The QML asks for a macOS Japanese font. The tablet ships Noto Sans JP and no serif fonts.
    QFont::insertSubstitution(QStringLiteral("Hiragino Mincho ProN"), QStringLiteral("Noto Sans JP"));

    QQmlApplicationEngine engine;
    if (!loadCourseData(engine, file)) return fail(3, "data file lacks lessons, strokes or strokeCredit");
    engine.load(qml);
    if (engine.rootObjects().isEmpty()) return fail(5, "Study.qml did not load");
    auto *window = qobject_cast<QQuickWindow *>(engine.rootObjects().first());
    if (!window) return fail(5, "root object is not a window");
    window->resize(810, 1080);

    QTimer::singleShot(20000, &app, [] { std::exit(fail(9, "watchdog timeout")); });
    int code = 0;
    QTimer::singleShot(800, &app, [&] {
        auto *root = window->contentItem();
        int rows = 0;
        for (int i = 0; i < 5; ++i) rows += countVisible(root, QStringLiteral("row%1").arg(i));
        const int panels = countVisible(root, QStringLiteral("panel"));
        const int traces = countVisible(root, QStringLiteral("trace"));
        const QImage shot = window->grabWindow();
        QFont kana(QStringLiteral("Hiragino Mincho ProN"));
        std::printf("platform %s, Qt %s, dpr %.2g, window %dx%d, image %dx%d\n",
                    qPrintable(QGuiApplication::platformName()), qVersion(), window->effectiveDevicePixelRatio(),
                    window->width(), window->height(), shot.width(), shot.height());
        std::printf("rows %d, panels %d, traces %d, kana font %s\n", rows, panels, traces,
                    qPrintable(QFontInfo(kana).family()));
        if (rows != 5 || panels != 12 || traces != 10) code = fail(6, "worksheet incomplete");
        else if (!qmlWarnings.isEmpty()) code = fail(7, "QML warnings");
        else if (shot.isNull() || !shot.save(outPath, "PNG")) code = fail(8, "cannot save screenshot");
        app.exit(code);
    });
    return app.exec();
}
