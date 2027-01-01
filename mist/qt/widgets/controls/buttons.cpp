// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>

using namespace Mist;

bool MistStyle::isSwitch(const QWidget *w)
{
    return w && w->property("mistSwitch").toBool();
}

namespace {
bool isPrimary(const QStyleOptionButton *b, const QWidget *w)
{
    return (b && b->features.testFlag(QStyleOptionButton::DefaultButton))
            || (w && w->property("mistPrimary").toBool());
}
} // namespace

void MistStyle::drawButton(const QStyleOption *o, QPainter *p, const QWidget *w, bool tool) const
{
    const Colors c(o->palette);
    const State st=o->state;
    const bool pressed=st & State_Sunken, active=st & State_On, focus=st & State_HasFocus;
    const auto *b=qstyleoption_cast<const QStyleOptionButton *>(o);
    const bool primary=isPrimary(b,w);
    const qreal h=hover(o,w);
    const bool flat=(tool && (st & State_AutoRaise)) ||
                    (b && b->features.testFlag(QStyleOptionButton::Flat));
    QColor fill=flat ? QColor(Qt::transparent) : c.button, edge=flat ? QColor(Qt::transparent) : c.edge;
    if (primary) {
        fill=mix(c.accent, Qt::white, .17*h);
        if (pressed) fill=mix(c.accent, QColor("#142947"), .22);
        edge=Qt::transparent;
    } else {
        fill=mix(fill, alpha(c.accent,.16),h);
        edge=mix(edge,alpha(c.accent,.54),h);
        if (active || pressed) {
            fill=alpha(c.accent, pressed ? .32 : .2);
            edge=alpha(c.accent,.57);
        }
    }
    p->save();
    if (!(st & State_Enabled)) p->setOpacity(p->opacity()*.46);
    box(p,o->rect,8,fill,edge);
    if (focus && (st & State_KeyboardFocusChange)) ring(p,o->rect,c);
    p->restore();
}

void MistStyle::drawIndicator(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const auto st=o->state;
    const Colors c(o->palette);
    const QRect rect=o->rect;
    const bool on=st & State_On, enabled=st & State_Enabled;
    const bool radio=pe==PE_IndicatorRadioButton;
    const bool toggle=pe==PE_IndicatorCheckBox && isSwitch(w);
    const bool partial=st & State_NoChange;
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    if (!enabled) p->setOpacity(p->opacity()*.45);
    const qreal h=hover(o,w);
    const qreal radius=radio||toggle ? 12 : 5;
    const QRectF r(rect);
    box(p,r,radius,(on||partial) ? c.accent : (toggle ? c.rail : c.indicator),
        on||partial ? c.accent : mix(alpha(c.ink,.58),c.accent,h));
    p->setPen(Qt::NoPen);
    p->setBrush(on||partial ? c.on : c.ink);
    if (toggle) {
        const bool right=on != (o->direction==Qt::RightToLeft);
        const qreal size=r.height()*.35;
        p->drawEllipse(QPointF(right ? r.right()-r.height()/2 : r.left()+r.height()/2,r.center().y()),size,size);
    } else if (on || partial) {
        p->translate(r.center());
        const qreal unit=qMin(r.width(),r.height())/19.;
        p->scale(unit,unit);
        if (radio) p->drawEllipse(QPointF(0,0),4,4);
        else {
            p->setPen(QPen(c.on,2.1,Qt::SolidLine,Qt::RoundCap,Qt::RoundJoin));
            if (partial) p->drawLine(QPointF(-4.5,0),QPointF(4.5,0));
            else p->drawPolyline(QPolygonF{{-4.4,0},{-1.3,3.3},{4.9,-3.5}});
        }
    }
    p->restore();
}

void MistStyle::drawButtonControl(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const Colors c(o->palette);
    const State st=o->state;
    switch (ce) {
    case CE_PushButton:
        if (const auto *b=qstyleoption_cast<const QStyleOptionButton *>(o)) {
            drawButton(o,p,w,false);
            auto label=*b;
            if (isPrimary(b,w)) {
                label.palette.setColor(QPalette::ButtonText,c.on);
                label.palette.setColor(QPalette::WindowText,c.on);
                label.palette.setColor(QPalette::HighlightedText,c.on);
                label.features &= ~QStyleOptionButton::DefaultButton;
            } else if (st & State_On) label.palette.setColor(QPalette::ButtonText,c.accent);
            label.rect=subElementRect(SE_PushButtonContents,b,w);
            if (b->features & QStyleOptionButton::HasMenu) {
                label.features &= ~QStyleOptionButton::HasMenu;
                const int spacing=pixelMetric(PM_MenuButtonIndicator,b,w);
                auto arrow=label.rect;
                arrow.setLeft(arrow.right()-spacing);
                label.rect=visualRect(o->direction,b->rect,label.rect.adjusted(0,0,-spacing,0));
                chevron(p,visualRect(o->direction,b->rect,arrow),0,c.ink);
            }
            QProxyStyle::drawControl(CE_PushButtonLabel,&label,p,w);
            return;
        }
        break;
    case CE_CheckBox: case CE_RadioButton: {
        const bool radio=ce==CE_RadioButton;
        const auto *button=qstyleoption_cast<const QStyleOptionButton *>(o);
        if (!button) break;
        auto opt=*button;
        opt.rect=subElementRect(radio?SE_RadioButtonIndicator:SE_CheckBoxIndicator,o,w);
        drawPrimitive(radio?PE_IndicatorRadioButton:PE_IndicatorCheckBox,&opt,p,w);
        opt.rect=subElementRect(radio?SE_RadioButtonContents:SE_CheckBoxContents,o,w);
        QProxyStyle::drawControl(radio?CE_RadioButtonLabel:CE_CheckBoxLabel,&opt,p,w);
        if (st & State_HasFocus && st & State_KeyboardFocusChange) {
            p->save(); ring(p,o->rect,c,5); p->restore();
        }
        return;
    }
    default: break;
    }
    QProxyStyle::drawControl(ce,o,p,w);
}

void MistStyle::drawTool(const QStyleOptionToolButton *tool, QPainter *p, const QWidget *w) const
{
    using Tool=QStyleOptionToolButton;
    auto label=*tool;
    apps.adjustTool(label,w);
    const Colors c(label.palette);
    const bool split=tool->features & Tool::MenuButtonPopup;
    const bool menu=split || (tool->features & Tool::HasMenu);
    const bool delayed=!split && (tool->features & Tool::PopupDelay);
    const bool rtl=tool->direction==Qt::RightToLeft;
    if (tool->subControls & SC_ToolButton) drawButton(&label,p,w,true);
    auto arrow=subControlRect(CC_ToolButton,tool,SC_ToolButtonMenu,w);
    if (menu && !delayed && !arrow.isEmpty()) {
        if (rtl) label.rect.setLeft(arrow.right()+1);
        else label.rect.setRight(arrow.left()-1);
    }
    if (tool->subControls & SC_ToolButton) {
        label.features &= ~(Tool::HasMenu|Tool::MenuButtonPopup|Tool::PopupDelay);
        QProxyStyle::drawControl(CE_ToolButtonLabel,&label,p,w);
    }
    if (!menu || (split && !(tool->subControls & SC_ToolButtonMenu))) return;
    const bool hot=(tool->state & State_Enabled) && (tool->state & State_MouseOver)
                   && (tool->activeSubControls & SC_ToolButtonMenu);
    if (split && !arrow.isEmpty()) {
        const int x=rtl ? arrow.right() : arrow.left();
        p->fillRect(x,arrow.top()+6,1,arrow.height()-12,c.edge);
        if (hot) {
            p->save();
            box(p,arrow.adjusted(1,2,-1,-2),5,alpha(c.accent,.14));
            p->restore();
        }
    }
    chevron(p,arrow,0,hot ? c.accent : c.ink);
}
