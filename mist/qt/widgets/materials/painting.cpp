// SPDX-License-Identifier: MIT
#include "painting.h"
#include <QPainter>
#include <QVariant>
#include <algorithm>

namespace Mist {
QColor alpha(QColor c, qreal a)
{
    c.setAlphaF(std::clamp(a, 0.0, 1.0));
    return c;
}

QColor mix(const QColor &a, const QColor &b, qreal t)
{
    return QColor::fromRgbF(a.redF()*(1-t)+b.redF()*t, a.greenF()*(1-t)+b.greenF()*t,
                            a.blueF()*(1-t)+b.blueF()*t, a.alphaF()*(1-t)+b.alphaF()*t);
}

Colors::Colors(const QPalette &pal)
{
    dark = pal.color(QPalette::Window).lightness() < 128;
    ink = pal.color(QPalette::WindowText);
    accent = pal.color(QPalette::Active, QPalette::Highlight);
    // Map the stock Breeze accent to ice blue. Keep custom accent colors.
    if (accent.name() == "#3daee9" || accent.name() == "#2980b9" ||
        accent.name() == "#308cc6" || accent.name() == "#0063b1")
        accent = dark ? QColor("#84d5ff") : QColor("#036eae");
    on = accent.redF()*.299 + accent.greenF()*.587 + accent.blueF()*.114 > .58
       ? QColor("#062841") : QColor(Qt::white);
    const QColor tint = dark ? QColor("#c7e4ff") : QColor("#274962");
    edge = alpha(tint, dark ? .22 : .23);
    rail = alpha(tint, .24);
    panel = dark ? QColor("#122033") : QColor("#f1f9ff");
    field = dark ? QColor(2,15,32,61) : alpha(Qt::white,.35);
    indicator = dark ? field : QColor(255,255,255,155);
    button = dark ? QColor(198,226,255,26) : QColor(255,255,255,130);
}

QColor windowColor(WindowRole role, const Colors &c, const QVariant &opacity)
{
    MistTheme::Surface surface{c.panel, c.dark ? .67 : .73};
    switch (role) {
    case WindowRole::Calculator:
        surface = c.dark ? preferences().calculatorDark : preferences().calculatorLight;
        break;
    case WindowRole::Settings:
        surface = c.dark ? preferences().settingsDark : preferences().settingsLight;
        break;
    case WindowRole::Window:
        surface = c.dark ? preferences().windowDark : preferences().windowLight;
        break;
    case WindowRole::Default:
        break;
    }
    return alpha(surface.background, opacity.isValid() ? opacity.toReal() : surface.opacity);
}

QColor konsoleBackdrop(bool dark)
{
    return dark ? preferences().terminalDark : preferences().terminalLight;
}

QColor menuBackdrop(const Colors &c)
{
    const auto &menu = c.dark ? preferences().menuDark : preferences().menuLight;
    return alpha(menu.background, menu.opacity);
}

void box(QPainter *p, QRectF r, qreal radius, QColor fill, QColor border)
{
    if (r.isEmpty()) return;
    p->setRenderHint(QPainter::Antialiasing);
    p->setPen(border.alpha() ? QPen(border, 1) : QPen(Qt::NoPen));
    p->setBrush(fill);
    r.adjust(.5,.5,-.5,-.5);
    radius = std::min({radius, r.width()/2, r.height()/2});
    p->drawRoundedRect(r, radius, radius);
}

void ring(QPainter *p, QRectF r, const Colors &c, qreal radius)
{
    p->setBrush(Qt::NoBrush);
    p->setPen(QPen(alpha(c.accent, .34), 2));
    p->drawRoundedRect(r.adjusted(1,1,-1,-1), radius, radius);
}

void chevron(QPainter *p, const QRect &r, int degrees, const QColor &c)
{
    if (r.isEmpty()) return;
    p->save();
    p->setRenderHint(QPainter::Antialiasing);
    p->translate(QRectF(r).center());
    p->rotate(degrees);
    const qreal scale = std::min({1., r.width()/10., r.height()/6.});
    p->scale(scale,scale);
    p->setPen(QPen(c, 1.65, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
    p->setBrush(Qt::NoBrush);
    p->drawPolyline(QPolygonF{{-4,-2},{0,2},{4,-2}});
    p->restore();
}

void divider(QPainter *p, QRectF r, bool vertical, QColor color, qreal width)
{
    p->save();
    const auto center=r.center();
    if (vertical) r.setWidth(width); else r.setHeight(width);
    r.moveCenter(center);
    p->setRenderHint(QPainter::Antialiasing);
    p->setPen(Qt::NoPen);
    p->setBrush(color);
    p->drawRoundedRect(r,width/2,width/2);
    p->restore();
}

} // namespace Mist
