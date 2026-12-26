import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.Basic as Basic

ScrollView {
    id: catalogue
    required property string category
    required property var entries
    signal openModule(int index)
    clip: true
    contentWidth: availableWidth
    ColumnLayout {
        width: catalogue.availableWidth
        spacing: 18
        Label {
            Layout.topMargin: 28
            Layout.leftMargin: 28
            text: catalogue.category
            font.pixelSize: 28
            font.bold: true
        }
        GridLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            Layout.bottomMargin: 28
            columns: width >= 530 ? 2 : 1
            uniformCellWidths: true
            columnSpacing: 12
            rowSpacing: 12
            Repeater {
                model: catalogue.entries
                delegate: Basic.ItemDelegate {
                    id: tool
                    required property var modelData
                    objectName: "catalogueTool"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    Layout.minimumHeight: Math.max(118, contentItem.implicitHeight + 2 * padding)
                    padding: 16
                    enabled: modelData.index >= 0
                    hoverEnabled: true
                    onClicked: catalogue.openModule(modelData.index)
                    background: Rectangle {
                        radius: 14
                        color: tool.hovered ? tool.palette.alternateBase : tool.palette.base
                        border.color: tool.hovered ? tool.palette.highlight : tool.palette.mid
                    }
                    contentItem: ColumnLayout {
                        spacing: 5
                        RowLayout {
                            Layout.minimumHeight: 24
                            Layout.alignment: Qt.AlignTop
                            spacing: 8
                            ToolIcon { toolName: tool.modelData.name; size: 24 }
                            Label {
                                text: tool.modelData.name
                                Layout.fillWidth: true
                                font.bold: true
                                font.pixelSize: 16
                                wrapMode: Text.Wrap
                            }
                        }
                        Label {
                            text: tool.modelData.description
                            Layout.fillWidth: true
                            wrapMode: Text.Wrap
                            opacity: 0.8
                        }
                        Item { Layout.fillHeight: true }
                        Label {
                            text: tool.enabled ? "Open settings ›" : "Planned"
                            color: tool.enabled ? tool.palette.highlight : tool.palette.text
                            opacity: tool.enabled ? 1 : 0.7
                            font.pixelSize: 12
                        }
                    }
                }
            }
        }
    }
}
