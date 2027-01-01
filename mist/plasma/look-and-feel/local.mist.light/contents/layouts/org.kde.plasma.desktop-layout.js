// Loaded by Plasma on initial setup or when applying the desktop layout.
// Plasma does not import arbitrary effect groups from look-and-feel defaults.
ConfigFile("kwinrc", "Effect-blur").writeEntry("BlurStrength", 6)
loadTemplate("local.mist.top")
loadTemplate("local.mist.dock")
for (const d of desktopsForActivity(currentActivity())) {
    d.wallpaperPlugin = "org.kde.image"
}
ConfigFile("plasmanotifyrc", "Notifications").writeEntry("PopupPosition", "TopRight")
ConfigFile("kwinrc", "ScreenEdges").writeEntry("RemainActiveOnFullscreen", true)
const appearance = ConfigFile("kdeglobals", "KDE")
appearance.writeEntry("DefaultLightLookAndFeel", "local.mist.light")
appearance.writeEntry("DefaultDarkLookAndFeel", "local.mist.glass")
