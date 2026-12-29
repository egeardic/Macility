import QtQuick

Rectangle {
    id: tile
    required property string toolName
    property int size: 32
    readonly property bool battery: toolName === "Battery Monitor"
    readonly property bool system: toolName === "System Monitor"
    readonly property bool lid: toolName === "Lid Automation"
    readonly property bool network: toolName === "Network Monitor"
    visible: battery || system || lid || network
    implicitWidth: size
    implicitHeight: size
    radius: size * 0.25
    gradient: Gradient {
        GradientStop { position: 0; color: tile.network ? "#27ccd4" : tile.battery ? "#39ce74" : tile.system ? "#469dfa" : "#a487f5" }
        GradientStop { position: 1; color: tile.network ? "#00859e" : tile.battery ? "#129553" : tile.system ? "#1663d6" : "#7044cd" }
    }

    // Scale the artwork with the tile in both the sidebar and large headings.
    Item {
        width: 32
        height: 32
        anchors.centerIn: parent
        scale: tile.size / 32
        Rectangle {
            visible: tile.battery || tile.lid
            x: tile.battery ? 4 : 6
            y: tile.battery ? 10 : 7
            width: tile.battery ? 21 : 20
            height: tile.battery ? 12 : 15
            radius: 3
            color: "transparent"
            border.color: "white"
            border.width: 2
            Rectangle {
                visible: tile.battery
                x: 4; y: 4; width: 10; height: 4
                color: "white"
                radius: 1
            }
        }
        Rectangle {
            visible: tile.battery
            x: 26; y: 14; width: 2; height: 4
            color: "white"
            radius: 1
        }
        Rectangle {
            visible: tile.lid
            x: 4; y: 23; width: 24; height: 2
            radius: 1
            color: "white"
        }
        Canvas {
            visible: tile.network
            anchors.fill: parent
            onPaint: {
                const ctx = getContext("2d")
                ctx.strokeStyle = "white"
                ctx.lineWidth = 2.4
                ctx.lineCap = "round"
                ctx.lineJoin = "round"
                ctx.beginPath()
                ctx.moveTo(11, 7); ctx.lineTo(11, 23)
                ctx.moveTo(6, 18); ctx.lineTo(11, 23); ctx.lineTo(16, 18)
                ctx.moveTo(21, 25); ctx.lineTo(21, 9)
                ctx.moveTo(16, 14); ctx.lineTo(21, 9); ctx.lineTo(26, 14)
                ctx.stroke()
            }
        }
        Row {
            visible: tile.system
            anchors.centerIn: parent
            spacing: 2
            Repeater {
                model: tile.system ? [8, 14, 18, 12, 6] : []
                Rectangle {
                    required property int modelData
                    y: (18 - modelData) / 2
                    width: 3
                    height: modelData
                    radius: 1.5
                    color: "white"
                }
            }
        }
    }
}
