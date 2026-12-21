import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: view
    required property QtObject controller
    clip: true
    contentWidth: availableWidth

    ColumnLayout {
        width: view.availableWidth
        spacing: 16
        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 28
            Layout.bottomMargin: 0
            ColumnLayout {
                Layout.fillWidth: true
                Label { text: "System Monitor"; font.pixelSize: 28; font.bold: true }
                Label {
                    text: "Live CPU, memory and hardware information"
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    opacity: 0.7
                }
            }
            Switch {
                objectName: "systemMonitoring"
                text: "Monitoring"
                checked: view.controller.running
                onToggled: checked ? view.controller.start() : view.controller.stop()
            }
        }
        Label {
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            Layout.fillWidth: true
            text: view.controller.status
            wrapMode: Text.Wrap
            opacity: 0.7
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            spacing: 12
            MetricCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                objectName: "cpuMetric"
                title: "CPU usage"
                value: view.controller.cpu
                detail: view.controller.cpuCores > 0
                        ? view.controller.cpuCores + " logical cores" : (view.controller.running ? "Waiting for sample" : "Monitoring disabled")
            }
            MetricCard {
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                objectName: "memoryMetric"
                title: "Memory usage"
                value: view.controller.memory
                detail: view.controller.totalMemory > 0
                        ? view.controller.usedMemory.toFixed(1) + " / " +
                          view.controller.totalMemory.toFixed(1) + " GiB"
                        : (view.controller.running ? "Waiting for sample" : "Monitoring disabled")
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            implicitHeight: hardwareLayout.implicitHeight + 36
            radius: 14
            color: view.palette.base
            border.color: view.palette.mid
            ColumnLayout {
                id: hardwareLayout
                anchors.fill: parent
                anchors.margins: 18
                spacing: 12
                Label { text: "Graphics"; font.bold: true }
                Label {
                    objectName: "gpuInformation"
                    Layout.fillWidth: true
                    text: view.controller.gpuInfo
                    wrapMode: Text.Wrap
                }
                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: view.palette.mid }
                Label { text: "Temperature"; font.bold: true }
                Label {
                    Layout.fillWidth: true
                    text: "Temperature readings are currently unavailable in System Monitor."
                    wrapMode: Text.Wrap
                    opacity: 0.7
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            Layout.bottomMargin: 28
            implicitHeight: intervalLayout.implicitHeight + 36
            radius: 14
            color: view.palette.base
            border.color: view.palette.mid
            RowLayout {
                id: intervalLayout
                anchors.fill: parent
                anchors.margins: 18
                ColumnLayout {
                    Layout.fillWidth: true
                    Label { text: "Refresh interval"; font.bold: true }
                    Label {
                        Layout.fillWidth: true
                        text: "Longer intervals reduce background activity."
                        wrapMode: Text.Wrap
                        opacity: 0.7
                    }
                }
                ComboBox {
                    objectName: "systemRefreshInterval"
                    property var seconds: [1, 2, 5, 10]
                    model: ["1 second", "2 seconds", "5 seconds", "10 seconds"]
                    currentIndex: seconds.indexOf(view.controller.interval)
                    onActivated: view.controller.setInterval(seconds[currentIndex])
                }
            }
        }
    }

    component MetricCard: Rectangle {
        id: card
        required property string title
        required property real value
        required property string detail
        implicitHeight: metricLayout.implicitHeight + 36
        radius: 14
        color: view.palette.base
        border.color: view.palette.mid
        ColumnLayout {
            id: metricLayout
            anchors.fill: parent
            anchors.margins: 18
            spacing: 10
            Label { text: card.title; font.bold: true }
            Label {
                text: card.value < 0 ? "—" : card.value.toFixed(1) + "%"
                font.pixelSize: 30
                font.bold: true
            }
            ProgressBar {
                Layout.fillWidth: true
                from: 0
                to: 100
                value: Math.max(0, card.value)
            }
            Label { text: card.detail; opacity: 0.7; Layout.fillWidth: true }
        }
    }
}
