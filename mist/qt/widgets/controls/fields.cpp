// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>
#include <QAbstractSpinBox>
#include <QPlainTextEdit>
#include <QTextEdit>

using namespace Mist;

bool Mist::comboPopup(const QWidget *w)
{
    return w && w->windowType()==Qt::Popup && w->inherits("QComboBoxPrivateContainer");
}

bool MistStyle::multiLine(const QWidget *w)
{
    return qobject_cast<const QPlainTextEdit *>(w) || qobject_cast<const QTextEdit *>(w);
}

QRect MistStyle::subControlRect(ComplexControl cc, const QStyleOptionComplex *o, SubControl sc, const QWidget *w) const
{
    if (cc==CC_SpinBox && o->rect.width()>=85) {
        const auto *spin=qstyleoption_cast<const QStyleOptionSpinBox *>(o);
        if (spin && spin->buttonSymbols==QAbstractSpinBox::PlusMinus) {
            QRect r=o->rect.adjusted(3,3,-3,-3);
            const int width=qMin(28,r.width()/3);
            if (sc==SC_SpinBoxDown) r.setWidth(width);
            else if (sc==SC_SpinBoxUp) r.setLeft(r.right()+1-width);
            else if (sc==SC_SpinBoxEditField) r.adjust(width,0,-width,0);
            else return o->rect;
            return visualRect(o->direction,o->rect,r);
        }
    }
    return QProxyStyle::subControlRect(cc,o,sc,w);
}

QStyle::SubControl MistStyle::hitTestComplexControl(ComplexControl cc, const QStyleOptionComplex *o,
                                                  const QPoint &pos, const QWidget *w) const
{
    if (cc==CC_SpinBox && o->rect.width()>=85) {
        const auto *spin=qstyleoption_cast<const QStyleOptionSpinBox *>(o);
        if (spin && spin->buttonSymbols==QAbstractSpinBox::PlusMinus) {
            for (auto sc:{SC_SpinBoxUp,SC_SpinBoxDown,SC_SpinBoxEditField})
                if (subControlRect(cc,o,sc,w).contains(pos)) return sc;
            return SC_None;
        }
    }
    return QProxyStyle::hitTestComplexControl(cc,o,pos,w);
}

void MistStyle::drawField(const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    // Konsole tints Window even for an empty query. Only a search result
    // sets both Window and Base to the same positive or negative color.
    const bool find = w && w->parentWidget() && w->parentWidget()->property("_mistFindBar").toBool();
    const Colors c(find ? w->window()->palette() : o->palette);
    const QColor fill = find && o->palette.base()==o->palette.window() ? o->palette.base().color() : c.field;
    const bool focus=o->state & State_HasFocus;
    p->save();
    if (!(o->state & State_Enabled)) p->setOpacity(p->opacity()*.45);
    box(p,o->rect,8,fill,focus ? c.accent : mix(c.edge,alpha(c.accent,.54),hover(o,w)));
    if (focus) ring(p,o->rect,c);
    p->restore();
}

void MistStyle::drawFieldControl(ComplexControl cc, const QStyleOptionComplex *o, QPainter *p, const QWidget *w) const
{
    const Colors c(o->palette);
    const auto st=o->state;
    auto sub=[&](SubControl sc) { return subControlRect(cc,o,sc,w); };
    if (cc==CC_ComboBox) {
        if (const auto *combo=qstyleoption_cast<const QStyleOptionComboBox *>(o)) {
            if (combo->frame) drawField(o,p,w);
            if (o->subControls & SC_ComboBoxArrow)
                chevron(p,sub(SC_ComboBoxArrow),st & State_On ? 180 : 0,c.ink);
            return;
        }
    }
    if (cc==CC_SpinBox) {
        if (const auto *spin=qstyleoption_cast<const QStyleOptionSpinBox *>(o)) {
            if (spin->frame) drawField(o,p,w);
            if (spin->buttonSymbols==QAbstractSpinBox::NoButtons) return;
            for (const auto sc:{SC_SpinBoxUp,SC_SpinBoxDown}) {
                if (!(o->subControls & sc)) continue;
                auto r=sub(sc);
                const bool up=sc==SC_SpinBoxUp;
                const bool enabled=spin->stepEnabled & (up ? QAbstractSpinBox::StepUpEnabled : QAbstractSpinBox::StepDownEnabled);
                p->save();
                if (!enabled || !(st & State_Enabled)) p->setOpacity(.35);
                if (enabled && (o->activeSubControls & sc) && (st & State_MouseOver))
                    box(p,r.adjusted(1,1,-1,-1),5,alpha(c.accent,.15));
                if (spin->buttonSymbols==QAbstractSpinBox::PlusMinus) {
                    p->setPen(QPen(c.ink,1.5)); p->translate(r.center());
                    p->drawLine(-5,0,5,0); if (up) p->drawLine(0,-5,0,5);
                } else chevron(p,r,up ? 180 : 0,c.ink);
                p->restore();
            }
            return;
        }
    }
    QProxyStyle::drawComplexControl(cc,o,p,w);
}
