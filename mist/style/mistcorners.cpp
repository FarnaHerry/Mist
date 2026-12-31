// SPDX-License-Identifier: GPL-3.0-or-later
#include <KDecoration3/Decoration>
#include <QColor>
#include <QImage>
#include <QPainter>
#include <QPointer>
#include <QQmlExtensionPlugin>
#include <QRegion>
#include <qqml.h>
#include "mistshadow.h"

using namespace KDecoration3;

// Aurorae paints only the frame. Have KWin clip the client and blur as well.
class MistCorners : public QObject
{
    Q_OBJECT
public:
    // mask.svg has a solid center and one continuous span per scanline.
    // Extend each span horizontally and only the middle band vertically.
    Q_INVOKABLE QRegion expandMask(const QRegion &tile, int width, int height) const
    {
        const QRect bounds = tile.boundingRect();
        const int dx = width - bounds.width();
        const int dy = height - bounds.height();
        const int middle = bounds.center().y();
        QRegion mask;
        for (const QRect &span : tile) {
            mask += span.adjusted(0, span.top() > middle ? dy : 0,
                                  dx, span.bottom() >= middle ? dy : 0);
        }
        return mask;
    }

    Q_INVOKABLE void apply(QObject *object, int radius, const QColor &edge, bool active)
    {
        auto *frame = qobject_cast<Decoration *>(object);
        if (!frame)
            return;
        if (m_frame != frame) {
            if (m_frame)
                disconnect(m_frame, nullptr, this, nullptr);
            m_frame = frame;
            connect(frame, &Decoration::shadowChanged, this, &MistCorners::updateShadow);
        }
        if (m_radius != radius || m_active != active)
            m_shadow = QImage();
        m_radius = radius;
        m_active = active;
        frame->setState([radius, edge](DecorationState *state) {
            const BorderRadius corners(radius);
            state->setBorderRadius(corners);
            state->setBorderOutline(radius > 0 ? BorderOutline(1, edge, corners) : BorderOutline());
        });
        updateShadow(frame->shadow());
    }

private:
    // A small nine-patch extends under the curved corners, leaving the
    // translucent client clear. Aurorae replaces the shadow on resize.
    void updateShadow(const std::shared_ptr<DecorationShadow> &shadow)
    {
        if (!shadow || !m_radius)
            return;
        constexpr int padding = Mist::shadowPadding;
        const int cap = padding + m_radius;
        // Aurorae replaces the shadow object on resize, but the nine-patch
        // depends only on the radius and focus state, never on window size.
        if (m_shadow.isNull())
            m_shadow = Mist::shadowTile(m_radius, m_active);
        shadow->setInnerShadowRect(QRectF(cap, cap, 2, 2));
        shadow->setShadow(m_shadow);
    }

    QImage m_shadow;
    QPointer<Decoration> m_frame;
    int m_radius = 0;
    bool m_active = false;
};

class MistCornersPlugin final : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri) override
    {
        qmlRegisterType<MistCorners>(uri, 1, 0, "MistCorners");
    }
};

#include "mistcorners.moc"
