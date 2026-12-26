import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: heading
    required property string title
    property string subtitle: ""
    default property alias actions: titleRow.data
    Layout.fillWidth: true
    Layout.margins: 24
    Layout.bottomMargin: 0
    spacing: 4

    RowLayout {
        id: titleRow
        Layout.fillWidth: true
        Layout.minimumHeight: 38
        spacing: 10
        ToolIcon {
            id: iconTile
            objectName: "headingIcon"
            toolName: heading.title
            Layout.alignment: Qt.AlignVCenter
        }
        Label {
            objectName: "headingTitle"
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            text: heading.title
            font.pixelSize: 28
            font.bold: true
        }
    }
    Label {
        visible: heading.subtitle.length > 0
        Layout.fillWidth: true
        Layout.leftMargin: iconTile.size + titleRow.spacing
        text: heading.subtitle
        wrapMode: Text.Wrap
        opacity: 0.7
    }
}
