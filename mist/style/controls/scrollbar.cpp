// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>
#include <QScrollBar>

using namespace Mist;

void MistStyle::drawScrollBar(const QStyleOptionSlider *opt, QPainter *p, const QWidget *w) const
{
    // Only animate the painted width. Keep Qt's layout, hit targets, page
    // steps and RTL/inverted slider geometry unchanged throughout the fade.
    const bool horizontal = opt->orientation == Qt::Horizontal;
    const auto rect = [&](SubControl sc) { return subControlRect(CC_ScrollBar,opt,sc,w); };
    const auto length = [horizontal](QRect r) { return horizontal ? r.width() : r.height(); };
    const auto controls = opt->subControls ? opt->subControls : SubControls(SC_All);
    if (w && w->parentWidget() && (controls & SC_ScrollBarGroove))
        paintGlassGutter(p,opt->rect,w->parentWidget()->parentWidget());
    auto arrows = controls & (SC_ScrollBarAddLine | SC_ScrollBarSubLine);
    if (arrows && (length(rect(SC_ScrollBarAddLine)) > 6 || length(rect(SC_ScrollBarSubLine)) > 6)) {
        auto buttons = *opt;
        buttons.subControls = arrows;
        QProxyStyle::drawComplexControl(CC_ScrollBar, &buttons, p, w);
    }
    if (opt->maximum <= opt->minimum) return;

    const auto *bar = qobject_cast<const QScrollBar *>(w);
    const bool dragging = bar && bar->isSliderDown();
    const qreal h = dragging ? 1.0 : hover(opt,w);
    const Colors c(opt->palette);
    const auto pill = [&](QRectF r, qreal width, QColor color) {
        if (r.isEmpty()) return;
        const QPointF center = r.center();
        width = qMin(width, horizontal ? r.height() : r.width());
        if (horizontal) r.setHeight(width);
        else r.setWidth(width);
        r.moveCenter(center);
        p->setBrush(color);
        p->drawRoundedRect(r, width/2, width/2);
    };
    p->save();
    p->setPen(Qt::NoPen);
    p->setRenderHint(QPainter::Antialiasing);
    if (!(opt->state & State_Enabled)) p->setOpacity(p->opacity()*.4);
    const qreal width = 4 + 4*h;
    if (h > 0 && (controls & SC_ScrollBarGroove))
        pill(rect(SC_ScrollBarGroove), width, alpha(c.ink, .065*h));
    if (controls & SC_ScrollBarSlider) {
        const QColor color = dragging ? alpha(c.accent,.9)
            : mix(alpha(c.ink,.34),alpha(mix(c.ink,c.accent,.72),.72),h);
        pill(rect(SC_ScrollBarSlider), width, color);
    }
    p->restore();
}
