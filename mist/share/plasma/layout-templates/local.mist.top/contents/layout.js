function segment(alignment) {
    var p = new Panel
    p.location = "top"
    p.height = alignment === "right" ? 46 : 30
    p.alignment = alignment
    p.lengthMode = "fit"
    p.floating = true
    p.hiding = "dodgewindows"
    return p
}
var leftBar = segment("left")
var menu = leftBar.addWidget("org.kde.plasma.kickoff")
menu.currentConfigGroup = []
menu.writeConfig("popupWidth", 615)
menu.writeConfig("popupHeight", 535)
menu.currentConfigGroup = ["General"]
menu.writeConfig("icon", "mist-launcher-symbolic")
var midBar = segment("center")
// The panel already contributes 4 px on the left, 8 on the right and 4 between applets.
function clockPadding(length) {
    var spacer = midBar.addWidget("org.kde.plasma.panelspacer")
    spacer.currentConfigGroup = ["General"]
    spacer.writeConfig("expanding", false)
    spacer.writeConfig("length", length)
}
clockPadding(8)
var clock = midBar.addWidget("org.kde.plasma.digitalclock")
clock.currentConfigGroup = []
clock.writeConfig("popupWidth", 546)
clock.writeConfig("popupHeight", 451)
clock.currentConfigGroup = ["Appearance"]
clock.writeConfig("dateDisplayFormat", 1)
clock.writeConfig("dateFormat", "custom")
clock.writeConfig("customDateFormat", "M月d日  ddd ")
clock.writeConfig("autoFontAndSize", false)
clock.writeConfig("fontSize", 9)
clock.writeConfig("fontWeight", 400)
clock.writeConfig("fontFamily", "Noto Sans CJK SC")
clockPadding(4)
var rightBar = segment("right")
var tray = rightBar.addWidget("org.kde.plasma.systemtray")
tray.currentConfigGroup = ["General"]
tray.writeConfig("shownItems", ["org.kde.plasma.battery", "org.kde.plasma.networkmanagement", "org.kde.plasma.volume"])
rightBar.addWidget("org.kde.plasma.showdesktop")
for (const bar of [leftBar, midBar, rightBar]) {
    bar.addWidget("local.mist.floating")
}
