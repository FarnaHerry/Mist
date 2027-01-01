// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include "materials/painting.h"
#include <QPainter>
#include <QWidget>
#include <algorithm>
#include <QSlider>

using namespace Mist;

void MistStyle::drawDial(const QStyleOptionSlider *dial, QPainter *p, const QWidget *w) const
{
    const Colors c(dial->palette);
    const qreal range=double(dial->maximum)-dial->minimum;
    const qreal fraction=range>0 ? std::clamp((dial->sliderPosition-double(dial->minimum))/range,0.,1.) : 0.;
    const qreal start=dial->dialWrapping ? 270. : 240.;
    const qreal span=dial->dialWrapping ? 360. : 300.;
    const qreal angle=start-span*(dial->upsideDown ? fraction : 1-fraction);
    const bool ticks=dial->subControls & SC_DialTickmarks;
    const qreal radius=qMin(dial->rect.width(),dial->rect.height())*.5-(ticks ? 10 : 7);
    if (radius<4) {
        QProxyStyle::drawComplexControl(CC_Dial,dial,p,w);
        return;
    }
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    if (!(dial->state & State_Enabled)) p->setOpacity(p->opacity()*.45);
    p->translate(QRectF(dial->rect).center());
    if (ticks && dial->tickInterval>0) {
        // Bound the work for large integer ranges and densely spaced notches.
        const int count=int(qBound(1.,range/dial->tickInterval,120.));
        p->save();
        p->rotate(-start);
        p->setPen(QPen(alpha(c.ink,.48),1,Qt::SolidLine,Qt::RoundCap));
        for (int i=0;i<=count;++i) {
            p->drawLine(QPointF(radius+5,0),QPointF(radius+7,0));
            p->rotate(span/count);
        }
        p->restore();
    }
    if (dial->subControls & SC_DialGroove) {
        const QRectF r(-radius,-radius,radius*2,radius*2);
        p->setPen(QPen(c.rail,4,Qt::SolidLine,Qt::RoundCap));
        p->drawArc(r,qRound(start*16),-qRound(span*16));
        p->setPen(QPen(c.accent,4,Qt::SolidLine,Qt::RoundCap));
        const qreal origin=dial->upsideDown ? start : start-span;
        p->drawArc(r,qRound(origin*16),qRound((angle-origin)*16));
    }
    if (dial->subControls & SC_DialHandle) {
        p->rotate(-angle);
        p->setPen(QPen(mix(c.accent,Qt::white,.55),1.25));
        p->setBrush(c.accent);
        const qreal size=4.5+hover(dial,w);
        p->drawEllipse(QPointF(radius,0),size,size);
    }
    p->restore();
}

void MistStyle::drawSlider(const QStyleOptionSlider *slider, QPainter *p, const QWidget *w) const
{
    const Colors c(slider->palette);
    const auto st=slider->state;
    if (slider->subControls & SC_SliderTickmarks && slider->tickPosition!=QSlider::NoTicks) {
        auto ticks=*slider; ticks.subControls=SC_SliderTickmarks;
        QProxyStyle::drawComplexControl(CC_Slider,&ticks,p,w);
    }
    const auto h=subControlRect(CC_Slider,slider,SC_SliderHandle,w);
    const bool horiz=slider->orientation==Qt::Horizontal;
    const auto pos=QRectF(h).center();
    QRectF rail=slider->rect;
    p->save();
    if (!(st & State_Enabled)) p->setOpacity(.44);
    if (slider->subControls & SC_SliderGroove) {
        if (horiz) rail=QRectF(rail.left()+h.width()/2.,pos.y()-2.5,rail.width()-h.width(),5);
        else rail=QRectF(pos.x()-2.5,rail.top()+h.height()/2.,5,rail.height()-h.height());
        box(p,rail,3,c.rail);
        if (horiz) {
            if (slider->upsideDown) rail.setLeft(pos.x()); else rail.setRight(pos.x());
        } else {
            if (slider->upsideDown) rail.setTop(pos.y()); else rail.setBottom(pos.y());
        }
        box(p,rail,3,c.accent);
    }
    if (slider->subControls & SC_SliderHandle) {
        p->setRenderHint(QPainter::Antialiasing);
        const auto radius=std::min(8.+hover(slider,w),qMin(h.width(),h.height())/2.);
        p->setPen(Qt::NoPen); p->setBrush(alpha(c.accent,.22));
        if (st & (State_HasFocus|State_MouseOver)) p->drawEllipse(pos,radius+3,radius+3);
        p->setPen(QPen(mix(c.accent,Qt::white,.45),1.5));
        p->setBrush(c.accent);p->drawEllipse(pos,radius-.75,radius-.75);
    }
    p->restore();
}

void MistStyle::drawProgress(const QStyleOptionProgressBar *bar, QPainter *p) const
{
    const Colors c(bar->palette);
    const bool horiz=bar->state & State_Horizontal;
    const bool reverse=bar->invertedAppearance != (!horiz || bar->direction==Qt::RightToLeft);
    const auto fraction=std::clamp((double(bar->progress)-bar->minimum)/
                                  (double(bar->maximum)-bar->minimum),0.,1.);
    QRectF r(bar->rect);
    p->save();
    if (horiz && bar->textVisible && !bar->text.isEmpty()) {
        auto t=r;
        const int tw=bar->fontMetrics.horizontalAdvance(bar->text)+4;
        if (r.width()>tw+35) {
            t.setLeft(t.right()-tw);
            r.adjust(0,0,-tw-10,0);
            p->setPen(c.ink);
            p->drawText(visualRect(bar->direction,bar->rect,t.toRect()),Qt::AlignCenter,bar->text);
            r=visualRect(bar->direction,bar->rect,r.toRect());
        }
    }
    const QPointF center=r.center();
    if (horiz) r.setHeight(qMin(7.,r.height()));
    else r.setWidth(qMin(7.,r.width()));
    r.moveCenter(center);
    box(p,r,4,c.rail);
    if (horiz) {
        const auto width=r.width()*fraction;
        if (reverse) r.setLeft(r.right()-width); else r.setWidth(width);
    } else {
        const auto height=r.height()*fraction;
        if (reverse) r.setTop(r.bottom()-height); else r.setHeight(height);
    }
    if (fraction>0) box(p,r,4,c.accent);
    p->restore();
}
