// SPDX-License-Identifier: MIT
#pragma once
#include "materials/painting.h"

class QStyleOptionToolButton;
class QTabWidget;
class QTreeView;
class QWidget;

namespace Mist {
// A style instance owns its application identity. Re-evaluate widget roles
// against the current parent, palette and surface on each attachment.
class Applications {
public:
    Applications();
    bool enabled() const { return !name.isEmpty(); }
    bool watchesChildren() const;
    bool glassWindow(const QWidget *) const;
    bool glassMenu(const QWidget *) const;
    WindowRole windowRole(const QWidget *) const;
    bool fileViewport(const QWidget *) const;
    bool fileContainer(const QWidget *) const;
    bool statusOverlay(const QWidget *) const;
    bool customButton(const QWidget *) const;
    bool pageHeader(const QWidget *) const;
    bool terminalChrome(const QWidget *) const;
    bool watchTabs(const QWidget *) const;
    bool tabStrip(const QTabWidget *) const;
    bool terminalFindBar(const QWidget *) const;
    bool watchSearch(const QWidget *) const;
    QTreeView *searchResults(const QWidget *) const;
    void adjustTool(QStyleOptionToolButton &, const QWidget *) const;

private:
    bool standardDialog(const QWidget *) const;
    bool settingsDialog(const QWidget *) const;
    const QString name;
    const bool glass;
};
} // namespace Mist
