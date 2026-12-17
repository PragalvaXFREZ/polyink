// Headless check: validate the course and Qt runtime without claiming the screen.
// Usage: tablet-probe lessons.json
// Exit codes: 2 usage, 3 unreadable file, 4 no lessons, 5 wrong first glyph, 6 Qt Quick missing.
#include <QtCore/QCoreApplication>
#include <QtCore/QFile>
#include <QtCore/QJsonArray>
#include <QtCore/QJsonDocument>
#include <QtCore/QJsonObject>
#include <QtCore/QLibrary>
#include <QtQml/QQmlEngine>
#include <cstdio>

static int fail(int code, const char *why) {
    std::fprintf(stderr, "tablet-probe: %s\n", why);
    return code;
}

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    if (argc != 2) return fail(2, "usage: tablet-probe lessons.json");
    QFile file(QString::fromLocal8Bit(argv[1]));
    if (!file.open(QIODevice::ReadOnly)) return fail(3, "cannot read lessons file");
    const auto lessons = QJsonDocument::fromJson(file.readAll()).array();
    if (lessons.isEmpty()) return fail(4, "no lessons");
    QQmlEngine engine;
    const auto model = engine.toScriptValue(lessons);
    const auto first = model.property(0).property("items").property(0).property(0).toString();
    if (first != QStringLiteral("あ")) return fail(5, "first glyph is not あ");
    QLibrary quick(QStringLiteral("Qt6Quick"), 6);
    if (!quick.load()) return fail(6, "cannot load Qt Quick");
    std::printf("Qt %s, Qt Quick loaded, %d lessons, first glyph %s\n",
                qVersion(), int(lessons.size()), first.toUtf8().constData());
}
