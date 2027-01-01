# Mist · 雾璃

[简体中文](README.md) · English　|　[Preview](https://farnaherry.github.io/Mist/en/) · [Download v0.2.1](https://github.com/FarnaHerry/Mist/releases/tag/v0.2.1) · [Changelog](CHANGELOG.md#english) · [Component guide in Chinese](https://github.com/FarnaHerry/Mist/blob/main/mist/README.md)

Mist is a glass desktop theme for KDE Plasma 6. Sunrise and moonlight share the same layout, so you can switch between light and dark without losing your panels or pinned apps.

![Light and dark desktops with matching island wallpapers](mist/previews/modes.jpg)

- **Floating panels** keep the launcher on the left, the clock in the center and the native system tray on the right. Press Alt + Space to open KRunner.
- **Centered dock** icons lift on hover. One dot marks a background window, two dots mark a group and a short line marks the active app.
- **System surfaces** share colors and icons across window decorations, Alt + Tab, volume indicators, the lock screen wallpaper and the logout menu.
- **Native Qt 6 style** — Both themes select Mist by default, with glass backgrounds in Dolphin, System Settings, file dialogs, Konsole and compatible Qt dialogs such as KFind.

**[Changes in 0.2.1](CHANGELOG.md#english)** · This patch fixes tray menu corners and the Konsole find bar, and extends glass backgrounds to compatible Qt dialogs.

[Mist Settings](#mist-settings) previews light and dark backgrounds, corner radii and hover timing before you apply them. [See the settings window](mist/previews/mist-settings-light.png).

## Mist Ice cursors

![Mist Ice cursors against light and dark backgrounds](mist/previews/mist-ice.png)

Both themes now use Mist Ice. The set includes 35 shapes, animated wait and progress indicators, scalable Plasma cursors and 16 Xcursor sizes. [Try six cursor shapes](https://farnaherry.github.io/Mist/en/#ice) or [browse the cursor sources](https://github.com/FarnaHerry/Mist/tree/v0.2.1/mist/cursors).

**Upgrading from 0.1.0?** Run the installation and verification commands below from the new package. In Global Theme, reapply Mist with **Appearance → Cursors** selected. Leave **Desktop Layout** unchecked to keep your panels and pinned apps. Your cursor size stays the same.

## Install

Tested on Fedora KDE 45 with Plasma 6.8.4 and Wayland. Other Plasma versions may differ, especially in KRunner. Use Python 3.12 or newer, Bash, unzip, Qt 6's `qtpaths6` or `qtpaths-qt6`, and KDE 6 command-line tools. Enable the KWin Blur effect for blurred backgrounds.

Installing or upgrading to v0.2.1 builds the native style locally. The first build needs CMake 3.20+, a C++20 compiler, Qt 6 Widgets/QML, KDecoration3 6.8+ and KF6 CoreAddons and WindowSystem development files. On Fedora, the build packages include `cmake`, `gcc-c++`, `make`, `qt6-qtbase-devel`, `qt6-qtdeclarative-devel`, `kdecoration-devel`, `kf6-kcoreaddons-devel` and `kf6-kwindowsystem-devel`.

Run these commands as your regular user from the repository root. The first installs or upgrades Mist. The second verifies the installation.

```sh
python3 mist/install.py
python3 mist/install.py --check
```

The installer builds and tests the native plugin before installing the theme, preview, Tela icons and Mist Ice cursors. It sets up the Plasma login environment and enables palette and session synchronization on systemd desktops. Upgrades migrate recognized Mist settings and leave the system Kvantum installation and other themes in place. Log out and back in after the first install so launchers and background applications can find the plugin.

Open **System Settings → Global Theme** and choose **Mist Light** or **Mist Dark**.

- Select **Appearance** alone to keep your layout.
- Also select **Desktop Layout** for the three panels and dock shown above. **This rebuilds your panels and widgets. Back up your layout and pinned apps first.** The layout sets global KWin blur strength to 6/15.
- Both Mist variants default to zero blur noise so KWin can skip an extra blending pass. Personal noise settings take precedence. Switching away removes the Mist default.

## Mist Settings

After installing Mist, open **Mist Settings** from the application menu, click **设置中心** in the widget preview, or run `~/.local/bin/mist-style-preview --settings`. The interface is in Simplified Chinese. Preview and edit light and dark backgrounds independently without switching the desktop theme. Both modes share corner radii and Qt hover durations. Cancel or press Esc to discard pending edits.

- Click **应用** (Apply), restart Qt applications and Konsole processes, and log back in to refresh Plasma resources. Panel layouts, pins and terminal commands are preserved.
- **恢复雾璃默认值** (Restore Mist defaults) resets both drafts. Click Apply to save. KWin blur strength affects all themes. Mist writes it only when you change it and apply. Reset leaves the saved strength intact. Preview blur is approximate.
- Overrides in `~/.config/mistrc` take precedence over defaults and survive upgrades and uninstall. Existing files are backed up in `~/.local/share/mist-backups/settings-*/` before replacement. If a resource has local edits, review the file named in the warning.
- Actions on the **实验** (Experiments) tab take effect immediately after separate confirmation. Disabling managed launchers affects new processes. Restoring built-in KWin blur affects only this session.

## Source map

| Area | Source |
| --- | --- |
| Shared colors, dimensions, materials and generators | [core](mist/core/) |
| Application controls, menus and window backgrounds | [Qt Widgets](mist/qt/widgets/) |
| Shared QML and Kirigami dialog backgrounds | [Qt Quick](mist/qt/quick/) |
| Panels, desktop widgets, global themes and wallpapers | [Plasma](mist/plasma/) |
| Title bars, window decorations, switchers and scripts | [KWin](mist/kwin/) |
| Search field and terminal colors | [KRunner](mist/krunner/) · [Konsole](mist/konsole/) |
| Settings, preview and personal overrides | [settings](mist/settings/) |
| Installation, appearance switching and session services | [integration](mist/integration/) |
| Optional experiments and regression tests | [experiments](mist/experiments/) · [tests](mist/tests/) |

From the repository root, create a fresh directory with `build=$(mktemp -d)` and configure the native build with `cmake -S mist -B "$build"`. The installer maps sources to the same KDE user directories. Upgrading to this layout rebuilds the native plugins once. Kirigami dialog experiments remain opt-in.

## Customize theme materials

Edit [defaults.toml](mist/core/defaults.toml) to change the background and `opacity` (0 transparent, 1 opaque) for each mode. Qt menus and Konsole tab search share `qt_menu`. The top panel, dock, Plasma popups and KRunner share the `plasma` background and opacity, with separate corner radii. Notifications and Fcitx candidates have their own settings.

`selection` sets the top panel and dock accents, including native task indicators. The light workspace buttons use the same accent. After editing the [shared QML](mist/qt/quick/components/), run `python3 mist/core/generate.py --target desktop` to include the required files in each Plasma and KWin package. Appearance updates keep your existing panel layout.

Run `python3 mist/core/generate.py --check` from the repository root for a read-only comparison. Use `--source FILE --out STAGING_DIR` to preview generated files. Omit `--out` to update the repository. The default covers both packages. Use `--target desktop` or `--target fcitx` to generate just one. The original `python3 mist/glass.py` and `python3 mist/frames.py` commands still work.

Generation leaves your desktop unchanged. Builds and installs reject stale desktop files. For existing Mist Konsole profiles, only the color scheme binding is managed. The installer keeps your shell, font and starting directory. Uninstall keeps customized profile and color scheme pairs and saves a copy in `mist-backups/`. Reopen applications to load an updated Qt plugin and log back in after updating window decorations. The [Fcitx companion](fcitx5-mist-glass/README.md) still supports standalone install and restore.

Use `python3 mist/switch.py light`, `python3 mist/switch.py dark` or `python3 mist/switch.py breeze` to change the appearance while keeping panels, tray settings and the day/night schedule. The legacy `mist` and `yanmo` modes now change only the appearance by default. Pass `--migrate-panels` explicitly to migrate their panel widgets and tray settings.

When a global theme switch updates application colors, Mist uses `busctl` to ask KDE’s GTK integration to reread the color scheme and icon theme. Third-party applications control when they refresh. If the module or tool is unavailable, the desktop handles synchronization as usual.

To troubleshoot an application, start a separate process with `MIST_DISABLE_APP_ADAPTERS=1 konsole --separate`. This keeps the standard Mist controls and skips application-specific window and viewport handling. Launch normally to restore it. The optional [Wayland resize experiment](mist/experiments/wayland-resize/README.md) now builds the same style target with CMake. Set `CMAKE_PREFIX_PATH` for a separate Qt and KF6 SDK.

## Uninstall

```sh
python3 mist/install.py --remove
```

This stops Mist synchronization and removes the plugin, preview, login script and theme files. Backups go to `mist-backups/` in your user data directory. If Mist is active, its appearance defaults fall back to the corresponding Breeze theme. Shared Tela icons and panel layouts stay in place. If you use Mist-specific widgets, save your layout and switch layouts first to avoid missing widgets. Log out and back in when done.

## Website

GitHub Actions builds the [bilingual Astro site](https://farnaherry.github.io/Mist/en/) and deploys it to GitHub Pages. With Node.js 24 and pnpm 11, run `pnpm install --frozen-lockfile` followed by `pnpm dev` in the repository's `site/` directory. Open `/Mist/` on the local server.

## License

Mist's original work uses the [MIT License](LICENSE). The window decoration and bundled Tela icons retain their respective GPL licenses. See [licensing and credits](NOTICE.md).
