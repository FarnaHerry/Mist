# Mist · 雾璃

[简体中文](README.md) · English　|　[Preview](https://farnaherry.github.io/Mist/en/) · [Download v0.1.1](https://github.com/FarnaHerry/Mist/releases/tag/v0.1.1) · [Component guide in Chinese](https://github.com/FarnaHerry/Mist/blob/main/mist/README.md)

Mist is a glass desktop theme for KDE Plasma 6. Sunrise and moonlight share the same layout, so you can switch between light and dark without losing your panels or pinned apps.

![Light and dark desktops with matching island wallpapers](mist/previews/modes.jpg)

- **Floating panels** keep the launcher on the left, the clock in the center and the native system tray on the right. Press Alt + Space to open KRunner.
- **Centered dock** icons lift on hover. One dot marks a background window, two dots mark a group and a short line marks the active app.
- **System surfaces** share colors and icons across window decorations, Alt + Tab, volume indicators, the lock screen wallpaper and the logout menu.
- **Optional glass styles** cover Dolphin, System Settings, file dialogs, Konsole and other KDE utilities while keeping Breeze as the global application style.

## Mist Ice cursors · v0.1.1

![Mist Ice cursors against light and dark backgrounds](mist/previews/mist-ice.png)

Both themes now use Mist Ice. The set includes 35 shapes, animated wait and progress indicators, scalable Plasma cursors and 16 Xcursor sizes. [Try six cursor shapes](https://farnaherry.github.io/Mist/en/#ice) or [browse the cursor sources](https://github.com/FarnaHerry/Mist/tree/v0.1.1/mist/cursors).

**Upgrading from 0.1.0?** Run the installation and verification commands below from the new package. In Global Theme, reapply Mist with **Appearance → Cursors** selected. Leave **Desktop Layout** unchecked to keep your panels and pinned apps. Your cursor size stays the same.

## Install

Tested on Fedora KDE 45 with Plasma 6.8.4 and Wayland. Other Plasma versions may differ, especially in KRunner. Use Python 3.12 or newer, Bash, unzip, Qt 6's `qtpaths6` or `qtpaths-qt6`, and KDE 6 command-line tools. Enable the KWin Blur effect for blurred backgrounds.

Download [Mist-0.1.1.zip](https://github.com/FarnaHerry/Mist/releases/download/v0.1.1/Mist-0.1.1.zip) and run these commands as your regular user in the download directory. If you also downloaded the matching `SHA256SUMS`, verify it first with `sha256sum -c SHA256SUMS`.

```sh
unzip Mist-0.1.1.zip
cd Mist-0.1.1/mist
python3 install.py
python3 install.py --check
```

The installer sets up Mist, Tela icons and Mist Ice offline for the current user. It creates a compatibility link at `~/.icons/MistIce` when needed. From a source checkout, enter `mist/` and run just the two Python commands. Run the remaining commands from that same directory.

On desktops using systemd, enable session style synchronization. Log out and back in so Plasma and KRunner load the new files.

```sh
systemctl --user daemon-reload
systemctl --user enable --now mist-session.path
systemctl --user start mist-session.service
```

Open **System Settings → Global Theme** and choose the light or dark Mist theme.

- Select **Appearance** alone to keep your layout.
- Also select **Desktop Layout** for the three panels and dock shown above. **This rebuilds your panels and widgets. Back up your layout and pinned apps first.** The layout sets global KWin blur strength to 6/15.

### Optional glass effects for apps

Install Kvantum for Qt 6 (`kvantum` on Fedora), enable application synchronization, then reopen the affected applications.

```sh
systemctl --user enable --now mist-dolphin.path
systemctl --user start mist-dolphin.service
```

## Uninstall

Switch to another global theme and layout first. Skip the first two lines if you never enabled application synchronization.

```sh
systemctl --user disable --now mist-dolphin.path
python3 share/mist/dolphin.py --remove --notify
systemctl --user disable --now mist-session.path
python3 share/mist/session.py --remove --notify
python3 install.py --remove
systemctl --user daemon-reload
```

The installer moves Mist components to a backup directory and leaves shared Tela icons in place. Removal does not restore a previous panel layout.

## Website

GitHub Actions builds the [bilingual Astro site](https://farnaherry.github.io/Mist/en/) and deploys it to GitHub Pages. With Node.js 24 and pnpm 11, run `pnpm install --frozen-lockfile` followed by `pnpm dev` in the repository's `site/` directory. Open `/Mist/` on the local server.

## License

Mist's original work uses the [MIT License](LICENSE). The window decoration and bundled Tela icons retain their respective GPL licenses. See [licensing and credits](NOTICE.md).
