import QtQuick

// Exercise stroke cache lifetimes under Qt 6.10.3 on the Paper Pro.
Study {
    id: bench

    function writingArea(item) {
        if (item.objectName === "ink" && item.visible) return item
        for (const child of item.children) {
            const found = writingArea(child)
            if (found) return found
        }
        return null
    }

    Timer {
        running: true
        interval: 250
        onTriggered: {
            finishSetup("Benchmark")
            openLesson(0, 0)
            populate.start()
        }
    }
    Timer {
        id: populate
        interval: 250
        onTriggered: {
            const surface = writingArea(bench.contentItem)
            // Replace the entire sheet so the previous strokes become collectible.
            for (let round = 0; round < 60; round++) {
                const marks = []
                book[sheetKey] = marks
                for (let j = 0; j < 80; j++) {
                    const stroke = []
                    for (let i = 0; i < 50; i++)
                        stroke.push([.1 + j * .009, .1 + i * .01])
                    marks.push(stroke)
                    surface.tileIndex(marks)
                }
                const x = surface.width * .4
                surface.erase(x, 0, x, surface.height)
                if (book[sheetKey].length >= marks.length || !book[sheetKey].length)
                    throw new Error("Expected eraser to remove a subset of strokes")
                gc()
            }
            console.log("ink stress passed")
            Qt.quit()
        }
    }
}
