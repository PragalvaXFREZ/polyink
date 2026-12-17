// Keep the offline course in the same JavaScript heap as its QML readers.
#pragma once
#include <QtCore/QFile>
#include <QtQml/QQmlApplicationEngine>
#include <QtQml/QQmlContext>

inline bool loadCourseData(QQmlApplicationEngine &engine, QFile &file) {
    auto parser = engine.globalObject().property("JSON").property("parse");
    const auto data = parser.call({QString::fromUtf8(file.readAll())});
    const auto strokes = data.property("strokes");
    if (data.isError() || !data.property("lessons").isArray() || !strokes.isObject() ||
        strokes.isArray() || !data.property("strokeCredit").isString()) return false;
    auto *ctx = engine.rootContext();
    ctx->setContextProperty("courseData", QVariant::fromValue(data));
    // A running trial can reload older worksheets that use these names directly.
    for (const char *key : {"lessons", "strokes", "n5StudyPlan", "courseCatalog", "strokeCredit"})
        ctx->setContextProperty(key, QVariant::fromValue(data.property(key)));
    return true;
}
