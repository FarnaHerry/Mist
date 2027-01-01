// SPDX-License-Identifier: MIT
#pragma once
#include "generated/mist_theme.h"

namespace Mist {
struct Preferences {
    MistTheme::Surface windowDark = MistTheme::windowDark, windowLight = MistTheme::windowLight;
    MistTheme::Surface settingsDark = MistTheme::settingsDark, settingsLight = MistTheme::settingsLight;
    MistTheme::Surface calculatorDark = MistTheme::calculatorDark, calculatorLight = MistTheme::calculatorLight;
    MistTheme::Surface menuDark = MistTheme::menuDark, menuLight = MistTheme::menuLight;
    QColor terminalDark = MistTheme::terminalDark, terminalLight = MistTheme::terminalLight;
    int menuRadius = MistTheme::menuRadius;
    int motion = 100;
};

// Warmed by the style constructor. No file access or notifications during paint.
const Preferences &preferences();
} // namespace Mist
