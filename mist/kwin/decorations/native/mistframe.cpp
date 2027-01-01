// SPDX-License-Identifier: GPL-3.0-or-later
#include "mistshadow.h"
#include "generated/mist_decoration.h"

#include <KDecoration3/DecoratedWindow>
#include <KDecoration3/Decoration>
#include <KDecoration3/DecorationButton>
#include <KDecoration3/DecorationButtonGroup>
#include <KDecoration3/DecorationSettings>
#include <KPluginFactory>
#include <QIcon>
#include <QVariantAnimation>

using namespace KDecoration3;
using Type = DecorationButtonType;

namespace {
constexpr int radius = MistTheme::decorationRadius;
constexpr int inset = 5;

bool isDark(const DecoratedWindow *w)
{
    return w->color(ColorGroup::Active, ColorRole::TitleBar).lightnessF() < 0.5;
}

QColor ink(const DecoratedWindow *w)
{
    return isDark(w) ? QColor(244, 248, 255) : QColor(19, 41, 64);
}

class Button final : public DecorationButton
{
public:
    Button(Type kind, Decoration *frame, QObject *parent)
        : DecorationButton(kind, frame, parent)
    {
        setGeometry(QRectF(0, 0, kind == Type::Spacer ? 8 : 32, std::max(36.0, frame->borderTop())));
        hover.setDuration(105);
        connect(&hover, &QVariantAnimation::valueChanged, this, [this] { update(); });
        const auto animate = [this] {
            hover.stop();
            const qreal from = hover.currentValue().toReal();
            hover.setStartValue(from);
            hover.setEndValue(!isHovered() ? 0.0 : type() == Type::Close ? 1.0 : isPressed() ? 0.22 : 0.13);
            hover.start();
        };
        connect(this, &DecorationButton::hoveredChanged, this, animate);
        connect(this, &DecorationButton::pressedChanged, this, animate);
        if (kind == Type::ContextHelp) {
            setVisible(frame->window()->providesContextHelp());
            connect(frame->window(), &DecoratedWindow::providesContextHelpChanged, this, &DecorationButton::setVisible);
        } else if (kind == Type::ApplicationMenu) {
            setVisible(frame->window()->hasApplicationMenu());
            connect(frame->window(), &DecoratedWindow::hasApplicationMenuChanged, this, &DecorationButton::setVisible);
        } else if (kind != Type::Spacer && kind != Type::ExcludeFromCapture) {
            connect(this, &DecorationButton::enabledChanged, this, &DecorationButton::setVisible);
            setVisible(isEnabled());
        }
    }

    void paint(QPainter *p, const QRectF &) override
    {
        if (!isVisible() || type() == Type::Spacer)
            return;
        const auto *w = decoration()->window();
        const QColor fg = ink(w);
        const bool close = type() == Type::Close;
        p->save();
        p->translate(geometry().center());
        p->setRenderHint(QPainter::Antialiasing);
        p->setOpacity(w->isActive() || isHovered() ? 1.0 : 0.65);
        QColor bg = close ? QColor(226, 83, 96) : fg;
        bg.setAlphaF(hover.currentValue().toReal());
        p->setPen(Qt::NoPen);
        p->setBrush(bg);
        p->drawEllipse(QPointF(), 12.5, 12.5);
        p->setBrush(Qt::NoBrush);
        p->setPen(QPen(close && isHovered() ? QColor(Qt::white) : fg, 1.5, Qt::SolidLine, Qt::RoundCap));
        switch (type()) {
        case Type::Close:
            p->rotate(45);
            p->drawLine(QLineF(-6.25, 0, 6.25, 0));
            p->drawLine(QLineF(0, -6.25, 0, 6.25));
            break;
        case Type::Minimize:
            p->drawLine(QLineF(-4.75, 0, 4.75, 0));
            break;
        case Type::Maximize:
            p->setPen(QPen(fg, 1));
            if (w->isMaximized()) {
                p->drawRoundedRect(QRectF(-5, -3, 8, 8), 2, 2);
                p->drawLine(QLineF(-3.5, -5, 5, -5));
                p->drawLine(QLineF(5, -5.5, 5, 3.5));
            } else {
                p->drawRoundedRect(QRectF(-5, -5, 10, 10), 2, 2);
            }
            break;
        case Type::OnAllDesktops: {
            const QColor tone = isChecked() ? QColor(59, 170, 242) : fg;
            if (!isChecked()) {
                p->translate(-0.5, 0.5);
                p->rotate(40);
            }
            p->setPen(QPen(tone, 1.5));
            if (isChecked())
                p->setBrush(tone);
            p->drawRoundedRect(QRectF(-2.25, -5.25, 4.5, 5.5), 0.75, 0.75);
            p->drawLine(QLineF(-4.25, 0.75, 4.25, 0.75));
            p->drawLine(QLineF(0, 1, 0, 6));
            break;
        }
        case Type::Menu:
            w->icon().paint(p, QRect(-9, -9, 18, 18));
            break;
        default: {
            QString name;
            switch (type()) {
            case Type::ContextHelp: name = QStringLiteral("help-contextual"); break;
            case Type::ApplicationMenu: name = QStringLiteral("application-menu"); break;
            case Type::Shade: name = isChecked() ? QStringLiteral("window-unshade") : QStringLiteral("window-shade"); break;
            case Type::KeepAbove: name = QStringLiteral("window-keep-above"); break;
            case Type::KeepBelow: name = QStringLiteral("window-keep-below"); break;
            case Type::ExcludeFromCapture: name = QStringLiteral("view-hidden"); break;
            default: break;
            }
            if (!name.isEmpty())
                QIcon::fromTheme(name).paint(p, QRect(-8, -8, 16, 16), Qt::AlignCenter, QIcon::Normal, isChecked() ? QIcon::On : QIcon::Off);
        }
        }
        p->restore();
    }

private:
    QVariantAnimation hover;
};
}

class MistFrame final : public Decoration
{
    Q_OBJECT
public:
    MistFrame(QObject *parent, const QVariantList &args) : Decoration(parent, args) {}

    bool init() override
    {
        auto *w = window();
        setOpaque(false);
        const auto create = [](Type type, Decoration *frame, QObject *parent) {
            return new Button(type, frame, parent);
        };
        left = new DecorationButtonGroup(DecorationButtonGroup::Position::Left, this, create);
        right = new DecorationButtonGroup(DecorationButtonGroup::Position::Right, this, create);
        connect(w, &DecoratedWindow::widthChanged, this, &MistFrame::layout);
        connect(w, &DecoratedWindow::maximizedChanged, this, &MistFrame::configure);
        connect(w, &DecoratedWindow::paletteChanged, this, &MistFrame::configure);
        connect(w, &DecoratedWindow::activeChanged, this, &MistFrame::configure);
        connect(w, &DecoratedWindow::captionChanged, this, [this] { update(); });
        connect(w, &DecoratedWindow::iconChanged, this, [this] { update(); });
        connect(settings().get(), &DecorationSettings::reconfigured, this, &MistFrame::configure);
        connect(settings().get(), &DecorationSettings::fontChanged, this, &MistFrame::configure);
        connect(right, &DecorationButtonGroup::geometryChanged, this, &MistFrame::layout);
        connect(left, &DecorationButtonGroup::geometryChanged, this, &MistFrame::layout);
        configure();
        return true;
    }

    // KWin owns the client surface. Only the title strip needs new pixels
    // when its width changes. The shadow and outline are separate KWin items.
    void paint(QPainter *p, const QRectF &area) override
    {
        auto *w = window();
        const QRectF bar(0, 0, w->width(), height);
        if (!bar.intersects(area))
            return;
        p->save();
        p->setRenderHint(QPainter::Antialiasing);
        p->setClipRect(bar, Qt::IntersectClip);
        const int r = w->isMaximized() ? 0 : radius;
        p->setPen(Qt::NoPen);
        p->setBrush(isDark(w) ? MistTheme::decorationDark : MistTheme::decorationLight);
        p->drawRoundedRect(bar.adjusted(0, 0, 0, r), r, r);
        left->paint(p, area);
        right->paint(p, area);
        const qreal margin = std::max(left->geometry().width(), right->geometry().width()) + 12;
        const auto text = bar.adjusted(margin, 0, -margin, 0);
        if (text.width() > 0) {
            p->setFont(settings()->font());
            p->setPen(ink(w));
            p->setOpacity(w->isActive() ? 1 : 0.62);
            p->drawText(text, Qt::AlignCenter | Qt::TextSingleLine,
                        settings()->fontMetrics().elidedText(w->caption(), Qt::ElideMiddle, text.width()));
        }
        p->restore();
    }

private:
    void configure()
    {
        const bool full = window()->isMaximized();
        const auto edge = isDark(window()) ? QColor(222, 238, 255, 76) : QColor(255, 255, 255, 149);
        height = std::max(36, qCeil(settings()->fontMetrics().height()) + 10);
        setState([this, full, edge](DecorationState *state) {
            state->setBorders(QMarginsF(0, height, 0, 0));
            const BorderRadius corners(full ? 0 : radius);
            state->setBorderRadius(corners);
            state->setBorderOutline(full ? BorderOutline() : BorderOutline(1, edge, corners));
        });
        const auto border = settings()->borderSize();
        const int grip = std::max(inset, settings()->largeSpacing());
        const bool noSides = border == BorderSize::None || border == BorderSize::NoSides;
        const int side = noSides && !window()->isMaximizedHorizontally() ? grip : inset;
        const int bottom = border == BorderSize::None && !window()->isMaximizedVertically() ? grip : inset;
        setResizeOnlyBorders(full ? QMarginsF() : QMarginsF(side, 0, side, bottom));
        if (full) {
            setShadow(nullptr);
        } else {
            const int cap = Mist::shadowPadding + radius;
            auto s = std::make_shared<DecorationShadow>();
            constexpr int pad = Mist::shadowPadding;
            s->setPadding(QMargins(pad, pad, pad, pad));
            s->setInnerShadowRect(QRectF(cap, cap, 2, 2));
            s->setShadow(Mist::shadowTile(radius, window()->isActive()));
            setShadow(s);
        }
        for (auto *group : {left, right}) {
            for (auto *button : group->buttons()) {
                auto rect = button->geometry();
                rect.setHeight(height);
                button->setGeometry(rect);
            }
        }
        layout();
    }

    void layout()
    {
        const qreal width = window()->width();
        const int padding = window()->isMaximized() ? 0 : inset;
        left->setPos(QPointF(padding, 0));
        right->setPos(QPointF(width - padding - right->geometry().width(), 0));
        setTitleBar(QRectF(0, 0, width, height));
        setBlurRegion(QRect(0, 0, qRound(width), height));
        update();
    }

    int height = 36;
    DecorationButtonGroup *left = nullptr;
    DecorationButtonGroup *right = nullptr;
};

K_PLUGIN_FACTORY_WITH_JSON(MistFactory, "mistframe.json", registerPlugin<MistFrame>();)
#include "mistframe.moc"
