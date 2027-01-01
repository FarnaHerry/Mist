// SPDX-License-Identifier: MIT
#include "menushadow.h"
#include "materials/painting.h"
#include <QGuiApplication>
#include <QImage>
#include <QMenu>
#include <QWindow>
#include <algorithm>
#include <cmath>

namespace Mist {
namespace {
// Wayland shadow tiles are in surface coordinates, even on HiDPI displays.
// Bend the two straight Breeze shadow profiles around the menu's outer arc.
using Tile = KWindowShadowTile::Ptr;

Tile corner(const Tile &side, const Tile &end, int xPadding, int yPadding,
            bool right, bool bottom, qreal radius)
{
    if (!side || !end) return {};
    const QImage horizontal = side->image(), vertical = end->image();
    const int width = horizontal.width(), height = vertical.height();
    if (horizontal.height() != 1 || vertical.width() != 1 ||
        xPadding < 1 || yPadding < 1 || xPadding >= width || yPadding >= height) return {};

    QImage image(width, height, QImage::Format_ARGB32_Premultiplied);
    image.fill(Qt::transparent);
    const auto px = [=](int x) { return right ? width - 1 - x : x; };
    const auto py = [=](int y) { return bottom ? height - 1 - y : y; };
    for (int y = 0; y < height; ++y) {
        const qreal dy = std::max(0., yPadding + radius - y - .5);
        for (int x = 0; x < width; ++x) {
            const qreal dx = std::max(0., xPadding + radius - x - .5);
            const qreal distance = std::hypot(dx, dy) - radius;
            if (distance <= -.5) continue;
            const int offset = std::max(0, int(distance));
            const QColor a = horizontal.pixelColor(px(std::max(0, xPadding - 1 - offset)), 0);
            const QColor b = vertical.pixelColor(0, py(std::max(0, yPadding - 1 - offset)));
            QColor color = mix(a, b, dy * dy / (dx * dx + dy * dy));
            color.setAlphaF(color.alphaF() * std::min(1., distance + .5));
            image.setPixelColor(px(x), py(y), color);
        }
    }
    auto result = Tile::create();
    result->setImage(image);
    return result;
}
}

void MenuShadow::update(QWidget *menu)
{
    if (!qobject_cast<QMenu *>(menu) || QGuiApplication::platformName() != "wayland" ||
        menu->property("_KDE_NET_WM_SKIP_SHADOW").toBool()) return;
    auto *window = menu->windowHandle();
    if (!window) return;
    const auto shadows = window->findChildren<KWindowShadow *>(Qt::FindDirectChildrenOnly);
    if (shadows.size() != 1) return;
    auto *shadow = shadows.first();
    if (!shadow->isCreated() || shadow->window() != window) return;

    const auto margins = shadow->padding();
    const Tiles edges{shadow->leftTile(), shadow->rightTile(), shadow->topTile(), shadow->bottomTile()};
    const Tiles current{shadow->topLeftTile(), shadow->topRightTile(),
                        shadow->bottomLeftTile(), shadow->bottomRightTile()};
    for (const auto &tile : current)
        if (!tile) return;
    // The one-pixel outline extends half a pixel beyond box()'s centerline.
    const qreal r = std::min({preferences().menuRadius + .5, menu->width() * .5, menu->height() * .5});
    if (r <= .5) return;
    // Breeze shares these tiles across windows. Cache one set of copies per style.
    if (r != radius || padding != margins || edges != source) {
        const auto &[left, right, top, bottom] = edges;
        Tiles tiles{corner(left, top, margins.left(), margins.top(), false, false, r),
                    corner(right, top, margins.right(), margins.top(), true, false, r),
                    corner(left, bottom, margins.left(), margins.bottom(), false, true, r),
                    corner(right, bottom, margins.right(), margins.bottom(), true, true, r)};
        for (const auto &tile : tiles)
            if (!tile || !tile->create()) return;
        source = edges;
        rounded = tiles;
        padding = margins;
        radius = r;
    }
    if (current == rounded) return;
    const auto install = [shadow](const Tiles &tiles) {
        shadow->destroy();
        shadow->setTopLeftTile(tiles[0]);
        shadow->setTopRightTile(tiles[1]);
        shadow->setBottomLeftTile(tiles[2]);
        shadow->setBottomRightTile(tiles[3]);
        return shadow->create();
    };
    if (!install(rounded)) install(current);
}
} // namespace Mist
