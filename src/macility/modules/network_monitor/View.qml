import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../ui"

ScrollView {
    id: view
    required property QtObject controller
    readonly property color incoming: "#2784ea"
    readonly property color outgoing: "#16aa89"
    clip: true
    contentWidth: availableWidth

    component Rate: ColumnLayout {
        id: rate
        required property string label
        required property string reading
        required property color accent
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        spacing: 6
        RowLayout {
            spacing: 7
            Rectangle {
                implicitWidth: 10
                implicitHeight: 10
                radius: 5
                color: rate.accent
            }
            Label {
                text: rate.label
                font.pixelSize: 14
                font.weight: Font.Medium
            }
        }
        Label {
            text: rate.reading
            font.pixelSize: 30
            font.weight: Font.DemiBold
        }
    }

    ColumnLayout {
        width: view.availableWidth
        spacing: 16
        ToolHeading {
            title: "Network Monitor"
            Switch {
                objectName: "networkMonitoring"
                text: "Monitoring"
                checked: view.controller.running
                onToggled: {
                    if (checked) view.controller.start()
                    else view.controller.stop()
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            implicitHeight: body.implicitHeight + 44
            color: view.palette.base
            border.color: view.palette.mid
            radius: 14

            ColumnLayout {
                id: body
                anchors.centerIn: parent
                width: parent.width - 44
                spacing: 18
                RowLayout {
                    Label {
                        text: "Primary connection"
                        font.pixelSize: 16
                        font.bold: true
                    }
                    Label {
                        objectName: "networkConnection"
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignRight
                        elide: Text.ElideRight
                        text: view.controller.connection
                        opacity: 0.8
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 1
                    color: view.palette.mid
                    opacity: 0.6
                }
                RowLayout {
                    Rate {
                        objectName: "downloadRate"
                        label: "Download"
                        reading: view.controller.download
                        accent: view.incoming
                    }
                    Rate {
                        objectName: "uploadRate"
                        label: "Upload"
                        reading: view.controller.upload
                        accent: view.outgoing
                    }
                }
                RowLayout {
                    Label {
                        text: "Traffic history"
                        font.bold: true
                        font.pixelSize: 16
                        Layout.fillWidth: true
                    }
                    Label {
                        text: "Peak  " + view.controller.peakLabel
                        opacity: 0.72
                    }
                }
                HistoryChart {
                    objectName: "networkChart"
                    Layout.preferredHeight: 150
                    samples: view.controller.samples
                    maximum: Math.max(1, view.controller.peak)
                    gridColor: view.palette.mid
                    metric: "download"
                    secondMetric: "upload"
                    accent: view.incoming
                    secondAccent: view.outgoing
                    Label {
                        anchors.centerIn: parent
                        visible: parent.samples.length === 0
                        text: !view.controller.running ? "Turn on monitoring to see traffic"
                              : view.controller.connected ? "Measuring traffic…"
                              : view.controller.connection
                        color: view.palette.text
                    }
                }
                RowLayout {
                    Label { text: "2 min ago"; opacity: 0.65 }
                    Item { Layout.fillWidth: true }
                    Label { text: "Now"; opacity: 0.65 }
                }
            }
        }
        Label {
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            Layout.bottomMargin: 20
            text: "Rates show traffic on your primary interface in bytes per second. "
                  + "Macility reads local counters every 2 seconds while monitoring is on."
            opacity: 0.72
            wrapMode: Text.Wrap
        }
    }
}
