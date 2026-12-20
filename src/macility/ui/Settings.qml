import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: view
    required property bool keepRunning
    clip: true
    contentWidth: availableWidth
    ColumnLayout {
        width: view.availableWidth
        spacing: 18
        Label {
            Layout.topMargin: 28
            Layout.leftMargin: 28
            text: "Settings"
            font.pixelSize: 28
            font.bold: true
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            implicitHeight: settingsLayout.implicitHeight + 36
            radius: 14
            color: view.palette.base
            border.color: view.palette.mid
            ColumnLayout {
                id: settingsLayout
                anchors.fill: parent
                anchors.margins: 18
                spacing: 16
                RowLayout {
                    Layout.fillWidth: true
                    Label { text: "Appearance"; Layout.fillWidth: true }
                    ComboBox {
                        objectName: "appearanceEditor"
                        model: ["System", "Light", "Dark"]
                        currentIndex: model.indexOf(appSettings.appearance)
                        onActivated: appSettings.setAppearance(currentText)
                    }
                }
                Label {
                    Layout.fillWidth: true
                    visible: text.length > 0
                    text: appSettings.status
                    wrapMode: Text.Wrap
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 1
                    color: view.palette.mid
                }
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        Label { text: "Open at login"; font.bold: true }
                        Label {
                            text: "Start Macility in the menu bar when you sign in."
                            Layout.fillWidth: true
                            wrapMode: Text.Wrap
                            opacity: 0.7
                        }
                    }
                    Switch {
                        objectName: "loginStartup"
                        checked: startup.enabled
                        onToggled: startup.setEnabled(checked)
                    }
                }
                Label {
                    Layout.fillWidth: true
                    text: startup.status
                    visible: text.length > 0
                    wrapMode: Text.Wrap
                    opacity: 0.8
                }
                Label {
                    Layout.fillWidth: true
                    visible: view.keepRunning
                    text: "Closing the window keeps enabled tools running in the menu bar."
                    wrapMode: Text.Wrap
                    opacity: 0.7
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.leftMargin: 28
            Layout.rightMargin: 28
            Layout.bottomMargin: 28
            implicitHeight: updateLayout.implicitHeight + 36
            radius: 14
            color: view.palette.base
            border.color: view.palette.mid
            ColumnLayout {
                id: updateLayout
                anchors.fill: parent
                anchors.margins: 18
                spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    ColumnLayout {
                        Layout.fillWidth: true
                        Label { text: "Software Updates"; font.bold: true }
                        Label { text: "Installed version " + appVersion; opacity: 0.7 }
                    }
                    BusyIndicator {
                        running: updates.busy
                        visible: running
                        implicitWidth: 24
                        implicitHeight: 24
                    }
                    Button {
                        objectName: "checkForUpdates"
                        text: "Check for Updates"
                        enabled: !updates.busy
                        onClicked: updates.check()
                    }
                }
                Label {
                    objectName: "updateStatus"
                    Layout.fillWidth: true
                    text: updates.status
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                }
                Label {
                    objectName: "lastUpdateCheck"
                    Layout.fillWidth: true
                    text: updates.lastCheck
                    opacity: 0.7
                    wrapMode: Text.Wrap
                    font.pixelSize: 12
                }
                Label {
                    Layout.fillWidth: true
                    visible: updates.notes.length > 0
                    text: updates.notes
                    textFormat: Text.PlainText
                    wrapMode: Text.Wrap
                }
                Label {
                    objectName: "updateDownloadSize"
                    visible: updates.downloadSize.length > 0
                    text: "Download size: " + updates.downloadSize
                    opacity: 0.7
                }
                ProgressBar {
                    objectName: "updateDownloadProgress"
                    Layout.fillWidth: true
                    visible: updates.downloading
                    value: updates.downloadProgress
                }
                RowLayout {
                    Button {
                        objectName: "downloadUpdate"
                        visible: updates.downloadUrl.length > 0
                        enabled: !updates.busy
                        text: updates.canInstall ? "Install Update" : "Download Update"
                        onClicked: {
                            if (updates.canInstall) updates.install()
                            else Qt.openUrlExternally(updates.downloadUrl)
                        }
                    }
                    Button {
                        text: "View Releases"
                        onClicked: Qt.openUrlExternally(updates.releasesUrl)
                    }
                }
                Label {
                    Layout.fillWidth: true
                    visible: updates.downloadUrl.length > 0
                    text: updates.canInstall
                          ? "Macility will download the update and restart automatically. Your settings are kept."
                          : "Development installations can be updated via Git and restarted."
                    wrapMode: Text.Wrap
                    opacity: 0.7
                }
            }
        }
    }
}
