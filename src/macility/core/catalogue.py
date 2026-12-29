"""Roadmap entries shown alongside dynamically discovered modules."""
CATEGORIES = ("All Tools", "System", "Productivity", "Devices", "Automation")

# The registry replaces planned entries when a module with the same ID exists.
ROADMAP = (
    ("system_monitor", "System Monitor", "System", "CPU, memory and temperatures"),
    ("battery_monitor", "Battery Monitor", "System", "Charge, app energy use and Low Power Mode"),
    ("network_monitor", "Network Monitor", "System", "Connection and live traffic speeds"),
    ("display_tools", "Display Tools", "Devices", "Brightness and display automation"),
    ("clipboard", "Clipboard", "Productivity", "Searchable local clipboard history"),
    ("window_manager", "Window Manager", "Productivity", "Window positions and layouts"),
    ("command_bar", "Command Bar", "Productivity", "Searchable commands and quick actions"),
    ("quick_toggles", "Quick Toggles", "Automation", "Frequently used system shortcuts"),
    ("audio_manager", "Audio Manager", "Devices", "Audio input, output and volume"),
    ("device_manager", "Device Manager", "Devices", "Bluetooth and connected devices"),
    ("lid_automation", "Lid Automation", "Automation", "Lock your Mac at a chosen lid angle"),
)


def catalogue_entries(definitions, category):
    entries = {
        identifier: {
            "name": name, "category": group, "description": description, "index": -1,
        }
        for identifier, name, group, description in ROADMAP
    }
    for index, definition in enumerate(definitions):
        entries[definition.identifier] = {
            "name": definition.name,
            "category": definition.category,
            "description": entries.get(definition.identifier, {}).get("description", ""),
            "index": index,
        }
    return [
        entry for entry in entries.values()
        if category == "All Tools" or entry["category"] == category
    ]
