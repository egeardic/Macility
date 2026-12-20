import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    width: 900
    height: 690
    minimumWidth: 760
    minimumHeight: 620
    visible: false
    title: "Macility"
    color: palette.window
    property bool keepRunning: false
    property string page: "catalogue"
    property string category: "All Tools"
    readonly property bool contentReady: pageLoader.status === Loader.Ready &&
        (page !== "module" || (pageLoader.item && pageLoader.item.status === Loader.Ready))
    function openModule(index) {
        registry.select(index)
        page = "module"
    }
    onClosing: function(close) {
        if (keepRunning) {
            close.accepted = false
            hide()
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0
        Rectangle {
            objectName: "navigationSidebar"
            Layout.fillHeight: true
            Layout.preferredWidth: 218
            Layout.margins: 12
            Layout.rightMargin: 0
            radius: 14
            color: window.palette.alternateBase
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 5
                RowLayout {
                    Layout.leftMargin: 4
                    Layout.topMargin: 2
                    spacing: 6
                    Image {
                        objectName: "applicationLogo"
                        readonly property bool ready: status === Image.Ready
                        source: "../assets/logo.png"
                        sourceSize.width: 64
                        sourceSize.height: 64
                        Layout.preferredWidth: 32
                        Layout.preferredHeight: 32
                        fillMode: Image.PreserveAspectFit
                    }
                    Label {
                        text: "Macility"
                        font.pixelSize: 17
                        font.bold: true
                    }
                }
                Label {
                    Layout.topMargin: 6
                    Layout.leftMargin: 8
                    text: "Tools"
                    font.pixelSize: 12
                    opacity: 0.65
                    font.bold: true
                }
                Repeater {
                    model: registry.categories
                    delegate: NavigationItem {
                        required property string modelData
                        Layout.fillWidth: true
                        objectName: "category-" + modelData
                        text: modelData
                        highlighted: window.page === "catalogue" && window.category === modelData
                        onClicked: {
                            window.category = modelData
                            window.page = "catalogue"
                        }
                    }
                }
                Label {
                    Layout.topMargin: 12
                    Layout.leftMargin: 8
                    text: "Installed"
                    font.pixelSize: 12
                    font.bold: true
                    opacity: 0.65
                }
                Repeater {
                    model: registry.catalogue
                    delegate: NavigationItem {
                        required property int index
                        required property var modelData
                        Layout.fillWidth: true
                        objectName: "moduleNavigationItem"
                        text: modelData.name
                        highlighted: window.page === "module" && registry.selectedIndex === index
                        onClicked: window.openModule(index)
                    }
                }
                Item { Layout.fillHeight: true }
                NavigationItem {
                    objectName: "settingsNavigation"
                    Layout.fillWidth: true
                    text: "Settings"
                    highlighted: window.page === "settings"
                    onClicked: window.page = "settings"
                }
                NavigationItem {
                    objectName: "diagnosticsNavigation"
                    Layout.fillWidth: true
                    text: "Diagnostics"
                    highlighted: window.page === "diagnostics"
                    onClicked: window.page = "diagnostics"
                }
                Label {
                    Layout.topMargin: 6
                    Layout.leftMargin: 8
                    text: "v" + appVersion
                    font.pixelSize: 11
                    opacity: 0.6
                }
            }
        }
        Loader {
            id: pageLoader
            Layout.fillWidth: true
            Layout.fillHeight: true
            sourceComponent: window.page === "catalogue" ? cataloguePage :
                             window.page === "module" ? modulePage :
                             window.page === "settings" ? settingsPage : diagnosticsPage
        }
    }
    Component {
        id: cataloguePage
        Catalogue {
            category: window.category
            entries: registry.tools(category)
            onOpenModule: index => window.openModule(index)
        }
    }
    Component {
        id: modulePage
        Loader {
            id: moduleLoader
            function loadModule() {
                setSource(registry.view, {"controller": registry.controller})
            }
            Component.onCompleted: loadModule()
            Connections {
                target: registry
                function onSelectedChanged() { moduleLoader.loadModule() }
            }
        }
    }
    Component {
        id: settingsPage
        Settings { keepRunning: window.keepRunning }
    }
    Component {
        id: diagnosticsPage
        DiagnosticsView {}
    }
}
