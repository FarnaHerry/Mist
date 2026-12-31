// SPDX-License-Identifier: MIT
#include "applications.h"
#include <QCoreApplication>
#include <QHeaderView>
#include <QLineEdit>
#include <QMainWindow>
#include <QStyleOption>
#include <QTabBar>
#include <QTabWidget>
#include <QToolBar>
#include <QTreeView>

namespace Mist {
Applications::Applications()
    : name(qEnvironmentVariableIntValue("MIST_DISABLE_APP_ADAPTERS")==1
           ? QString() : QCoreApplication::applicationName().toLower()),
      glass(name=="mist-style-preview" || name=="dolphin" || name=="ark" ||
            name=="kcalc" || name=="kdialog" || name=="systemsettings" ||
            name=="xdg-desktop-portal-kde")
{
}

bool Applications::watchesWindows() const
{
    return glass || name=="konsole";
}

bool Applications::glassMenu() const
{
    return watchesWindows() || name=="plasmashell";
}

bool Applications::glassWindow(const QWidget *w) const
{
    return (glass && (w->windowType()==Qt::Window || w->windowType()==Qt::Dialog)) ||
           settingsDialog(w);
}

WindowRole Applications::windowRole(const QWidget *w) const
{
    if (name=="kcalc" && w->inherits("KCalculator")) return WindowRole::Calculator;
    // System Settings paints two translucent Kirigami layers above this base.
    if (name=="systemsettings" && w->inherits("SettingsBase")) return WindowRole::Settings;
    if ((name=="dolphin" && w->inherits("DolphinMainWindow")) || settingsDialog(w) ||
        name=="ark" || name=="kdialog" || name=="xdg-desktop-portal-kde")
        return WindowRole::Window;
    return WindowRole::Default;
}

bool Applications::fileViewport(const QWidget *w) const
{
    auto *view = qobject_cast<QAbstractScrollArea *>(w->parentWidget());
    if (!view || view->viewport()!=w) return false;
    // The header has a separate, normally opaque viewport of its own.
    if (qobject_cast<QHeaderView *>(view))
        view=qobject_cast<QAbstractScrollArea *>(view->parentWidget());
    if (!view) return false;
    if (qobject_cast<QAbstractItemView *>(view) && settingsDialog(view->window())) return true;
    // KDirOperator also appears in embedded file choosers, e.g. in Ark.
    return glass && (view->property("mistFileView").toBool() ||
                     (name=="dolphin" && view->inherits("KItemListContainerViewport")) ||
                     (name=="ark" && view->inherits("ArchiveView")) ||
                     view->inherits("KDirOperatorDetailView") || view->inherits("KDirOperatorIconView"));
}

bool Applications::fileContainer(const QWidget *w) const
{
    return name=="dolphin" && w->inherits("KItemListContainer");
}

bool Applications::statusOverlay(const QWidget *w) const
{
    return name=="dolphin" && w->parentWidget() && w->inherits("DolphinStatusBar");
}

bool Applications::customButton(const QWidget *w) const
{
    // KCalc requests just the bevel and draws its own text and symbols.
    return name=="kcalc" && w && w->window()->property("_mistGlass").toInt()==1 &&
           w->inherits("KCalcButton");
}

bool Applications::settingsDialog(const QWidget *w) const
{
    return name=="konsole" && w->windowType()==Qt::Dialog && w->inherits("KPageDialog");
}

bool Applications::pageHeader(const QWidget *w) const
{
    return settingsDialog(w->window()) &&
           (w->objectName()=="KPageView::TitleWidget" || w->objectName()=="KPageView::Search");
}

bool Applications::watchTabs(const QWidget *w) const
{
    return name=="konsole" && qobject_cast<const QTabWidget *>(w);
}

bool Applications::terminalChrome(const QWidget *w) const
{
    if (!w || name!="konsole") return false;
    const auto *window=w->window();
    return qobject_cast<const QMainWindow *>(window) &&
           window->testAttribute(Qt::WA_TranslucentBackground);
}

bool Applications::tabStrip(const QTabWidget *tabs) const
{
    return tabs && tabs->documentMode() &&
           (tabs->tabPosition()==QTabWidget::North || tabs->tabPosition()==QTabWidget::South) &&
           terminalChrome(tabs);
}

// Konsole's Search Tabs panel is an unnamed child frame, not a popup
// window. Match its structure without depending on translated labels.
bool Applications::watchSearch(const QWidget *w) const
{
    if (name!="konsole") return false;
    const auto *frame=qobject_cast<const QFrame *>(w);
    return frame && frame->parentWidget()==frame->window() && terminalChrome(frame);
}

QTreeView *Applications::searchResults(const QWidget *w) const
{
    if (!watchSearch(w) || static_cast<const QFrame *>(w)->frameShape()!=QFrame::StyledPanel)
        return nullptr;
    const auto *edit=w->findChild<QLineEdit *>(Qt::FindDirectChildrenOnly);
    auto *tree=w->findChild<QTreeView *>(Qt::FindDirectChildrenOnly);
    return edit && !edit->hasFrame() && tree && tree->isHeaderHidden() && !tree->rootIsDecorated() ? tree : nullptr;
}

void Applications::adjustTool(QStyleOptionToolButton &label, const QWidget *w) const
{
    if (const auto *bar=w ? qobject_cast<const QTabBar *>(w->parentWidget()) : nullptr;
        bar && tabStrip(qobject_cast<const QTabWidget *>(bar->parentWidget())))
        label.state |= QStyle::State_AutoRaise;
    // Breeze may give docked tools a header palette from the previous mode.
    if (w && qobject_cast<const QToolBar *>(w->parentWidget()) &&
        (w->window()->property("_mistGlass").toInt()==1 || name=="konsole")) {
        const auto group=label.palette.currentColorGroup();
        label.palette=w->window()->palette();
        label.palette.setCurrentColorGroup(group);
    }
}

} // namespace Mist
