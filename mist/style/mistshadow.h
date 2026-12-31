// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QImage>
#include <QPainter>
#include <cmath>

namespace Mist {
inline constexpr int shadowPadding = 14;

inline QImage shadowTile(int radius, bool active)
{
    constexpr int padding = shadowPadding;
    const int side = 2 * (padding + radius) + 2;
    QImage image(side, side, QImage::Format_ARGB32_Premultiplied);
    image.fill(Qt::transparent);
    QPainter p(&image);
    p.setRenderHint(QPainter::Antialiasing);
    for (int i = 0; i < 11; ++i) {
        const qreal inset = padding - i - 0.5;
        const qreal r = radius + i + 0.5;
        p.setPen(QColor::fromRgbF(0.01, 0.04, 0.09, (active ? 0.23 : 0.13) * std::exp(-i / 3.7)));
        p.drawRoundedRect(QRectF(inset, inset, side - 2 * inset, side - 2 * inset), r, r);
    }
    p.end();
    return image;
}
}
