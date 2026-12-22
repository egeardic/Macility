"""Variable-width macOS status item backed by the existing Qt menu actions."""
from AppKit import (
    NSApplication,
    NSApplicationActivationPolicyAccessory,
    NSImage,
    NSMenu,
    NSMenuItem,
    NSStatusBar,
    NSVariableStatusItemLength,
)
from Foundation import NSObject


class MenuActionTarget(NSObject):
    def activate_(self, sender):
        self.actions[sender.tag()].trigger()


def sync_action(item, action):
    item.setHidden_(not action.isVisible())
    item.setEnabled_(action.isEnabled())
    item.setState_(int(action.isChecked()))


class NativeStatusItem:
    def __init__(self, menu, logo_path):
        # On macOS 27 a regular application's status menu can fail to open in
        # another app's full-screen Space. Accessory apps retain menu bar access.
        NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyAccessory)
        self.bar = NSStatusBar.systemStatusBar()
        self.item = self.bar.statusItemWithLength_(NSVariableStatusItemLength)
        self.logo = NSImage.alloc().initWithContentsOfFile_(str(logo_path))
        self.logo.setSize_((18, 18))
        self.target = MenuActionTarget.alloc().init()
        self.target.actions = menu.actions()
        self.menu = NSMenu.alloc().initWithTitle_("Macility")
        self.menu.setAutoenablesItems_(False)
        for index, action in enumerate(self.target.actions):
            if action.isSeparator():
                item = NSMenuItem.separatorItem()
            else:
                item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
                    action.text(), "activate:", ""
                )
                item.setTarget_(self.target)
                item.setTag_(index)
            sync_action(item, action)
            action.changed.connect(lambda native=item, qt=action: sync_action(native, qt))
            self.menu.addItem_(item)
        self.item.setMenu_(self.menu)
        self.setMetrics("")

    def setMetrics(self, text):
        if self.item is None:
            return
        button = self.item.button()
        button.setImage_(None if text else self.logo)
        button.setTitle_(text)
        button.setToolTip_(text or "Macility")

    def hide(self):
        if self.item is not None:
            self.bar.removeStatusItem_(self.item)
            self.item = None
