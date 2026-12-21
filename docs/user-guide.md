# User guide

## Using Macility

Open Macility and browse **All Tools** or select a category. Available utilities can be opened and configured from the catalogue or the Installed section. Planned tools are marked accordingly.

The menu bar icon provides quick access to the window and installed utilities. Closing the window keeps enabled tools running. Choose **Quit Macility** to stop all background services and exit.

In **Settings**, choose System, Light or Dark appearance. Enable **Open at login** to launch Macility in the menu bar whenever you sign in. Disable it to remove login startup.

## System Monitor

Open **System Monitor** and enable monitoring to view live overall CPU usage, memory utilization and GPU model information. Memory utilization represents total physical memory minus available memory. GPU information is loaded once when monitoring starts; temperature measurements are currently unavailable. Choose a refresh interval from one to ten seconds. Disabling monitoring stops all sampling.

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
