// Durable ink for tablet-trial: one JSON file per key, written atomically off the GUI thread.
//
// QML sees a context property `inkStore` with load(key) and save(key, value). The build has no moc, so
// inkStore is an inline QML QtObject, like the Exit button, not a C++ class with Q_INVOKABLE methods:
//   load(key)         a fresh copy of the last array or object saved under key, or null if none.
//   save(key, value)  value must be an array or object (QML JS values included); returns true when kept.
//                     Keys have 1 to 120 UTF-8 bytes, so a file name stays under 255. The value is kept as
//                     JSON.stringify(value) in memory at once.
// Both run on the GUI thread without I/O. With JP_STORE set to an absolute directory, everything in it is
// read once before Study.qml loads, and every save is handed to one worker thread, latest value per key.
// The worker writes `k<hex of the UTF-8 key>.json` with QSaveFile (data synced, then renamed over the old
// file) and syncs the directory. Hex names keep keys out of path syntax. Without JP_STORE nothing is
// written and ink lasts for the session, as before.
#pragma once
#include <QtCore/QByteArray>
#include <QtCore/QDeadlineTimer>
#include <QtCore/QDir>
#include <QtCore/QFile>
#include <QtCore/QFileInfo>
#include <QtCore/QHash>
#include <QtCore/QJsonDocument>
#include <QtCore/QJsonParseError>
#include <QtCore/QMetaObject>
#include <QtCore/QMutex>
#include <QtCore/QRegularExpression>
#include <QtCore/QSaveFile>
#include <QtCore/QThread>
#include <QtCore/QVariant>
#include <QtCore/QWaitCondition>
#include <QtQml/QJSValue>
#include <QtQml/QQmlComponent>
#include <QtQml/QQmlEngine>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <memory>
#include <utility>

namespace store {

constexpr int maxKeyBytes = 120;
constexpr qint64 maxFileBytes = 32 * 1024 * 1024;

// "k" + lowercase hex of the UTF-8 key + ".json", or empty for a key that cannot be stored.
inline QString fileName(const QString &key) {
    const QByteArray utf8 = key.toUtf8();
    if (utf8.isEmpty() || utf8.size() > maxKeyBytes) return QString();
    return QLatin1Char('k') + QString::fromLatin1(utf8.toHex()) + QLatin1String(".json");
}

// The JSON text must be an array or an object.
inline bool validText(const QByteArray &text) {
    QJsonParseError err {};
    const QJsonDocument doc = QJsonDocument::fromJson(text, &err);
    return err.error == QJsonParseError::NoError && (doc.isArray() || doc.isObject());
}

class Disk {
public:
    explicit Disk(const QString &dir) : dir_(dir) {}
    ~Disk() {
        if (!thread_) return;
        if (!close(5000)) thread_.release();  // still blocked in I/O: leave it to the process exit
    }
    Disk(const Disk &) = delete;
    Disk &operator=(const Disk &) = delete;

    const QString &dir() const { return dir_; }

    // Creates the directory if needed. False if it is not absolute or cannot be written.
    static bool prepare(const QString &dir, QByteArray *why) {
        if (dir.isEmpty() || !QDir::isAbsolutePath(dir)) { *why = "JP_STORE must be an absolute directory"; return false; }
        if (!QFileInfo(dir).isDir()) {
            if (!QDir().mkpath(dir)) { *why = "cannot create the JP_STORE directory"; return false; }
            QFile::setPermissions(dir, QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner);
        }
        const QFileInfo info(dir);
        if (!info.isDir() || !info.isWritable()) { *why = "JP_STORE is not a writable directory"; return false; }
        return true;
    }

    // Key -> JSON text for every valid file. GUI thread, before Study.qml loads.
    QVariantMap readAll(int *skipped) const {
        static const QRegularExpression name(QStringLiteral("^k((?:[0-9a-f]{2})+)\\.json$"));
        QVariantMap texts;
        *skipped = 0;
        for (const QString &entry : QDir(dir_).entryList({QStringLiteral("k*.json")}, QDir::Files)) {
            const auto m = name.match(entry);
            if (!m.hasMatch()) continue;
            const QString key = QString::fromUtf8(QByteArray::fromHex(m.captured(1).toLatin1()));
            QFile f(QDir(dir_).filePath(entry));
            QByteArray text;
            if (fileName(key) == entry && f.size() <= maxFileBytes && f.open(QIODevice::ReadOnly)) text = f.readAll();
            if (!validText(text)) {
                std::fprintf(stderr, "store: unreadable %s skipped\n", qPrintable(entry));
                ++*skipped;
                continue;
            }
            texts.insert(key, QString::fromUtf8(text));
        }
        return texts;
    }

    // Latest text wins for each key. Never blocks on I/O.
    void put(const QString &key, const QByteArray &text) {
        if (fileName(key).isEmpty()) {
            std::fprintf(stderr, "store: key of %lld bytes refused\n", (long long)key.toUtf8().size());
            return;
        }
        QMutexLocker lock(&mutex_);
        if (stopping_) return;
        pending_.insert(key, text);
        if (!thread_) {
            thread_.reset(QThread::create([this] { run(); }));
            thread_->start(QThread::LowPriority);
        }
        wake_.wakeOne();
    }

    // Writes everything pending and stops the worker. False if it did not finish within timeoutMs.
    bool close(int timeoutMs) {
        {
            QMutexLocker lock(&mutex_);
            stopping_ = true;
            wake_.wakeAll();
        }
        if (thread_ && !thread_->wait(QDeadlineTimer(timeoutMs))) return false;
        thread_.reset();
        return true;
    }

    int written() const { QMutexLocker lock(&mutex_); return written_; }
    int failed() const { QMutexLocker lock(&mutex_); return failed_; }

private:
    void run() {
        QMutexLocker lock(&mutex_);
        for (;;) {
            while (pending_.isEmpty() && !stopping_) wake_.wait(&mutex_);
            if (pending_.isEmpty()) return;
            const QHash<QString, QByteArray> batch = std::exchange(pending_, {});
            lock.unlock();
            int ok = 0, bad = 0;
            for (auto it = batch.cbegin(); it != batch.cend(); ++it) (write(it.key(), it.value()) ? ok : bad)++;
            if (ok) syncDir();
            lock.relock();
            written_ += ok;
            failed_ += bad;
        }
    }

    bool write(const QString &key, const QByteArray &text) const {
        QSaveFile f(QDir(dir_).filePath(fileName(key)));
        if (f.open(QIODevice::WriteOnly) && f.write(text) == text.size() && f.commit()) return true;
        std::fprintf(stderr, "store: could not write %s: %s\n", qPrintable(fileName(key)), qPrintable(f.errorString()));
        return false;
    }

    // The renames are durable only once the directory itself is synced.
    void syncDir() const {
        const int fd = ::open(QFile::encodeName(dir_).constData(), O_RDONLY | O_DIRECTORY | O_CLOEXEC);
        if (fd < 0) return;
        ::fsync(fd);
        ::close(fd);
    }

    const QString dir_;
    mutable QMutex mutex_;
    QWaitCondition wake_;
    QHash<QString, QByteArray> pending_;
    bool stopping_ = false;
    int written_ = 0, failed_ = 0;
    std::unique_ptr<QThread> thread_;
};

// `texts` holds what load() returns, `pending` what the next drain hands to the disk. `saved` fires after
// each accepted save.
static const char qml[] = R"(
import QtQml
QtObject {
    property var texts: ({})
    property var pending: ({})
    signal saved()
    function load(key) {
        const text = texts[String(key)]
        return text === undefined ? null : JSON.parse(text)
    }
    function save(key, value) {
        key = String(key)
        let bytes = 0
        for (const ch of key) { const c = ch.codePointAt(0); bytes += c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4 }
        if (!bytes || bytes > 120) { console.warn("inkStore: key must have 1 to 120 UTF-8 bytes"); return false }
        if (value === null || typeof value !== "object") { console.warn("inkStore: save takes an array or an object"); return false }
        const text = JSON.stringify(value)
        texts[key] = text
        pending[key] = text
        saved()
        return true
    }
    function take() {
        const out = pending
        pending = {}
        return out
    }
}
)";

// A new inkStore object holding `texts` (key -> JSON text). Owned by the caller.
inline QObject *create(QQmlEngine &engine, const QVariantMap &texts, QString *error) {
    QQmlComponent component(&engine);
    component.setData(qml, QUrl::fromLocalFile(QDir::currentPath() + QStringLiteral("/InkStore.qml")));
    QObject *obj = component.createWithInitialProperties({{QStringLiteral("texts"), texts}});
    if (!obj) *error = component.errorString();
    return obj;
}

// Moves everything saved since the last drain to the disk worker. GUI thread; no I/O. Returns the key count.
inline int drain(QObject *inkStore, Disk &disk) {
    QVariant taken;
    if (!QMetaObject::invokeMethod(inkStore, "take", Q_RETURN_ARG(QVariant, taken))) return 0;
    if (taken.metaType() == QMetaType::fromType<QJSValue>()) taken = taken.value<QJSValue>().toVariant();
    const QVariantMap map = taken.toMap();
    for (auto it = map.cbegin(); it != map.cend(); ++it) disk.put(it.key(), it.value().toString().toUtf8());
    return int(map.size());
}

}  // namespace store
