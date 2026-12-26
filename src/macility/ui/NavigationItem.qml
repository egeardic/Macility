import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Basic as Basic

Basic.ItemDelegate {
    id: control
    property bool showToolIcon: false
    implicitHeight: 34
    verticalPadding: 7
    leftPadding: 12
    rightPadding: 12
    hoverEnabled: true
    contentItem: Label {
        leftPadding: iconTile.visible ? iconTile.size + 8 : 0
        ToolIcon {
            id: iconTile
            anchors.verticalCenter: parent.verticalCenter
            toolName: control.showToolIcon ? control.text : ""
            size: 20
        }
        text: control.text
        font.bold: control.highlighted
        color: control.highlighted ? control.palette.highlightedText : control.palette.text
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    background: Rectangle {
        radius: 8
        color: control.highlighted ? control.palette.highlight : control.hovered ? control.palette.base : "transparent"
    }
}
