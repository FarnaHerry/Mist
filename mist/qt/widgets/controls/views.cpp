// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>
#include <QAbstractItemView>
#include <QRubberBand>

using namespace Mist;

void MistStyle::drawViewPrimitive(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const auto st=o->state;
    const Colors c(o->palette);
    const QRect rect=o->rect;
    switch (pe) {
    case PE_IndicatorBranch:
        if (st & State_Children)
            chevron(p,rect,st & State_Open ? 0 : o->direction==Qt::RightToLeft ? 90 : -90,
                    st & State_MouseOver ? c.accent : alpha(c.ink,.76));
        return;
    case PE_IndicatorHeaderArrow:
        if (const auto *head=qstyleoption_cast<const QStyleOptionHeader *>(o)) {
            if (head->sortIndicator!=QStyleOptionHeader::None)
                chevron(p,rect,head->sortIndicator==QStyleOptionHeader::SortDown ? 180 : 0,c.accent);
            return;
        }
        break;
    case PE_PanelItemViewItem:
        if (st & (State_Selected|State_MouseOver)) {
            p->save();
            auto shape=rect.adjusted(0,1,0,-1);
            const auto *view=qobject_cast<const QAbstractItemView *>(w);
            const auto *item=qstyleoption_cast<const QStyleOptionViewItem *>(o);
            // Join adjacent cells only when the view selects whole rows.
            if (view && item && view->selectionBehavior()==QAbstractItemView::SelectRows) {
                using Item=QStyleOptionViewItem;
                const auto pos=item->viewItemPosition;
                const int before=pos==Item::Middle || pos==Item::End ? 7 : 0;
                const int after=pos==Item::Middle || pos==Item::Beginning ? 7 : 0;
                p->setClipRect(rect,Qt::IntersectClip);
                shape=visualRect(o->direction,rect,shape.adjusted(-before,0,after,0));
            }
            box(p,shape,6,alpha(c.accent,st & State_Selected ? .23 : .11));
            p->restore(); return;
        }
        [[fallthrough]];
    case PE_PanelItemViewRow:
        if (const auto *item=qstyleoption_cast<const QStyleOptionViewItem *>(o);
            item && item->features.testFlag(QStyleOptionViewItem::Alternate)) {
            const auto *view=qobject_cast<const QAbstractItemView *>(w);
            if (view && view->viewport()->property("_mistFileViewport").toBool()) {
                auto row=*item;
                row.palette.setColor(QPalette::AlternateBase,alpha(c.ink,.055));
                QProxyStyle::drawPrimitive(pe,&row,p,w);
                return;
            }
        }
        break;
    default: break;
    }
    QProxyStyle::drawPrimitive(pe,o,p,w);
}

void MistStyle::drawViewControl(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const
{
    const Colors c(o->palette);
    const State st=o->state;
    switch (ce) {
    case CE_ItemViewItem:
        if (const auto *item=qstyleoption_cast<const QStyleOptionViewItem *>(o);
            item && (st & State_Selected)) {
            // Qt normally pairs HighlightedText with an opaque highlight.
            // Our selection is just a tint over the original view surface.
            auto label=*item;
            for (auto group:{QPalette::Active,QPalette::Inactive,QPalette::Disabled})
                label.palette.setBrush(group,QPalette::HighlightedText,
                                       item->palette.brush(group,QPalette::Text));
            QProxyStyle::drawControl(ce,&label,p,w);
            return;
        }
        break;
    case CE_HeaderSection: case CE_HeaderEmptyArea: {
        const auto *head=qstyleoption_cast<const QStyleOptionHeader *>(o);
        const bool horiz=head ? head->orientation==Qt::Horizontal : bool(st & State_Horizontal);
        const auto r=o->rect;
        if (head && w && head->palette.button()!=w->palette().button())
            p->fillRect(r,head->palette.button());
        const bool active=st & (State_Sunken|State_On);
        p->fillRect(r,active || (st & State_MouseOver) ?
                    alpha(c.accent,active ? .17 : .10) : alpha(c.ink,.045));
        if (horiz) p->fillRect(r.left(),r.bottom(),r.width(),1,c.edge);
        else p->fillRect(o->direction==Qt::RightToLeft ? r.left() : r.right(),r.top(),1,r.height(),c.edge);
        if (head && head->position!=QStyleOptionHeader::End &&
            head->position!=QStyleOptionHeader::OnlyOneSection) {
            auto sep=horiz ? QRect(r.right(),r.top()+6,1,r.height()-12)
                           : QRect(r.left()+6,r.bottom(),r.width()-12,1);
            p->fillRect(visualRect(o->direction,r,sep),c.edge);
        }
        return;
    }
    case CE_RubberBand: {
        const auto *band=qstyleoption_cast<const QStyleOptionRubberBand *>(o);
        if (!band || band->shape!=QRubberBand::Rectangle) break;
        p->save();
        box(p,o->rect,5,alpha(c.accent,.15),alpha(c.accent,.85));
        p->restore();
        return;
    }
    default: break;
    }
    QProxyStyle::drawControl(ce,o,p,w);
}
