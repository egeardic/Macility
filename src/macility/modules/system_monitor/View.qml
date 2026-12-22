import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: view
    required property QtObject controller
    readonly property var details: controller.details
    clip: true
    contentWidth: availableWidth

    function percent(value) { return value < 0 ? "—" : value.toFixed(1) + "%" }
    function gib(value) { return value < 0 ? "—" : value.toFixed(1) + " GiB" }
    function degrees(value) { return value < 0 ? "—" : value.toFixed(1) + " °C" }

    ColumnLayout {
        width: view.availableWidth
        spacing: 14
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 24
            Layout.bottomMargin: 0
            ColumnLayout {
                Layout.fillWidth: true
                Label { text: "System Monitor"; font.pixelSize: 28; font.bold: true }
                Label { text: view.controller.status; opacity: 0.7; wrapMode: Text.Wrap; Layout.fillWidth: true }
            }
            Switch {
                objectName: "systemMonitoring"
                text: "Monitoring"
                checked: view.controller.running
                onToggled: checked ? view.controller.start() : view.controller.stop()
            }
        }
        GridLayout {
            id: dashboard
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            columns: width >= 490 ? 2 : 1
            columnSpacing: 12
            rowSpacing: 12
            property var draggedCard: null
            property var dropTarget: null
            property var originalOrder: []
            property var previewOrder: []
            readonly property var cardOrder: draggedCard ? previewOrder : view.controller.visibleCards
            readonly property bool animatingOrder: draggedCard !== null || settleTimer.running
            property point dragOrigin
            property point dragPosition
            property point dragPoint
            property point dragStartPosition
            readonly property point dragOffset: draggedCard
                ? Qt.point(dragStartPosition.x + dragPoint.x - dragOrigin.x - draggedCard.x,
                           dragStartPosition.y + dragPoint.y - dragOrigin.y - draggedCard.y)
                : Qt.point(0, 0)
            readonly property var dashboardCards: [cpuCard, memoryCard, gpuCard, temperatureCard]

            function beginDrag(card, scenePosition) {
                originalOrder = view.controller.visibleCards.slice()
                previewOrder = originalOrder.slice()
                dragOrigin = mapFromItem(null, scenePosition.x, scenePosition.y)
                dragPosition = scenePosition
                dragPoint = dragOrigin
                dragStartPosition = Qt.point(card.x + card.slideX, card.y + card.slideY)
                draggedCard = card
                card.stopSliding()
                dropTarget = null
            }
            function updateDrag(scenePosition) {
                if (!draggedCard) return
                dragPosition = scenePosition
                var point = mapFromItem(null, scenePosition.x, scenePosition.y)
                if (point.x === dragPoint.x && point.y === dragPoint.y) return
                dragPoint = point
                var index = previewOrder.indexOf(draggedCard.cardKey)
                var sourceIndex = originalOrder.indexOf(draggedCard.cardKey)
                // Use layout positions, since the cards may still be visually sliding.
                for (var card of dashboardCards) {
                    if (!card.visible) continue
                    if (point.x >= card.x && point.x <= card.x + card.width &&
                        point.y >= card.y && point.y <= card.y + card.height) {
                        index = card.cardIndex
                        break
                    }
                }
                if (point.x < 0 || point.x > width || point.y < 0 || point.y > height)
                    index = sourceIndex
                if (index === previewOrder.indexOf(draggedCard.cardKey)) return
                var nextOrder = originalOrder.slice()
                nextOrder.splice(sourceIndex, 1)
                nextOrder.splice(index, 0, draggedCard.cardKey)
                dropTarget = index === sourceIndex ? null : dashboardCards.find(
                    card => card.cardKey === originalOrder[index])
                previewOrder = nextOrder
            }
            function finishDrag(commit) {
                var source = draggedCard
                var target = dropTarget
                if (!source) return
                settleTimer.restart()
                source.slideX = dragOffset.x
                source.slideY = dragOffset.y
                if (commit && target)
                    view.controller.moveCard(source.cardKey, target.cardKey)
                draggedCard = null
                dropTarget = null
                previewOrder = []
                source.animateSlide()
            }
            Timer { id: settleTimer; interval: 220 }
            Timer {
                interval: 16
                repeat: true
                running: dashboard.draggedCard !== null
                onTriggered: {
                    var flick = view.contentItem
                    var point = view.mapFromItem(null, dashboard.dragPosition.x, dashboard.dragPosition.y)
                    var edge = 36
                    var delta = point.y < edge ? -10 : point.y > view.height - edge ? 10 : 0
                    if (delta === 0) return
                    var nextY = Math.max(flick.originY, Math.min(flick.originY + Math.max(0, flick.contentHeight - flick.height), flick.contentY + delta))
                    if (nextY !== flick.contentY) {
                        flick.contentY = nextY
                        dashboard.updateDrag(dashboard.dragPosition)
                    }
                }
            }

            MetricCard {
                id: cpuCard
                objectName: "cpuMetric"
                cardKey: "CPU"
                Layout.fillHeight: true
                visible: view.controller.visibleCards.includes("CPU")
                title: "CPU usage"
                value: view.controller.cpu
                metric: "cpu"
                accent: "#3986df"
                detail: view.controller.cpuCores > 0 ? view.controller.cpuCores + " logical cores" : "—"
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 10
                    rowSpacing: 6
                    Repeater {
                        model: view.details.perCore
                        delegate: ColumnLayout {
                            required property int index
                            required property real modelData
                            Layout.fillWidth: true
                            RowLayout {
                                Layout.fillWidth: true
                                Label { text: "Core " + (index + 1); font.pixelSize: 11; Layout.fillWidth: true }
                                Label { text: view.percent(modelData); font.pixelSize: 11 }
                            }
                            ProgressBar { Layout.fillWidth: true; from: 0; to: 100; value: Math.max(0, modelData) }
                        }
                    }
                }
            }
            MetricCard {
                id: memoryCard
                objectName: "memoryMetric"
                cardKey: "Memory"
                Layout.fillHeight: true
                visible: view.controller.visibleCards.includes("Memory")
                title: "Memory usage"
                value: view.controller.memory
                metric: "memory"
                accent: "#b078e4"
                detail: view.controller.totalMemory > 0 ? view.gib(view.controller.usedMemory) + " / " + view.gib(view.controller.totalMemory) : "—"
                DetailRow {
                    title: "Pressure"; value: view.details.pressure
                    valueColor: value === "Normal" ? "#25a78b" : value === "Warning" ? "#e78c46" : value === "Critical" ? "#e45b64" : view.palette.text
                }
                DetailRow { title: "Available"; value: view.controller.totalMemory > 0 ? view.gib(view.details.available) : "—" }
                DetailRow { title: "Wired"; value: view.controller.totalMemory > 0 ? view.gib(view.details.wired) : "—" }
                DetailRow { title: "Active"; value: view.controller.totalMemory > 0 ? view.gib(view.details.active) : "—" }
                DetailRow { title: "Inactive"; value: view.controller.totalMemory > 0 ? view.gib(view.details.inactive) : "—" }
                DetailRow { title: "Swap used"; value: view.details.swapUsed < 0 ? "—" : view.gib(view.details.swapUsed) + " / " + view.gib(view.details.swapTotal) }
            }
            MetricCard {
                id: gpuCard
                objectName: "gpuMetric"
                cardKey: "GPU"
                Layout.fillHeight: true
                visible: view.controller.visibleCards.includes("GPU")
                title: "GPU usage"
                value: view.details.gpuUsage
                metric: "gpu"
                accent: "#25a78b"
                detail: view.controller.gpuInfo
                DetailRow { title: "GPU memory in use"; value: view.gib(view.details.gpuUsed) }
                DetailRow { title: "GPU memory allocated"; value: view.gib(view.details.gpuAllocated) }
            }
            Card {
                id: temperatureCard
                objectName: "temperatureMetric"
                cardKey: "Temperature"
                Layout.fillHeight: true
                visible: view.controller.visibleCards.includes("Temperature")
                Label { text: "Temperature"; font.bold: true }
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        Label { text: "CPU"; color: "#e78c46"; Layout.alignment: Qt.AlignHCenter }
                        UsageGauge {
                            objectName: "cpuTemperatureGauge"
                            reading: view.details.cpuTemperature
                            displayValue: view.degrees(reading)
                            maximum: 125
                            unit: "°C"
                            lowLimit: 60
                            highLimit: 80
                            compact: true
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Label { text: "GPU"; color: "#25a78b"; Layout.alignment: Qt.AlignHCenter }
                        UsageGauge {
                            objectName: "gpuTemperatureGauge"
                            reading: view.details.gpuTemperature
                            displayValue: view.degrees(reading)
                            maximum: 125
                            unit: "°C"
                            lowLimit: 60
                            highLimit: 80
                            compact: true
                        }
                    }
                }
                HistoryChart { metric: "cpuTemperature"; secondMetric: "gpuTemperature"; accent: "#e78c46"; secondAccent: "#25a78b"; maximum: 125 }
                Label { text: "Hottest available sensor · CPU / GPU"; opacity: 0.7; wrapMode: Text.Wrap; Layout.fillWidth: true; font.pixelSize: 11 }
                Label {
                    visible: view.controller.running && view.details.cpuTemperature < 0 && view.details.gpuTemperature < 0
                    text: "Temperature sensors unavailable on this Mac."
                    Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.7
                }
            }
        }
        Label {
            Layout.leftMargin: 24
            text: "History · last 60 samples (" + view.controller.interval + " s interval)"
            font.pixelSize: 11; opacity: 0.65
        }
        Card {
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            Layout.bottomMargin: 24
            Label { text: "Display settings"; font.bold: true; font.pixelSize: 16 }
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    Label { text: "Refresh interval"; font.bold: true }
                    Label { text: "Longer intervals reduce background activity."; Layout.fillWidth: true; wrapMode: Text.Wrap; opacity: 0.7 }
                }
                ComboBox {
                    objectName: "systemRefreshInterval"
                    property var seconds: [1, 2, 5, 10]
                    model: ["1 second", "2 seconds", "5 seconds", "10 seconds"]
                    currentIndex: seconds.indexOf(view.controller.interval)
                    onActivated: view.controller.setInterval(seconds[currentIndex])
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Label { text: "Menu bar statistic"; font.bold: true; Layout.fillWidth: true }
                ComboBox {
                    objectName: "systemMenuMetric"
                    model: ["Off", "CPU", "Memory", "GPU", "Temperature", "All"]
                    currentIndex: model.indexOf(view.controller.menuMetric)
                    onActivated: view.controller.setMenuMetric(currentText)
                }
            }
            Label { text: "Dashboard cards"; font.bold: true }
            Flow {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: ["CPU", "Memory", "GPU", "Temperature"]
                    delegate: CheckBox {
                        required property string modelData
                        text: modelData
                        checked: view.controller.visibleCards.includes(modelData)
                        onToggled: view.controller.setCardVisible(modelData, checked)
                    }
                }
            }
        }
    }

    component Card: Rectangle {
        id: card
        default property alias content: body.data
        property string cardKey: ""
        readonly property int cardIndex: dashboard.cardOrder.indexOf(cardKey)
        readonly property bool dragging: dashboard.draggedCard === card
        readonly property bool dropHighlighted: dashboard.dropTarget === card
        Layout.row: cardIndex < 0 ? -1 : Math.floor(cardIndex / dashboard.columns)
        Layout.column: cardIndex < 0 ? -1 : cardIndex % dashboard.columns
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.alignment: Qt.AlignTop
        implicitHeight: body.implicitHeight + (cardKey === "" ? 32 : 40)
        radius: 14
        color: view.palette.base
        border.color: dropHighlighted || dragging ? view.palette.highlight : view.palette.mid
        border.width: dropHighlighted || dragging ? 2 : 1
        opacity: dragging ? 0.88 : 1
        z: dragging ? 10 : 0
        property real slideX: 0
        property real slideY: 0
        property real lastLayoutX: x
        property real lastLayoutY: y
        function stopSliding() {
            slideXAnimation.stop()
            slideYAnimation.stop()
            slideX = 0
            slideY = 0
        }
        function animateSlide() {
            slideXAnimation.restart()
            slideYAnimation.restart()
        }
        // Compensate for each layout move, then animate the visual offset to zero.
        onXChanged: {
            if (cardKey !== "" && dashboard.animatingOrder && !dragging) {
                slideXAnimation.stop()
                slideX += lastLayoutX - x
                slideXAnimation.start()
            }
            lastLayoutX = x
        }
        onYChanged: {
            if (cardKey !== "" && dashboard.animatingOrder && !dragging) {
                slideYAnimation.stop()
                slideY += lastLayoutY - y
                slideYAnimation.start()
            }
            lastLayoutY = y
        }
        NumberAnimation { id: slideXAnimation; target: card; property: "slideX"; to: 0; duration: 180; easing.type: Easing.OutCubic }
        NumberAnimation { id: slideYAnimation; target: card; property: "slideY"; to: 0; duration: 180; easing.type: Easing.OutCubic }
        transform: Translate {
            x: card.dragging ? dashboard.dragOffset.x : card.slideX
            y: card.dragging ? dashboard.dragOffset.y : card.slideY
        }
        ColumnLayout {
            id: body
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.margins: 16
            anchors.topMargin: card.cardKey === "" ? 16 : 24
            height: implicitHeight
            spacing: 10
        }
        MouseArea {
            id: grip
            parent: card
            objectName: card.cardKey + "DragHandle"
            visible: card.cardKey !== ""
            anchors.top: parent.top
            anchors.horizontalCenter: parent.horizontalCenter
            width: 64
            height: 22
            z: 1
            hoverEnabled: true
            preventStealing: true
            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
            Accessible.name: "Reorder " + card.cardKey
            onPressed: mouse => dashboard.beginDrag(card, mapToItem(null, mouse.x, mouse.y))
            onPositionChanged: mouse => {
                if (pressed) dashboard.updateDrag(mapToItem(null, mouse.x, mouse.y))
            }
            onReleased: mouse => {
                dashboard.updateDrag(mapToItem(null, mouse.x, mouse.y))
                dashboard.finishDrag(true)
            }
            onCanceled: dashboard.finishDrag(false)
            ToolTip.visible: containsMouse && !pressed
            ToolTip.delay: 500
            ToolTip.text: "Drag to reorder"
            Rectangle {
                anchors.centerIn: parent
                width: 34
                height: 4
                radius: 2
                color: view.palette.text
                opacity: grip.containsMouse || grip.pressed ? 0.7 : 0.32
            }
        }
    }
    component MetricCard: Card {
        id: metricCard
        required property string title
        required property real value
        required property string detail
        required property string metric
        required property color accent
        default property alias extras: extraLayout.data
        Label { text: metricCard.title; font.bold: true }
        UsageGauge {
            objectName: metricCard.metric + "Gauge"
            reading: metricCard.value
            displayValue: view.percent(reading)
        }
        HistoryChart { metric: metricCard.metric; accent: metricCard.accent }
        Label { text: metricCard.detail; opacity: 0.7; wrapMode: Text.Wrap; Layout.fillWidth: true }
        ColumnLayout { id: extraLayout; Layout.fillWidth: true; spacing: 6 }
    }
    component UsageGauge: ColumnLayout {
        id: gauge
        required property real reading
        required property string displayValue
        property real maximum: 100
        property string unit: "%"
        property real lowLimit: 40
        property real highLimit: 75
        property bool compact: false
        readonly property bool available: reading >= 0 && isFinite(reading)
        readonly property real fullness: available ? Math.min(1, Math.max(0, reading / maximum)) : 0
        readonly property string level: !available ? "Unavailable" : reading < lowLimit ? "Low" : reading < highLimit ? "Medium" : "High"
        readonly property color lowColor: "#35a66f"
        readonly property color mediumColor: "#d69a32"
        readonly property color highColor: "#dd5864"
        readonly property color trackBackground: view.palette.base
        readonly property color levelColor: !available ? view.palette.mid : reading < lowLimit ? lowColor : reading < highLimit ? mediumColor : highColor
        Layout.fillWidth: true
        spacing: 3
        Accessible.name: displayValue + ", " + level
        Accessible.description: "Low below " + lowLimit + unit + ", medium below " + highLimit + unit + ", high at or above " + highLimit + unit
        ToolTip.visible: gaugeHover.hovered
        ToolTip.delay: 500
        ToolTip.text: "Low: below " + lowLimit + unit + "\nMedium: " + lowLimit + " to below " + highLimit + unit + "\nHigh: " + highLimit + unit + " and above"
        HoverHandler { id: gaugeHover }

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: gauge.compact ? 66 : 85
            Canvas {
                id: arc
                anchors.fill: parent
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                Connections {
                    target: gauge
                    function onFullnessChanged() { arc.requestPaint() }
                    function onLowLimitChanged() { arc.requestPaint() }
                    function onHighLimitChanged() { arc.requestPaint() }
                    function onMaximumChanged() { arc.requestPaint() }
                    function onTrackBackgroundChanged() { arc.requestPaint() }
                }
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    var stroke = gauge.compact ? 7 : 10
                    var radius = Math.min(width / 2 - stroke, height - stroke)
                    if (radius <= 0) return
                    var centerX = width / 2
                    var centerY = height - stroke / 2
                    var boundaries = [0, gauge.lowLimit / gauge.maximum, gauge.highLimit / gauge.maximum, 1]
                    var colors = [gauge.lowColor, gauge.mediumColor, gauge.highColor]
                    var gap = 0.013
                    ctx.lineWidth = stroke
                    ctx.lineCap = "round"
                    function fadedColor(color) {
                        var base = gauge.trackBackground
                        return Qt.rgba(base.r * 0.8 + color.r * 0.2,
                                       base.g * 0.8 + color.g * 0.2,
                                       base.b * 0.8 + color.b * 0.2, 1)
                    }
                    function drawSegment(start, end, color) {
                        if (end <= start) return
                        ctx.beginPath()
                        ctx.strokeStyle = color
                        ctx.arc(centerX, centerY, radius, Math.PI * (1 + start), Math.PI * (1 + end), false)
                        ctx.stroke()
                    }
                    // Draw right to left so the rounded ends of lower zones cover the next zone.
                    for (var i = 2; i >= 0; i--) {
                        var start = boundaries[i] + (i === 0 ? 0 : gap)
                        var end = boundaries[i + 1] - (i === 2 ? 0 : gap)
                        drawSegment(start, end, fadedColor(colors[i]))
                        drawSegment(start, Math.min(end, gauge.fullness), colors[i])
                    }
                }
            }
            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 5
                text: gauge.displayValue
                font.pixelSize: gauge.compact ? 20 : 30
                font.bold: true
            }
        }
        Label {
            Layout.alignment: Qt.AlignHCenter
            text: gauge.level
            color: gauge.available ? gauge.levelColor : view.palette.text
            opacity: gauge.available ? 1 : 0.65
            font.pixelSize: 12
            font.bold: true
        }
    }
    component DetailRow: RowLayout {
        required property string title
        required property string value
        property color valueColor: view.palette.text
        Layout.fillWidth: true
        Label { text: title; opacity: 0.7; Layout.fillWidth: true; font.pixelSize: 12 }
        Label { text: value; color: valueColor; font.pixelSize: 12; wrapMode: Text.Wrap }
    }
    component HistoryChart: Canvas {
        id: chart
        required property string metric
        required property color accent
        property string secondMetric: ""
        property color secondAccent: "transparent"
        property real maximum: 100
        property var samples: view.controller.samples
        Layout.fillWidth: true
        Layout.preferredHeight: 64
        onSamplesChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.strokeStyle = view.palette.mid
            ctx.globalAlpha = 0.35
            for (var level = 0; level <= 4; level++) {
                ctx.beginPath(); ctx.moveTo(0, level * height / 4); ctx.lineTo(width, level * height / 4); ctx.stroke()
            }
            ctx.globalAlpha = 1
            function drawSeries(key, color) {
                ctx.beginPath()
                ctx.strokeStyle = color
                ctx.lineWidth = 2
                var connected = false
                for (var i = 0; i < samples.length; i++) {
                    var value = samples[i][key]
                    if (value < 0) { connected = false; continue }
                    var x = (60 - samples.length + i) * width / 59
                    var y = 2 + (height - 4) * (1 - Math.min(maximum, value) / maximum)
                    if (connected) ctx.lineTo(x, y)
                    else ctx.moveTo(x, y)
                    connected = true
                }
                ctx.stroke()
            }
            drawSeries(metric, accent)
            if (secondMetric !== "") drawSeries(secondMetric, secondAccent)
        }
    }
}
