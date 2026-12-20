import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../../ui"

Pane {
    id: view
    required property var controller
    padding: 0
    background: null
    function saveBehavior() {
        if (!controller.running)
            return
        controller.configure(Math.round(threshold.value),
                             Math.min(hysteresis.value, hysteresis.to),
                             interval.value / 4, dryRun.checked)
    }
    Connections {
        target: Qt.application
        function onStateChanged() {
            if (Qt.application.state === Qt.ApplicationActive)
                controller.checkPermissions()
        }
    }
    ScrollView {
        anchors.fill: parent
        clip: true
        contentWidth: availableWidth
        ColumnLayout {
            width: parent.width
            spacing: 20
            Label {
                Layout.topMargin: 28
                Layout.leftMargin: 28
                text: "Lid Automation"
                font.pixelSize: 28
                font.bold: true
            }
            Label {
                Layout.leftMargin: 28
                text: "Monitor your MacBook lid and lock at a chosen angle."
                opacity: 0.7
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: 28
                Layout.rightMargin: 28
                implicitHeight: monitoringLayout.implicitHeight + 36
                radius: 14
                color: view.palette.base
                border.color: view.palette.mid
                ColumnLayout {
                    id: monitoringLayout
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 8
                    RowLayout {
                        Layout.fillWidth: true
                        Label {
                            text: "Monitoring"
                            font.bold: true
                            font.pixelSize: 16
                            Layout.fillWidth: true
                        }
                        Switch {
                            objectName: "monitoringSwitch"
                            Accessible.name: "Lid monitoring"
                            checked: controller.running
                            onToggled: checked ? controller.start() : controller.stop()
                        }
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        visible: controller.running
                        Label {
                            text: controller.status
                            Layout.fillWidth: true
                            wrapMode: Text.Wrap
                            opacity: 0.8
                        }
                        Label {
                            objectName: "liveAngle"
                            text: controller.angle < 0 ? "—" : controller.angle.toFixed(0) + "°"
                            font.pixelSize: 22
                            font.bold: true
                        }
                    }
                    Label {
                        visible: controller.running
                        text: !controller.dryRun && !controller.permissionsReady ? "Locking paused · permission required" : controller.armed ? "Armed · waiting for lid to close" : "Waiting to arm"
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        opacity: 0.7
                    }
                }
            }
            Label {
                Layout.leftMargin: 28
                text: "Lock permissions"
                opacity: controller.running ? 1 : 0.5
                font.pixelSize: 19
                font.bold: true
            }
            Rectangle {
                id: permissionsCard
                enabled: controller.running
                opacity: enabled ? 1 : 0.5
                objectName: "permissionsCard"
                readonly property bool needsAttention: !controller.permissionsReady
                readonly property bool dark: view.palette.window.r < 0.5
                readonly property color warningText: dark ? "#FFD580" : "#805000"
                Layout.fillWidth: true
                Layout.leftMargin: 28
                Layout.rightMargin: 28
                implicitHeight: permissionsLayout.implicitHeight + 36
                radius: 14
                color: needsAttention ? (dark ? "#392D19" : "#FFF5DF") : view.palette.base
                border.color: needsAttention ? (dark ? "#A57935" : "#D7A54C") : view.palette.mid
                ColumnLayout {
                    id: permissionsLayout
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 10
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        Label {
                            objectName: "permissionWarningIcon"
                            visible: permissionsCard.needsAttention
                            text: "⚠"
                            color: permissionsCard.warningText
                            font.pixelSize: 22
                            Accessible.name: "Permission warning"
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 3
                            Label {
                                objectName: "permissionSummary"
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                                text: permissionsCard.needsAttention ? "Permissions need attention" : "Ready to lock the screen"
                                color: permissionsCard.needsAttention ? permissionsCard.warningText : view.palette.text
                                font.bold: true
                            }
                            Label {
                                visible: permissionsCard.needsAttention
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                                text: "Check or grant the required permissions to enable screen locking. Dry run remains available."
                                color: permissionsCard.warningText
                            }
                        }
                    }
                    RowLayout {
                        objectName: "automationPermissionRow"
                        visible: controller.automationPermission !== "Allowed"
                        Layout.fillWidth: true
                        Label { text: "Automation · System Events" }
                        Label {
                            Layout.fillWidth: true
                            wrapMode: Text.Wrap
                            text: controller.automationPermission
                            horizontalAlignment: Text.AlignRight
                        }
                        Button {
                            objectName: "automationPermissionAction"
                            text: controller.automationPermission === "Denied" ? "Open Settings" : "Request access"
                            enabled: !controller.requestingPermission
                            onClicked: controller.automationPermission === "Denied" ? controller.openAutomationSettings() : controller.requestAutomation()
                        }
                    }
                    RowLayout {
                        objectName: "accessibilityPermissionRow"
                        visible: controller.accessibilityPermission !== "Allowed"
                        Layout.fillWidth: true
                        Label {
                            text: controller.accessibilitySettingsName
                            Layout.preferredWidth: 190
                            wrapMode: Text.Wrap
                        }
                        Label {
                            Layout.fillWidth: true
                            text: controller.accessibilityPermission
                            horizontalAlignment: Text.AlignRight
                        }
                        Button {
                            text: "Request access"
                            onClicked: controller.requestAccessibility()
                        }
                    }
                    Label {
                        visible: controller.accessibilityPermission === "Permission required"
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: "If Macility is already enabled, quit it, remove the old entry, and add the current Macility.app again."
                        color: permissionsCard.warningText
                        font.pixelSize: 12
                    }
                    RowLayout {
                        visible: permissionsCard.needsAttention
                        Layout.fillWidth: true
                        Button {
                            visible: controller.accessibilityPermission !== "Allowed"
                            text: "Open Settings"
                            onClicked: controller.openAccessibilitySettings()
                        }
                        Item { Layout.fillWidth: true }
                        Button {
                            objectName: "recheckPermissionsAction"
                            text: "Recheck permissions"
                            onClicked: controller.refreshPermissions()
                        }
                    }
                }
            }
            Label {
                Layout.leftMargin: 28
                text: "Behavior"
                opacity: controller.running ? 1 : 0.5
                font.pixelSize: 19
                font.bold: true
            }
            Rectangle {
                objectName: "behaviorCard"
                enabled: controller.running
                opacity: enabled ? 1 : 0.5
                Layout.fillWidth: true
                Layout.leftMargin: 28
                Layout.rightMargin: 28
                implicitHeight: behaviorLayout.implicitHeight + 36
                radius: 14
                color: view.palette.base
                border.color: view.palette.mid
                ColumnLayout {
                    id: behaviorLayout
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 12
                    RowLayout {
                        Label { text: "Lock below"; font.bold: true }
                        InfoButton {
                            Accessible.name: "Lock threshold information"
                            explanation: "When armed, lock below this angle. 0° is fully closed."
                        }
                        Item { Layout.fillWidth: true }
                        Label { text: Math.round(threshold.value) + "°" }
                    }
                    Slider {
                        id: threshold
                        objectName: "thresholdEditor"
                        Layout.fillWidth: true
                        from: 5; to: 170; stepSize: 1
                        value: controller.threshold
                        onMoved: {
                            if (!pressed)
                                view.saveBehavior()
                        }
                        onPressedChanged: {
                            if (!pressed)
                                view.saveBehavior()
                        }
                    }
                    RowLayout {
                        Label { text: "Re-arm hysteresis" }
                        InfoButton {
                            Accessible.name: "Hysteresis information"
                            explanation: "Open above the threshold plus this margin to re-arm. Example: 45° + 5° means opening above 50°."
                        }
                        Item { Layout.fillWidth: true }
                        SpinBox {
                            id: hysteresis
                            objectName: "hysteresisEditor"
                            from: 0; to: Math.min(20, 179 - Math.round(threshold.value))
                            value: controller.hysteresis
                            editable: true
                            onValueModified: view.saveBehavior()
                        }
                        Label { text: "°" }
                    }
                    RowLayout {
                        Label { text: "Polling interval" }
                        InfoButton {
                            Accessible.name: "Polling interval information"
                            explanation: "Time between sensor readings. Shorter intervals respond faster; longer intervals use less power."
                        }
                        Item { Layout.fillWidth: true }
                        SpinBox {
                            id: interval
                            objectName: "intervalEditor"
                            from: 1; to: 40
                            value: Math.round(controller.interval * 4)
                            editable: true
                            onValueModified: view.saveBehavior()
                            textFromValue: function(value, locale) { return (value / 4).toFixed(2) }
                            valueFromText: function(text, locale) { return Math.round(Number.fromLocaleString(locale, text) * 4) }
                        }
                        Label { text: "sec" }
                    }
                    RowLayout {
                        ColumnLayout {
                            Layout.fillWidth: true
                            Label { text: "Dry run"; font.bold: true }
                            Label {
                                text: "Preview triggers without locking the screen."
                                Layout.fillWidth: true
                                wrapMode: Text.Wrap
                                opacity: 0.7
                            }
                        }
                        Switch {
                            id: dryRun
                            objectName: "dryRunEditor"
                            checked: controller.dryRun
                            onToggled: view.saveBehavior()
                        }
                    }
                }
            }
            Label {
                Layout.leftMargin: 28
                Layout.rightMargin: 28
                Layout.bottomMargin: 28
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: controller.event
                opacity: 0.8
            }
        }
    }
}
