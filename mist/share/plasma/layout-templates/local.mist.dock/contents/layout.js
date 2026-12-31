var dock = new Panel
dock.location = "bottom"
dock.alignment = "center"
dock.lengthMode = "fit"
dock.height = 68
dock.floating = true
dock.hiding = "dodgewindows"
// Match the original panel: let the native task manager supply the launchers.
dock.addWidget("org.kde.plasma.icontasks")
dock.addWidget("local.mist.indicators")
dock.addWidget("local.mist.hover")
