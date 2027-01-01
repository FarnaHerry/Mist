// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include <KWindowEffects>
#include <QAbstractButton>
#include <QApplication>
#include <QComboBox>
#include <QDialog>
#include <QLineEdit>
#include <QListView>
#include <QMainWindow>
#include <QMenu>
#include <QMouseEvent>
#include <QPainter>
#include <QPainterPath>
#include <QScrollBar>
#include <QSplitterHandle>
#include <QTabBar>
#include <QTabWidget>
#include <QTreeView>
#include <QWindow>

using namespace Mist;

void MistStyle::updateWindowEffects(QWidget *w)
{
    if (!w->windowHandle() || QGuiApplication::platformName()=="offscreen") return;
    QRegion region;
    if (w->property("_mistGlass").toInt()==2) {
        if (baseStyle()->objectName()==QStringLiteral("breeze")) menuShadow.update(w);
        QPainterPath path;
        path.addRoundedRect(w->rect(), preferences().menuRadius, preferences().menuRadius);
        region = QRegion(path.toFillPolygon().toPolygon());
    }
    KWindowEffects::enableBlurBehind(w->windowHandle(), true, region);
}

namespace {
void releaseGlass(QWidget *w)
{
    if (w->windowHandle() && !QCoreApplication::closingDown())
        KWindowEffects::enableBlurBehind(w->windowHandle(), false);
    w->setProperty("_mistGlass", QVariant());
    if (!w->testAttribute(Qt::WA_WState_Created) && w->property("_mistAlphaSurface").toBool()) {
        w->setAttribute(Qt::WA_TranslucentBackground,false);
        w->setProperty("_mistAlphaSurface",QVariant());
    }
    if (const auto previous=w->property("_mistNoBackground"); previous.isValid()) {
        w->setAttribute(Qt::WA_NoSystemBackground, previous.toBool());
        w->setProperty("_mistNoBackground", QVariant());
    }
}

void restoreFindBar(QWidget *bar)
{
    if (!bar->property("_mistFindBar").toBool()) return;
    bar->setAutoFillBackground(true);
    bar->setProperty("_mistFindBar",QVariant());
}

void restoreSearchViewport(QWidget *viewport)
{
    if (!viewport->property("_mistTabSearchViewport").toBool()) return;
    viewport->setAutoFillBackground(true);
    viewport->setProperty("_mistTabSearchViewport",QVariant());
}

void restoreSearchPanel(QWidget *panel)
{
    if (!panel->property("_mistTabSearch").toBool()) return;
    if (auto *tree=panel->findChild<QTreeView *>(Qt::FindDirectChildrenOnly))
        restoreSearchViewport(tree->viewport());
    panel->setProperty("_mistTabSearch",QVariant());
}

void restoreFileBackground(QWidget *w)
{
    if (!w->property("_mistFileViewport").toBool()) return;
    if (w->property("_mistStaticViewport").toBool()) {
        w->setAttribute(Qt::WA_StaticContents,false);
        w->setProperty("_mistStaticViewport",QVariant());
    }
    if (w->property("_mistScrollSurface").toBool()) {
        w->setAttribute(Qt::WA_OpaquePaintEvent,false);
        w->setProperty("_mistScrollSurface",QVariant());
    }
    w->setAutoFillBackground(true);
    w->setProperty("_mistFileViewport",QVariant());
}

void updateFileBackground(QWidget *w)
{
    // Also run on Show: new tabs and split panes may be polished before
    // Dolphin attaches them to their final window.
    const auto *window = w->window();
    const bool glass = window->property("_mistGlass").toInt() == 1;
    if (glass && w->autoFillBackground()) {
        w->setProperty("_mistFileViewport", true);
        w->setAutoFillBackground(false);
        // A non-native list can scroll the existing RGBA pixels if it paints
        // every exposed pixel itself. Headers and Dolphin's graphics view
        // retain their own painting paths.
        auto *view=w->parentWidget();
        if ((qobject_cast<QTreeView *>(view) || qobject_cast<QListView *>(view)) &&
            !w->testAttribute(Qt::WA_NativeWindow) && !w->testAttribute(Qt::WA_OpaquePaintEvent)) {
            w->setProperty("_mistScrollSurface",true);
            w->setAttribute(Qt::WA_OpaquePaintEvent);
            // Only the opt-in Wayland store preserves pixels across resizes.
            // Leave wrapping icon grids and custom graphics views alone.
            auto *tree = qobject_cast<QTreeView *>(view);
            if (tree && window->windowType()==Qt::Window &&
                (w->devicePixelRatioF()==1 || w->devicePixelRatioF()==2) &&
                !tree->wordWrap() && !tree->isRightToLeft() &&
                !w->testAttribute(Qt::WA_StaticContents) &&
                qApp->property("_mistResizeStore").toBool()) {
                w->setProperty("_mistStaticViewport",true);
                w->setAttribute(Qt::WA_StaticContents);
            }
        }
    } else if (!glass) {
        restoreFileBackground(w);
    }
}

} // namespace

void SurfaceFilter::prepare(QWidget *w) const
{
    if (!w->isWindow() || w->property("_mistGlass").isValid()) return;
    const bool popup = qobject_cast<QMenu *>(w) || w->windowType()==Qt::ToolTip || comboPopup(w);
    // A live style change unpolishes and then polishes the same native
    // window. Qt keeps its alpha channel. Only reclaim surfaces we created.
    const bool translucent=w->testAttribute(Qt::WA_TranslucentBackground);
    if (translucent && !w->property("_mistAlphaSurface").toBool()) {
        if (popup) w->setProperty("_mistGlass", 2);
        return;
    }
    if (!translucent && w->testAttribute(Qt::WA_WState_Created)) return;
    if (!popup && !apps.glassWindow(w)) return;
    w->setProperty("_mistGlass",popup ? 2 : 1);
    w->setProperty("_mistNoBackground",w->testAttribute(Qt::WA_NoSystemBackground));
    if (!translucent) {
        w->setProperty("_mistAlphaSurface",true);
        w->setAttribute(Qt::WA_TranslucentBackground);
    } else {
        w->setAttribute(Qt::WA_NoSystemBackground);
    }
}

bool SurfaceFilter::eventFilter(QObject *obj, QEvent *event)
{
    // Some dialogs create a native window before polish. A title change
    // gives us an earlier opportunity without inspecting the title text.
    // ChildAdded is too early for arbitrary dialogs still setting up their background.
    if (event->type()==QEvent::WindowTitleChange ||
        (event->type()==QEvent::ChildAdded && apps.watchesChildren())) {
        if (auto *w=qobject_cast<QWidget *>(obj);
            w && w->isWindow() && (qobject_cast<QMainWindow *>(w) || qobject_cast<QDialog *>(w)))
            prepare(w);
    }
    return false;
}

bool MistStyle::paintGlassGutter(QPainter *p, const QRect &rect, const QWidget *widget) const
{
    // Qt can fill the scrollbar strip independently of the viewport.
    const auto *area = qobject_cast<const QAbstractScrollArea *>(widget);
    if (!area) return false;
    const auto *window = area->window();
    const bool search=area->viewport()->property("_mistTabSearchViewport").toBool();
    if (!search && (window->property("_mistGlass").toInt()!=1 ||
        !(apps.fileContainer(area) || area->viewport()->property("_mistFileViewport").toBool())))
        return false;
    const Colors c(window->palette());
    p->save();
    p->setCompositionMode(QPainter::CompositionMode_Source);
    p->fillRect(rect, search ? menuBackdrop(c) : backdrop(window,c));
    p->restore();
    return true;
}

QColor MistStyle::backdrop(const QWidget *window, const Colors &c) const
{
    return windowColor(apps.windowRole(window), c, window->property("mistOpacity"));
}

void MistStyle::polish(QApplication *app) {
    QProxyStyle::polish(app);
    if (apps.enabled()) app->installEventFilter(&surfaceFilter);
}

void MistStyle::unpolish(QApplication *app) {
    app->removeEventFilter(&surfaceFilter);
    QProxyStyle::unpolish(app);
}

void MistStyle::drawSearchPanel(QPainter *p, const QRect &rect, const Colors &c)
{
    // Replace the terminal pixels inside the panel. Blending over
    // them would leave the command output visible behind results.
    p->save();
    p->setCompositionMode(QPainter::CompositionMode_Source);
    box(p,rect,preferences().menuRadius,menuBackdrop(c));
    p->setCompositionMode(QPainter::CompositionMode_SourceOver);
    box(p,rect,preferences().menuRadius,Qt::transparent,c.edge);
    p->restore();
}

void MistStyle::updateFindBar(QWidget *bar)
{
    if (!apps.terminalFindBar(bar) || !apps.terminalChrome(bar)) {
        restoreFindBar(bar);
    } else if (bar->autoFillBackground()) {
        bar->setProperty("_mistFindBar",true);
        bar->setAutoFillBackground(false);
    }
}

// Search results share their frame's surface. Resolve the structure outside
// the paint path, including when a hidden panel is shown again.
void MistStyle::updateSearchPanel(QWidget *w)
{
    if (auto *tree=apps.searchResults(w)) {
        w->setProperty("_mistTabSearch",true);
        auto *viewport=tree->viewport();
        if (viewport->autoFillBackground()) {
            viewport->setProperty("_mistTabSearchViewport",true);
            viewport->setAutoFillBackground(false);
        }
    } else {
        restoreSearchPanel(w);
    }
}

void MistStyle::polish(QWidget *w)
{
    const bool hadHover=w->testAttribute(Qt::WA_Hover);
    QProxyStyle::polish(w);
    if (apps.terminalFindBar(w)) {
        w->installEventFilter(this);
        if (w->isVisible()) updateFindBar(w);
    }
    if (apps.watchSearch(w)) {
        updateSearchPanel(w);
        w->installEventFilter(this);
    }
    // Breeze fills the page header independently of the dialog. Both
    // containers display their content in children (label and search field).
    if (apps.pageHeader(w)) {
        w->setProperty("_mistPageHeader",true);
        w->installEventFilter(this);
    }
    // These file views fill their child viewport independently of the window.
    if (apps.fileViewport(w)) {
        updateFileBackground(w);
        w->installEventFilter(this);
    }
    if (apps.statusOverlay(w)) w->installEventFilter(this);
    if (apps.watchTabs(w))
        w->installEventFilter(this);
    if (qobject_cast<QAbstractButton *>(w) || qobject_cast<QLineEdit *>(w) ||
        qobject_cast<QComboBox *>(w) || qobject_cast<QAbstractSpinBox *>(w) ||
        qobject_cast<QAbstractSlider *>(w) || qobject_cast<QSplitterHandle *>(w) || multiLine(w)) {
        if (!w->property("_mistPreviousHover").isValid())
            w->setProperty("_mistPreviousHover",hadHover);
        w->setAttribute(Qt::WA_Hover);
        w->installEventFilter(this);
    }
    if (w->isWindow()) {
        // Dialogs may opt into custom painting after setting a title.
        if (w->property("_mistGlass").toInt()==1 && !apps.glassWindow(w))
            releaseGlass(w);
        else
            surfaceFilter.prepare(w);
        if (w->property("_mistGlass").isValid()) {
            w->installEventFilter(this);
            if (w->isVisible()) updateWindowEffects(w);
        }
    }
}

void MistStyle::unpolish(QWidget *w)
{
    w->removeEventFilter(this);
    restoreFileBackground(w);
    restoreFindBar(w);
    restoreSearchPanel(w);
    restoreSearchViewport(w);
    if (w->property("_mistPageHeader").toBool()) w->setProperty("_mistPageHeader",QVariant());
    if (auto *anim = fades.take(w)) { anim->stop(); anim->deleteLater(); }
    if (w->property("_mistGlass").isValid()) releaseGlass(w);
    QProxyStyle::unpolish(w);
    if (const auto previous=w->property("_mistPreviousHover"); previous.isValid()) {
        w->setAttribute(Qt::WA_Hover,previous.toBool());
        w->setProperty("_mistPreviousHover",QVariant());
    }
}

bool MistStyle::eventFilter(QObject *obj, QEvent *ev)
{
    auto *w = qobject_cast<QWidget *>(obj);
    if (!w) return false;
    if (ev->type()==QEvent::Enter || ev->type()==QEvent::Leave) {
        if (auto *bar=qobject_cast<QScrollBar *>(w); bar && bar->isSliderDown()) return false;
        if (!w->isWindow()) transition(w, ev->type()==QEvent::Enter);
    } else if (ev->type()==QEvent::MouseButtonRelease) {
        auto *bar=qobject_cast<QScrollBar *>(w);
        if (bar && bar->isSliderDown() && !bar->rect().contains(static_cast<QMouseEvent *>(ev)->pos()))
            transition(bar, false);
    } else if ((ev->type()==QEvent::Show || ev->type()==QEvent::ParentChange) &&
               (apps.terminalFindBar(w) || w->property("_mistFindBar").toBool())) {
        updateFindBar(w);
    } else if (!w->isWindow() && (ev->type()==QEvent::Show || ev->type()==QEvent::ParentChange)) {
        if (apps.watchSearch(w) || w->property("_mistTabSearch").toBool()) updateSearchPanel(w);
        if (apps.fileViewport(w)) updateFileBackground(w);
        else restoreFileBackground(w);
    } else if (w->isWindow() &&
               ((ev->type()==QEvent::PaletteChange && qApp->property("_mistResizeStore").toBool()) ||
                (ev->type()==QEvent::DynamicPropertyChange &&
                 static_cast<QDynamicPropertyChangeEvent *>(ev)->propertyName()=="mistOpacity"))) {
        // Parent-only updates skip independently painted viewports.
        for (auto *view:w->findChildren<QAbstractItemView *>()) {
            if (view->viewport()->property("_mistScrollSurface").toBool())
                view->viewport()->update();
        }
    } else if (w->isWindow() && (ev->type()==QEvent::Show || ev->type()==QEvent::Resize)) {
        const int kind=w->property("_mistGlass").toInt();
        if (kind && (ev->type()==QEvent::Show || (kind==2 && w->isVisible()))) updateWindowEffects(w);
    } else if (ev->type()==QEvent::Paint) {
        if (auto *tabs=qobject_cast<QTabWidget *>(w); apps.tabStrip(tabs)) {
            // The corner actions sit outside QTabBar. Cover the whole strip,
            // including the seam up to the terminal, never the terminal itself.
            const auto *bar=tabs->tabBar();
            const auto *page=tabs->currentWidget();
            if (!page || !bar->isVisible()) return false;
            QRect strip=tabs->rect();
            const QRect content(page->mapTo(tabs,QPoint()),page->size());
            if (tabs->tabPosition()==QTabWidget::North) strip.setBottom(content.top()-1);
            else strip.setTop(content.bottom()+1);
            if (static_cast<QPaintEvent *>(ev)->region().intersects(strip)) {
                QPainter p(tabs);
                p.setCompositionMode(QPainter::CompositionMode_Source);
                p.fillRect(strip,konsoleBackdrop(Colors(tabs->window()->palette()).dark));
            }
            return true;
        }
        if (w->property("_mistFindBar").toBool()) {
            QPainter p(w);
            drawSearchPanel(&p,w->rect(),Colors(w->window()->palette()));
            return true;
        }
        const bool status=apps.statusOverlay(w);
        const bool header=w->property("_mistPageHeader").toBool();
        if (!w->isWindow() && !status && !header && !w->property("_mistScrollSurface").toBool()) return false;
        if (comboPopup(w) && w->property("_mistGlass").toInt()==2) {
            // Breeze paints this popup from its own filter before QFrame.
            QPainter p(w);
            p.setCompositionMode(QPainter::CompositionMode_Source);
            p.fillRect(w->rect(),Qt::transparent);
            p.setCompositionMode(QPainter::CompositionMode_SourceOver);
            QStyleOption opt;
            opt.initFrom(w);
            drawPrimitive(PE_PanelMenu,&opt,&p,w);
            return true;
        }
        const auto *window = w->window();
        if (window->property("_mistGlass").toInt()!=1) return false;
        QPainter p(w);
        p.setCompositionMode(QPainter::CompositionMode_Source);
        const Colors c(window->palette());
        const auto fill = backdrop(window, c);
        if (!status) {
            // Qt clips this to the dirty region. Source replaces old rows
            // with the window's exact alpha before the item delegate paints.
            p.fillRect(w->rect(), fill);
            if (header) return true;
        } else {
            // The compact counter overlays the file view. Replace the pixels
            // underneath it so filenames cannot bleed through the label.
            // Dolphin draws its text, progress and zoom controls as children.
            const bool full = w->width() >= w->parentWidget()->width();
            constexpr int radius = 6;
            QRectF frame(w->rect());
            frame.adjust(w->isRightToLeft() && !full ? 0 : -radius, 0,
                         w->isLeftToRight() && !full ? 0 : radius, radius);
            p.setRenderHint(QPainter::Antialiasing);
            p.setPen(Qt::NoPen);
            p.setBrush(fill);
            p.drawRoundedRect(frame, radius, radius);
            p.setCompositionMode(QPainter::CompositionMode_SourceOver);
            box(&p,frame,radius,Qt::transparent,c.edge);
            return true;
        }
    }
    return false;
}
