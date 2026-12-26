import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../ui"

ScrollView {
    id: view
    required property QtObject controller
    readonly property color green: "#23b260"
    readonly property color red: "#e24949"
    clip: true
    contentWidth: availableWidth

    component Card: Rectangle {
        default property alias contents: body.data
        Layout.fillWidth: true
        Layout.leftMargin: 24
        Layout.rightMargin: 24
        implicitHeight: body.implicitHeight + 36
        color: view.palette.base
        border.color: view.palette.mid
        radius: 14
        ColumnLayout {
            id: body
            anchors.centerIn: parent
            width: parent.width - 44
            spacing: 12
        }
    }

    ColumnLayout {
        width: view.availableWidth
        spacing: 16
        ToolHeading {
            title: "Battery Monitor"
            Switch {
                objectName: "batteryMonitoring"
                text: "Monitoring"
                checked: view.controller.running
                onToggled: checked ? view.controller.start() : view.controller.stop()
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 24
            Layout.rightMargin: 24
            implicitHeight: content.implicitHeight + 44
            color: view.palette.base
            border.color: view.palette.mid
            radius: 14

            ColumnLayout {
                id: content
                anchors.centerIn: parent
                width: parent.width - 44
                spacing: 14
                Label {
                    text: "Battery charge"
                    font.bold: true
                    font.pixelSize: 16
                }
                RowLayout {
                    spacing: 16
                    Label {
                        objectName: "batteryPercent"
                        text: view.controller.percent < 0 ? "—" : view.controller.percent + "%"
                        font.pixelSize: 42
                        font.weight: Font.DemiBold
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Label {
                            Layout.fillWidth: true
                            text: view.controller.status
                            wrapMode: Text.Wrap
                        }
                        Label {
                            objectName: "batteryEstimate"
                            text: view.controller.estimate
                            visible: text.length > 0
                            opacity: 0.72
                        }
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 12
                    radius: 6
                    color: view.palette.alternateBase
                    Rectangle {
                        height: parent.height
                        width: parent.width * Math.max(0, view.controller.percent) / 100
                        radius: 6
                        objectName: "chargeFill"
                        color: view.controller.percent <= 20 ? view.red : view.green
                    }
                }
            }
        }
        Card {
            objectName: "powerCard"
            visible: view.controller.running
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Label {
                        text: "Low Power Mode"
                        font.bold: true
                        font.pixelSize: 16
                    }
                    Label {
                        objectName: "powerStatus"
                        text: "On battery · " + view.controller.powerMode.status
                        opacity: 0.72
                    }
                }
                Item { Layout.fillWidth: true }
                Button {
                    objectName: "batterySettings"
                    text: "Battery Settings"
                    onClicked: Qt.openUrlExternally("x-apple.systempreferences:com.apple.Battery-Settings.extension")
                }
                Switch {
                    objectName: "powerToggle"
                    Accessible.name: "Low Power Mode on battery"
                    checked: view.controller.powerMode.status === "On"
                    enabled: !view.controller.powerMode.busy && view.controller.powerMode.status !== "Unavailable"
                    onToggled: view.controller.powerMode.toggle()
                }
            }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                opacity: 0.72
                text: view.controller.powerMode.notice || "Changes the battery profile only. macOS may ask for administrator approval."
            }
        }
        Card {
            visible: view.controller.running
            RowLayout {
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true
                    text: "App energy use"
                    font.bold: true
                    font.pixelSize: 16
                }
                Label { text: "Average power"; visible: apps.count > 0; opacity: 0.72 }
            }
            Repeater {
                id: apps
                objectName: "appEnergyRows"
                model: view.controller.topApps
                delegate: RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 12
                    Label {
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        text: modelData.name
                        elide: Text.ElideRight
                    }
                    Rectangle {
                        Layout.preferredWidth: 120
                        implicitHeight: 7
                        radius: 4
                        color: view.palette.alternateBase
                        Rectangle {
                            height: parent.height
                            width: parent.width * modelData.watts / (view.controller.topApps[0]?.watts || 1)
                            radius: 4
                            objectName: "energyFill"
                            color: modelData.watts >= 1 ? view.red : view.green
                        }
                    }
                    Label {
                        Layout.preferredWidth: 84
                        horizontalAlignment: Text.AlignRight
                        text: modelData.watts < 1 ? Math.max(1, Math.round(modelData.watts * 1000)) + " mW"
                                                 : modelData.watts.toFixed(2) + " W"
                    }
                }
            }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                opacity: 0.72
                text: view.controller.energySummary + (apps.count ? " Red marks apps averaging 1 W or more." : "")
            }
        }
        Card {
            visible: view.controller.running
            Label {
                text: "Ways to save battery"
                font.bold: true
                font.pixelSize: 16
            }
            Repeater {
                model: view.controller.suggestions
                delegate: Label {
                    required property string modelData
                    Layout.fillWidth: true
                    textFormat: Text.PlainText
                    text: "•  " + modelData
                    wrapMode: Text.Wrap
                }
            }
        }
        Label {
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            opacity: 0.7
            text: view.controller.running ? "Refreshes every 30 seconds. Time estimates come from macOS and vary with usage."
                                          : "Enable monitoring to check your Mac’s built-in battery."
        }
    }
}
