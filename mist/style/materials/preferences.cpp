// SPDX-License-Identifier: MIT
#include "preferences.h"
#include <QFileInfo>
#include <QSettings>
#include <QStandardPaths>

namespace Mist {
const Preferences &preferences()
{
    static const Preferences snapshot = [] {
        Preferences values;
        const auto path = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation)
                        + QStringLiteral("/mistrc");
        if (!QFileInfo::exists(path) || QFileInfo(path).isSymLink()) return values;
        // Only plain integer entries in a single KConfig group are shared with Qt.
        QSettings config(path, QSettings::IniFormat);
        config.beginGroup("Mist");
        auto number = [&](const char *key, int low, int high, int fallback) {
            bool ok = false;
            const int n = config.value(QString::fromLatin1(key)).toInt(&ok);
            return ok && n >= low && n <= high ? n : fallback;
        };
        auto opacity = [&](const char *key, MistTheme::Surface &surface) {
            int percent = number(key, 0, 100, -1);
            if (percent >= 0) surface.opacity = percent / 100.;
        };
        opacity("WindowDark", values.windowDark);
        opacity("WindowLight", values.windowLight);
        opacity("SettingsDark", values.settingsDark);
        opacity("SettingsLight", values.settingsLight);
        opacity("CalculatorDark", values.calculatorDark);
        opacity("CalculatorLight", values.calculatorLight);
        opacity("MenuDark", values.menuDark);
        opacity("MenuLight", values.menuLight);
        for (bool dark : {false, true}) {
            int percent = number(dark ? "TerminalDark" : "TerminalLight", 0, 100, -1);
            if (percent >= 0)
                (dark ? values.terminalDark : values.terminalLight).setAlpha((percent * 255 + 50) / 100);
        }
        values.menuRadius = number("MenuRadius", 1, 32, values.menuRadius);
        values.motion = number("Motion", 0, 200, values.motion);
        return config.status() == QSettings::NoError ? values : Preferences{};
    }();
    return snapshot;
}
} // namespace Mist
