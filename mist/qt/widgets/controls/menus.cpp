// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>

using namespace Mist;

void MistStyle::drawPopup(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w, bool mistApp) const
{
    const Colors c(o->palette);
    const QRect rect=o->rect;
    const bool glass = w && w->property("_mistGlass").toInt()==2;
    QColor fill = mistApp && pe==PE_PanelMenu ? menuBackdrop(c) : alpha(c.panel, mistApp ? .88 : .93);
    if (!glass) fill.setAlpha(255);
    p->save();
    box(p,rect,preferences().menuRadius,fill,c.edge);
    p->restore();
}

void MistStyle::drawMenuItem(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const Colors c(o->palette);
    const State st=o->state;
    switch (ce) {
    case CE_MenuBarItem:
        if (const auto *item=qstyleoption_cast<const QStyleOptionMenuItem *>(o)) {
            auto label=*item;
            if (st & State_Enabled && st & (State_Selected|State_Sunken|State_MouseOver)) {
                p->save();
                box(p,o->rect.adjusted(1,1,-1,-1),7,alpha(c.accent,st & State_Sunken ? .23 : .13));
                p->restore();
            }
            label.state &= ~(State_Selected|State_Sunken|State_MouseOver);
            QCommonStyle::drawControl(ce,&label,p,w);
            return;
        }
        break;
    case CE_MenuItem:
        if (auto *m=qstyleoption_cast<const QStyleOptionMenuItem *>(o)) {
            if (m->menuItemType==QStyleOptionMenuItem::Separator && m->text.isEmpty() && m->icon.isNull()) {
                divider(p,o->rect.adjusted(8,0,-8,0),false,c.edge);
                return;
            }
            auto item=*m;
            if (st & State_Selected) {
                p->save(); box(p,o->rect.adjusted(2,1,-2,-1),6,alpha(c.accent,.21)); p->restore();
                item.state &= ~(State_Selected|State_Sunken|State_MouseOver);
                item.palette.setColor(QPalette::Text,c.accent);
            }
            QProxyStyle::drawControl(ce,&item,p,w);
            return;
        }
        break;
    default: break;
    }
    QProxyStyle::drawControl(ce,o,p,w);
}
