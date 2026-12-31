// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>
#include <algorithm>

using namespace Mist;

void MistStyle::drawTabClose(const QStyleOption *o, QPainter *p, const QWidget *) const
{
    const auto st=o->state;
    const Colors c(o->palette);
    const QRect rect=o->rect;
    const bool enabled=st & State_Enabled;
    p->save();
    const bool hot=enabled && (st & (State_MouseOver | State_Sunken));
    if (hot) box(p,rect,7,alpha(c.accent,st & State_Sunken ? .28 : .15));
    p->setRenderHint(QPainter::Antialiasing);
    p->translate(QRectF(rect).center());
    const qreal d=std::min({3.5,rect.width()*.25,rect.height()*.25});
    p->setPen(QPen(hot ? c.accent : alpha(c.ink,.74),1.5,Qt::SolidLine,Qt::RoundCap));
    p->drawLine(QPointF(-d,-d),QPointF(d,d));
    p->drawLine(QPointF(d,-d),QPointF(-d,d));
    p->restore();
}

void MistStyle::drawTab(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const Colors c(o->palette);
    const State st=o->state;
    switch (ce) {
    case CE_ToolBoxTab:
        QCommonStyle::drawControl(ce,o,p,w);
        return;
    case CE_ToolBoxTabShape:
        p->save();
        box(p,o->rect.adjusted(1,1,-1,-1),7,st & (State_Selected|State_MouseOver)
            ? alpha(c.accent,st & State_Selected ? .20 : .10) : alpha(c.ink,.05));
        p->restore();
        return;
    case CE_TabBarTabShape:
        p->save();
        if (st & (State_Selected|State_MouseOver))
            box(p,o->rect.adjusted(2,2,-2,-2),7,alpha(c.accent,st & State_Selected ? .22 : .10));
        p->restore(); return;
    default: break;
    }
    QProxyStyle::drawControl(ce,o,p,w);
}
