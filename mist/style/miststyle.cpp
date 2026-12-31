// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include <QLineEdit>
#include <QPainter>
#include <QStyleFactory>
#include <QStylePlugin>
#include <QTabWidget>
#include <QTreeView>

using namespace Mist;

namespace {
QStyle *makeBase()
{
    if (auto *base = QStyleFactory::create("Breeze")) return base;
    return QStyleFactory::create("Fusion");
}
} // namespace

MistStyle::MistStyle() : QProxyStyle(makeBase()) { preferences(); setObjectName("Mist"); }

QRect MistStyle::subElementRect(SubElement se,const QStyleOption *o,const QWidget *w) const
{
    // Keep the list and its scrollbar inside the panel's rounded corners.
    if (se==SE_ShapedFrameContents && apps.searchResults(w))
        return o->rect.adjusted(5,2,-5,-5);
    if (se==SE_CheckBoxContents && isSwitch(w))
        return visualRect(o->direction,o->rect,o->rect.adjusted(43,0,0,0));
    return QProxyStyle::subElementRect(se,o,w);
}

void MistStyle::drawPrimitive(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const auto st=o->state;
    const QRect rect=o->rect;
    switch(pe) {
    case PE_FrameTabBarBase:
        if (w && apps.tabStrip(qobject_cast<const QTabWidget *>(w->parentWidget()))) return;
        break;
    case PE_PanelButtonCommand: drawButton(o,p,w,false); return;
    case PE_PanelButtonTool: drawButton(o,p,w,true); return;
    case PE_IndicatorToolBarSeparator: {
        const Colors c(o->palette);
        const bool vertical=st & State_Horizontal;
        divider(p,vertical ? rect.adjusted(0,6,0,-6) : rect.adjusted(6,0,-6,0),vertical,c.edge);
        return;
    }
    case PE_IndicatorToolBarHandle: {
        const Colors c(o->palette);
        const bool vertical=st & State_Horizontal;
        QRectF grip=vertical ? QRectF(0,0,2,14) : QRectF(0,0,14,2);
        grip.moveCenter(QRectF(rect).center());
        divider(p,grip,vertical,alpha(c.ink,.32),2);
        return;
    }
    case PE_IndicatorTabClose: return drawTabClose(o,p,w);
    case PE_IndicatorBranch: case PE_IndicatorHeaderArrow:
    case PE_PanelItemViewItem: case PE_PanelItemViewRow:
        return drawViewPrimitive(pe,o,p,w);
    case PE_FrameGroupBox: {
        const Colors c(o->palette);
        const auto *frame=qstyleoption_cast<const QStyleOptionFrame *>(o);
        if (frame && (frame->features & QStyleOptionFrame::Flat)) return;
        p->save();
        box(p,rect,10,alpha(c.ink,c.dark ? .035 : .025),c.edge);
        p->restore();
        return;
    }
    case PE_FrameStatusBarItem: return;
    case PE_PanelStatusBar:
        if (w && w->window()->property("_mistGlass").toInt()==1) {
            p->fillRect(rect.left(),rect.top(),rect.width(),1,Colors(o->palette).edge);
            return;
        }
        break;
    case PE_PanelLineEdit: case PE_FrameLineEdit:
        if (auto *edit=qobject_cast<const QLineEdit *>(w); edit && !edit->hasFrame()) return;
        drawField(o,p,w); return;
    case PE_PanelTipLabel: case PE_PanelMenu: {
        return drawPopup(pe,o,p,w,apps.glassMenu());
    }
    case PE_FrameMenu: return;
    case PE_PanelScrollAreaCorner:
        if (paintGlassGutter(p,rect,w)) return;
        break;
    case PE_Frame:
        if (multiLine(w)) {
            drawField(o,p,w);
            return;
        }
        // Breeze can fill the entire framed scroll area behind its viewport.
        if (const auto *view=qobject_cast<const QAbstractItemView *>(w);
            view && view->viewport()->property("_mistFileViewport").toBool()) {
            p->save();
            box(p,rect,6,Qt::transparent,Colors(o->palette).edge);
            p->restore();
            return;
        }
        break;
    case PE_FrameTabWidget: {
        const Colors c(o->palette);
        p->save();
        box(p,rect,10,alpha(c.panel,.10),c.edge);
        p->restore();
        return;
    }
    case PE_IndicatorItemViewItemCheck: case PE_IndicatorCheckBox: case PE_IndicatorRadioButton: {
        return drawIndicator(pe,o,p,w);
    }
    default: break;
    }
    QProxyStyle::drawPrimitive(pe,o,p,w);
}

void MistStyle::drawControl(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const State st=o->state;
    switch (ce) {
    case CE_ItemViewItem: case CE_HeaderSection: case CE_HeaderEmptyArea: case CE_RubberBand:
        return drawViewControl(ce,o,p,w);
    case CE_Splitter: {
        const Colors c(o->palette);
        const bool vertical=st & State_Horizontal;
        const qreal h=st & State_Sunken ? 1. : hover(o,w);
        const auto r=QRectF(o->rect);
        const auto length=qMin(32.+12*h,vertical ? r.height() : r.width());
        QRectF grip=vertical ? QRectF(0,0,2,length) : QRectF(0,0,length,2);
        grip.moveCenter(r.center());
        divider(p,grip,vertical,mix(c.rail,c.accent,h),2+h);
        return;
    }
    case CE_ToolBoxTab: case CE_ToolBoxTabShape: case CE_TabBarTabShape:
        return drawTab(ce,o,p,w);
    case CE_MenuBarItem: case CE_MenuItem: return drawMenuItem(ce,o,p,w);
    case CE_ShapedFrame:
        if (w && w->property("_mistTabSearch").toBool()) {
            const Colors c(o->palette);
            // Replace the terminal pixels inside the panel. Blending over
            // them would leave the command output visible behind results.
            p->save();
            p->setCompositionMode(QPainter::CompositionMode_Source);
            box(p,w->rect(),preferences().menuRadius,menuBackdrop(c));
            p->setCompositionMode(QPainter::CompositionMode_SourceOver);
            box(p,w->rect(),preferences().menuRadius,Qt::transparent,c.edge);
            p->restore();
            return;
        }
        if (const auto *tree=qobject_cast<const QTreeView *>(w);
            tree && tree->viewport()->property("_mistTabSearchViewport").toBool()) {
            p->fillRect(6,0,tree->width()-12,1,Colors(o->palette).edge);
            return;
        }
        if (comboPopup(w)) {
            drawPrimitive(PE_PanelMenu,o,p,w);
            return;
        }
        if (const auto *frame=qstyleoption_cast<const QStyleOptionFrame *>(o);
            frame && frame->frameShape==QFrame::StyledPanel && multiLine(w)) {
            drawField(o,p,w);
            return;
        }
        break;
    case CE_ToolBar:
        // Konsole owns the translucent surface and requests whole-window blur.
        // Replace the opaque backing under both docked toolbars in one pass.
        if (apps.terminalChrome(w)) {
            // A toolbar can retain a separate Breeze header palette after a mode change.
            const Colors c(w->window()->palette());
            p->save();
            p->setCompositionMode(QPainter::CompositionMode_Source);
            p->fillRect(o->rect, konsoleBackdrop(c.dark));
            p->restore();
            return;
        }
        break;
    case CE_PushButtonBevel:
        if (apps.customButton(w)) {
            drawButton(o,p,w,false);
            return;
        }
        break;
    case CE_PushButton: case CE_CheckBox: case CE_RadioButton:
        return drawButtonControl(ce,o,p,w);
    case CE_ProgressBar:
        // Keep the base style's busy animation.
        if (auto *bar=qstyleoption_cast<const QStyleOptionProgressBar *>(o);
            bar && bar->maximum>bar->minimum)
            return drawProgress(bar,p);
        break;
    default: break;
    }
    QProxyStyle::drawControl(ce,o,p,w);
}

void MistStyle::drawComplexControl(ComplexControl cc, const QStyleOptionComplex *o,
                                   QPainter *p, const QWidget *w) const
{
    if (cc==CC_ScrollBar) {
        if (const auto *bar=qstyleoption_cast<const QStyleOptionSlider *>(o)) {
            drawScrollBar(bar,p,w);
            return;
        }
    }
    if (cc==CC_GroupBox) {
        if (const auto *group=qstyleoption_cast<const QStyleOptionGroupBox *>(o)) {
            auto content=*group;
            if (group->subControls & SC_GroupBoxFrame) {
                QStyleOptionFrame frame;
                frame.palette=group->palette;
                frame.state=group->state;
                frame.rect=subControlRect(cc,group,SC_GroupBoxFrame,w);
                frame.features=group->features;
                drawPrimitive(PE_FrameGroupBox,&frame,p,w);
                content.subControls &= ~SC_GroupBoxFrame;
            }
            QCommonStyle::drawComplexControl(cc,&content,p,w);
            return;
        }
    }
    if (cc==CC_Dial) {
        if (const auto *dial=qstyleoption_cast<const QStyleOptionSlider *>(o)) {
            drawDial(dial,p,w);
            return;
        }
    }
    if (cc==CC_ToolButton) {
        const auto *tool=qstyleoption_cast<const QStyleOptionToolButton *>(o);
        if (tool) {
            drawTool(tool,p,w);
            return;
        }
    }
    if (cc==CC_ComboBox || cc==CC_SpinBox) return drawFieldControl(cc,o,p,w);
    if (cc==CC_Slider) {
        if (auto *slider=qstyleoption_cast<const QStyleOptionSlider *>(o))
            return drawSlider(slider,p,w);
    }
    QProxyStyle::drawComplexControl(cc,o,p,w);
}

class MistPlugin final : public QStylePlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.qt-project.Qt.QStyleFactoryInterface" FILE "miststyle.json")
public:
    QStyle *create(const QString &key) override {
        return key.compare("Mist",Qt::CaseInsensitive)==0 ? new MistStyle : nullptr;
    }
};

#include "miststyle.moc"
