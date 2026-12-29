# User guide

## Using Macility

Open Macility and browse **All Tools** or select a category. Available utilities can be opened and configured from the catalogue. The **Active Tools** section provides quick access to enabled utilities and updates automatically when monitoring is enabled or disabled. Planned tools are marked accordingly.

The menu bar item provides quick access to the window and active utilities. Disabled tools can be enabled from the catalogue. Macility runs as a menu bar accessory while the native status item is available, so it has no running Dock icon. Click the menu bar item and choose **Open Macility** to show the window, including when another app is full-screen. When System Monitor menu bar statistics are enabled, the native item expands to fit the selected readings. Closing the window keeps enabled tools running. Choose **Quit Macility** to stop all background services and exit.

In **Settings**, choose System, Light or Dark appearance. Enable **Open at login** to launch Macility in the menu bar whenever you sign in. Disable it to remove login startup.

## System Monitor

Open **System Monitor** and enable monitoring to view overall and individual CPU core utilization, memory pressure, used/available/wired/active/inactive memory, swap usage, GPU model, utilization and GPU memory accounting, and CPU/GPU temperatures where supported. Memory utilization represents total physical memory minus available memory. GPU model information is loaded once when monitoring starts. Temperature readings represent the hottest valid sensor for each component; the read-only SMC keys have been verified on an M1 Pro and may vary on other Macs. Unavailable readings display a dash.

The gauge arcs fill to the current reading and show Low, Medium or High. Usage gauges use 40% and 75% boundaries. Temperature gauges use 60°C and 80°C boundaries as visual indicators. Hover over an arc to see its ranges. Each chart retains the most recent 60 samples in memory. Choose a refresh interval from one to ten seconds; changing the interval clears history so the time scale remains consistent. Under **Display settings**, choose the dashboard cards and menu bar statistic. Drag the horizontal handle centered at the top of a card onto another card to move it to that position. Other cards slide into the preview arrangement while dragging; release to save the order. Preferences, including the card order, are restored when Macility launches. Disabling monitoring clears history, releases hardware resources and restores the standard menu bar icon.

## Network Monitor

Open **System → Network Monitor** and turn on **Monitoring**. The first rates appear after about two seconds. Download and upload show bytes per second on the primary macOS interface, including local traffic. For example, 1 MB/s means one million bytes transferred per second. These rates measure current activity, so an idle connection can show zero.

The graph keeps the latest 60 readings in memory, about two minutes. Both lines use the same scale. Peak is the highest rate in either direction during that window. Switching interfaces, losing the connection or waking after a long pause starts a fresh graph. Turning monitoring off stops sampling and clears the graph. Macility saves only your monitoring preference.

## Battery Monitor

Open **System → Battery Monitor** and turn on **Monitoring**. Macility reads the built-in battery immediately and every 30 seconds while enabled. The dashboard shows the charge percentage and whether the battery is charging, discharging, fully charged or plugged in without charging. macOS may omit time estimates while it recalculates them. Macs without an internal battery show a detection message.

**App energy use** ranks up to five running apps by estimated average power. Red bars indicate a charge of 20% or less or an app averaging at least 1 W. Green bars show higher charge or lower power use. The first sample takes about five seconds. Later samples use the time between refreshes. Macility groups each app with its child processes and compares macOS process energy counters across samples. Short-lived processes, inaccessible helpers, the display and other hardware may be missing from these estimates. App names and readings stay in memory. Check several intervals before deciding which tasks to pause.

**Ways to save battery** uses the latest readings, charge level and power profile. Under **Low Power Mode**, use the switch and approve the macOS prompt. This sets the on-battery profile and preserves the adapter profile. Macility checks the saved mode after the change. You can also open **Battery Settings** to manage it directly. Your selection persists when you stop monitoring.

Turning monitoring off clears the readings and stops sampling. Macility remembers your choice across launches.

## Lid Automation

Lid Automation monitors the angle of a compatible MacBook lid. It is available in the current preview, and real locking and login startup still need formal hardware verification. The development machine is an Apple silicon MacBook Pro 16-inch (M1 Pro, MacBookPro18,1). Other Mac models may use different sensors or have limited support.

### Configure monitoring

1. Select **Lid Automation** and turn on **Monitoring**.
2. Keep **Dry run** enabled while testing. The app reports whether a lock would occur without locking the screen.
3. Choose an angle under **Lock below** and set the hysteresis. For example, a threshold of 45° and hysteresis of 5° arms locking when the lid opens above 50°, then triggers once when it closes below 45°.
4. Set the polling interval in seconds. A shorter interval checks the sensor more frequently.
5. Open the lid above the re-arm angle, then lower it below the threshold to test the trigger.

Settings are saved as you change them. Slider values are saved when released, and the monitoring preference is restored the next time Macility launches.

### Enable real locking

macOS requires permission for Macility to send the screen-lock shortcut through System Events.

- In the **Lock permissions** card, use **Request access** to grant Automation access to System Events. This permission request does not lock the screen.
- Open the Accessibility settings pane and grant Macility access. On recent macOS versions, this pane may be named **Device Control and Data Access**.
- Select **Recheck permissions** after granting access. Real locking is paused until both checks pass.
- To verify locking, turn off dry run, open the lid above the re-arm angle and lower it below the lock threshold.

If macOS still reports a missing permission after you rebuild or replace the app, quit Macility, remove its previous permission entry and add the current application again. Development bundles use ad-hoc signatures, and macOS can associate an existing permission grant with a previous signature.

If you used the older Lid Guard prototype, disable its LaunchAgent (`com.ege.lidguard`) before using Macility monitoring so the two services do not compete for the sensor or lock the screen independently.

## Updates

In **Settings → Software Updates**, select **Check for Updates** to query the public GitHub Releases endpoint. The check runs only when requested and requires no account. It compares the installed version with the latest stable release and looks for a ZIP matching the Mac's architecture. The panel shows the time of the most recent completed check during the current app session and identifies failed attempts.

If an update is available, select **Install Update**. Macility shows the download size and progress, downloads and verifies the release, then quits, replaces the application bundle and relaunches. The installed application’s parent folder must be writable. Check the updated version in the sidebar. If installation fails, you can download the ZIP from the release page and replace the app manually. If GitHub is temporarily unavailable, use **View Releases** to open the release page in your browser.

Development installations should be updated via Git and restarted.

## Local settings and diagnostics

Macility keeps preferences in `~/Library/Application Support/Macility/`. The application and each utility have independent settings files. Replacing the application bundle preserves these files.

The **Diagnostics** page shows local application and module activity. Logs are stored in `~/Library/Logs/Macility/macility.log` with two rotated backups of up to 512 KiB each. Individual sensor readings are not logged on every poll.

Optional login startup uses `~/Library/LaunchAgents/com.macility.login.plist`. If you move the app to a different location, disable and re-enable **Open at login** to regenerate the launch command.
