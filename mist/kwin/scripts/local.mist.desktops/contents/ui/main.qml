import QtQuick
import org.kde.kwin
import org.kde.ksvg as KSvg
import org.kde.plasma.core as PlasmaCore  // Register the active Plasma theme with KSvg.

Loader {
    id: indicator
    property KSvg.Svg theme: KSvg.Svg { imagePath: "widgets/tasks" }
    Connections {
        target: Workspace
        function onCurrentDesktopChanged(previous, current, screen) {
            if (!indicator.theme.hasElement("mist-group-normal")
                    || !current || !screen || Workspace.desktops.length < 2
                    || Workspace.isEffectActive("overview") || Workspace.isEffectActive("desktopgrid")) return
            if (!indicator.item) indicator.source = "DesktopPill.qml"
            indicator.item?.present(Workspace.clientArea(KWin.FullScreenArea, screen, current),
                                    Workspace.desktops.indexOf(current), Workspace.desktops.length, current.name)
        }
    }
}
