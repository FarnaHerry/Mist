// SPDX-License-Identifier: MIT
#pragma once
#include "preferences.h"
#include <QPalette>
#include <QRectF>

class QPainter;

namespace Mist {
struct Colors {
    bool dark;
    QColor ink, accent, on, edge, panel, field, indicator, button, rail;
    explicit Colors(const QPalette &palette);
};

enum class WindowRole { Default, Window, Settings, Calculator };

QColor alpha(QColor color, qreal opacity);
QColor mix(const QColor &a, const QColor &b, qreal amount);
QColor windowColor(WindowRole role, const Colors &colors, const QVariant &opacity);
QColor menuBackdrop(const Colors &colors);
QColor konsoleBackdrop(bool dark);

void box(QPainter *, QRectF, qreal radius, QColor fill, QColor border = Qt::transparent);
void ring(QPainter *, QRectF, const Colors &, qreal radius = 8);
void chevron(QPainter *, const QRect &, int degrees, const QColor &);
void divider(QPainter *, QRectF, bool vertical, QColor color, qreal width = 1);
} // namespace Mist
