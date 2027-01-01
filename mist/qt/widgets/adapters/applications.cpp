// SPDX-License-Identifier: MIT
#include "applications.h"
#include <QAbstractProxyModel>
#include <QCoreApplication>
#include <QDialog>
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

bool Applications::watchesChildren() const
{
    return glass || name=="konsole";
}

bool Applications::glassMenu(const QWidget *popup) const
{
    const auto *owner=popup ? popup->parentWidget() : nullptr;
    return glass || name=="konsole" || name=="plasmashell" ||
           (owner && owner->window()->property("_mistGlass").toInt()==1);
}

bool Applications::glassWindow(const QWidget *w) const
{
    return (glass && (w->windowType()==Qt::Window || w->windowType()==Qt::Dialog)) ||
           settingsDialog(w) || standardDialog(w);
}

WindowRole Applications::windowRole(const QWidget *w) const
{
    if (name=="kcalc" && w->inherits("KCalculator")) return WindowRole::Calculator;
    // System Settings paints two translucent Kirigami layers above this base.
    if (name=="systemsettings" && w->inherits("SettingsBase")) return WindowRole::Settings;
    // Only claimed surfaces reach the paint path. Keep the existing roles
    // for applications that already opt into window glass.
    if ((name=="dolphin" && w->inherits("DolphinMainWindow")) || (!glass && w->windowType()==Qt::Dialog) ||
        name=="ark" || name=="kdialog" || name=="xdg-desktop-portal-kde")
        return WindowRole::Window;
    return WindowRole::Default;
}

// A flat table can use QTreeView for sortable rows. Qualify the whole
// view, including its header, before removing either background.
static bool dialogResultView(QAbstractScrollArea *area)
{
    auto *tree=qobject_cast<QTreeView *>(area);
    if (!tree || tree->rootIsDecorated() || tree->isHeaderHidden() || !tree->isSortingEnabled() ||
        tree->selectionBehavior()!=QAbstractItemView::SelectRows || tree->header()->count()<2)
        return false;
    auto *model=tree->model();
    if (auto *proxy=qobject_cast<QAbstractProxyModel *>(model)) model=proxy->sourceModel();
    if (!qobject_cast<QAbstractTableModel *>(model)) return false;
    for (QAbstractScrollArea *part : {area,static_cast<QAbstractScrollArea *>(tree->header())}) {
        const auto *vp=part->viewport();
        if (part->testAttribute(Qt::WA_SetPalette) || vp->testAttribute(Qt::WA_SetPalette) ||
            part->testAttribute(Qt::WA_StyleSheet) || vp->testAttribute(Qt::WA_StyleSheet) ||
            vp->testAttribute(Qt::WA_NativeWindow)) return false;
        if (!vp->property("_mistFileViewport").toBool() &&
            (!vp->autoFillBackground() || vp->testAttribute(Qt::WA_OpaquePaintEvent))) return false;
    }
    return true;
}

bool Applications::fileViewport(const QWidget *w) const
{
    auto *view = qobject_cast<QAbstractScrollArea *>(w->parentWidget());
    if (!view || view->viewport()!=w) return false;
    // The header has a separate, normally opaque viewport of its own.
    if (qobject_cast<QHeaderView *>(view))
        view=qobject_cast<QAbstractScrollArea *>(view->parentWidget());
    if (!view) return false;
    if (qobject_cast<QAbstractItemView *>(view)) {
        const auto *window=view->window();
        if (settingsDialog(window)) return true;
        if (standardDialog(window)) return dialogResultView(view);
    }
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

bool Applications::standardDialog(const QWidget *w) const
{
    return !watchesChildren() && enabled() && w->windowType()==Qt::Dialog &&
           qobject_cast<const QDialog *>(w) && !w->windowFlags().testFlag(Qt::FramelessWindowHint) &&
           !w->autoFillBackground() && !w->testAttribute(Qt::WA_OpaquePaintEvent) &&
           !w->testAttribute(Qt::WA_PaintOnScreen) && !w->testAttribute(Qt::WA_StyleSheet) &&
           w->styleSheet().isEmpty() &&
           (!w->testAttribute(Qt::WA_NoSystemBackground) || w->property("_mistAlphaSurface").toBool());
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

// Konsole polishes the find bar before its terminal display joins the
// main window. Check the translucent window separately when the bar opens.
bool Applications::terminalFindBar(const QWidget *w) const
{
    return name=="konsole" && w->inherits("Konsole::IncrementalSearchBar") &&
           w->parentWidget() && w->parentWidget()->inherits("Konsole::TerminalDisplay");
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
