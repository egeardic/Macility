import QtQuick
import QtQuick.Layouts

Canvas {
    id: chart
    required property string metric
    required property color accent
    property string secondMetric: ""
    property color secondAccent: "transparent"
    property real maximum: 100
    required property var samples
    required property color gridColor
    Layout.fillWidth: true
    Layout.preferredHeight: 64
    onSamplesChanged: requestPaint()
    onMaximumChanged: requestPaint()
    onGridColorChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onPaint: {
        var ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        ctx.strokeStyle = gridColor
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
