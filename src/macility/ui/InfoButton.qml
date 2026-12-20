import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Basic as Basic

ToolButton {
    id: control
    required property string explanation
    text: "ⓘ"
    hoverEnabled: true
    implicitWidth: 26
    implicitHeight: 26
    Accessible.description: explanation

    Basic.ToolTip {
        id: help
        objectName: "informationTooltip"
        readonly property bool dark: control.palette.window.r < 0.5
        width: 224
        padding: 12
        delay: 250
        visible: control.hovered || control.down || control.activeFocus
        text: control.explanation

        contentItem: Text {
            text: help.text
            color: help.dark ? "#F5F5F7" : "#202124"
            font.pixelSize: 13
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
        }
        background: Rectangle {
            radius: 10
            color: help.dark ? "#303034" : "#FAFAFC"
            border.color: help.dark ? "#626268" : "#C7C7CC"
            border.width: 1
        }
    }
}
