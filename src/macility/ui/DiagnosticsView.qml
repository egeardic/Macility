import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: view
    padding: 28
    background: null
    Component.onCompleted: diagnostics.refresh()
    ColumnLayout {
        anchors.fill: parent
        spacing: 16
        Label {
            text: "Diagnostics"
            font.pixelSize: 28
            font.bold: true
        }
        Label {
            text: "Local activity and errors from Macility."
            opacity: 0.7
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: 14
            color: view.palette.base
            border.color: view.palette.mid
            ScrollView {
                anchors.fill: parent
                anchors.margins: 14
                clip: true
                TextArea {
                    objectName: "diagnosticLog"
                    text: diagnostics.text
                    readOnly: true
                    wrapMode: TextEdit.Wrap
                    font.family: "Menlo"
                    font.pixelSize: 12
                    selectByMouse: true
                    background: null
                }
            }
        }
        Label {
            Layout.fillWidth: true
            text: diagnostics.location
            wrapMode: Text.WrapAnywhere
            opacity: 0.7
            font.pixelSize: 11
        }
        RowLayout {
            Layout.fillWidth: true
            Button { text: "Open log folder"; onClicked: diagnostics.openFolder() }
            Item { Layout.fillWidth: true }
            Button { text: "Refresh"; onClicked: diagnostics.refresh() }
        }
    }
}
