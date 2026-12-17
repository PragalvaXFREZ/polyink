import QtQuick

// Synthetic input for devices/remarkable/test-tablet-trial --benchmark. All times are in ms.
Study {
    id: bench
    property var surface
    property var durations: []
    property double started: 0
    property int turn: -1
    property var turnTimes: [[], [], [], []]
    property var swaps: [[], [], [], []]
    property int swapCount: 0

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
            surface = writingArea(bench.contentItem)
            const marks = []
            for (let row = 0; row < 20; row++) for (let col = 0; col < 20; col++) {
                const stroke = []
                for (let i = 0; i < 120; i++)
                    stroke.push([.02 + col * .047 + i * .0002, .02 + row * .045 + Math.sin(i * .1) * .005])
                marks.push(stroke)
            }
            book[sheetKey] = marks
            redraw.start()
        }
    }
    Timer {
        id: redraw
        interval: 100
        onTriggered: {
            started = Date.now()
            surface.requestPaint()
        }
    }
    onFrameSwapped: {
        if (!started) return
        if (turn >= 0) {
            if (++swapCount === 1) turnTimes[turn % 4].push(Date.now() - started)
            // Canvas content can arrive well after the first frame.
            settled.restart()
            return
        }
        durations.push(Date.now() - started)
        started = 0
        if (durations.length < 5) redraw.start()
        else Qt.callLater(finish)
    }
    Timer {
        id: settled
        interval: 350
        onTriggered: {
            swaps[turn % 4].push(swapCount)
            started = 0
            swapCount = 0
            if (++turn < 16) navigate.start()
            else {
                console.log("navigation-benchmark library grammar kana next-kana", JSON.stringify(turnTimes))
                console.log("navigation-benchmark swaps library grammar kana next-kana", JSON.stringify(swaps))
                Qt.quit()
            }
        }
    }
    function finish() {
        const erase = []
        for (let sample = 0; sample < 9; sample++) {
            const start = Date.now()
            for (let j = 0; j < 8; j++) surface.erase(surface.width - 2, 2, surface.width - 1, 2)
            erase.push(Date.now() - start)
        }
        console.log("render-benchmark redraw-to-swap", JSON.stringify(durations),
                    "eight empty eraser moves", JSON.stringify(erase))
        // Measure normal navigation on clean pages separately from dense ink.
        book[sheetKey] = []
        turn = 0
        navigate.start()
    }
    Timer {
        id: navigate
        interval: 120
        onTriggered: {
            started = Date.now()
            switch (turn % 4) {
            case 0: navLibrary(); break
            case 1: openLesson(course.findIndex(l => l.kind === "GRAMMAR"), 0); break
            case 2: openLesson(0, 0); break
            case 3: openLesson(1, 0); break
            }
        }
    }
}
