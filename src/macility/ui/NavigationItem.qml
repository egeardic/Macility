import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Basic as Basic

Basic.ItemDelegate {
    id: control
    implicitHeight: 34
    leftPadding: 12
    rightPadding: 12
    hoverEnabled: true
    contentItem: Label {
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
