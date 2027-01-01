// SPDX-License-Identifier: MIT
#pragma once
#include <KWindowShadow>
#include <QMargins>
#include <array>

class QWidget;

namespace Mist {
class MenuShadow {
public:
    void update(QWidget *menu);

private:
    using Tiles = std::array<KWindowShadowTile::Ptr, 4>;
    Tiles source, rounded;
    QMargins padding;
    qreal radius = 0;
};
} // namespace Mist
