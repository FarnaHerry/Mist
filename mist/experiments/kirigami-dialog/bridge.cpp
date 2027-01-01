// SPDX-License-Identifier: MIT
#include <KWindowEffects>
#include <QApplication>
#include <QPainterPath>
#include <QQmlContext>
#include <QQmlExtensionPlugin>
#include <QQuickItem>
#include <QQuickRenderControl>
#include <QQuickWindow>
#include <QStyle>

namespace {
QWindow *hostWindow(QQuickItem *overlay, QPoint *offset = nullptr)
{
    return overlay && overlay->window()
        ? QQuickRenderControl::renderWindowFor(overlay->window(), offset) : nullptr;
}
}

class Bridge : public QObject {
    Q_OBJECT
public:
    using QObject::QObject;
    static bool matches(QObject *dialog)
    {
        auto *context = qmlContext(dialog);
        return context && context->baseUrl() == QUrl("qrc:/kcm/kcm_lookandfeel/StaticLookAndFeel.qml")
            && qstrcmp(qVersion(), "6.12.1") == 0 && qApp->platformName() == "wayland"
            && qApp->applicationName() == "systemsettings" && qApp->style()->objectName().compare("Mist", Qt::CaseInsensitive) == 0
            && !qEnvironmentVariableIsSet("MIST_DISABLE_APP_ADAPTERS");
    }

    Q_INVOKABLE bool canSample(QObject *dialog, QQuickItem *grid, QQuickItem *background) const
    {
        // Only sample a separate visual subtree. The popup item lives in the overlay.
        if (!matches(dialog) || !grid || !background || !grid->window()
            || grid->window() != background->window() || grid->isAncestorOf(background))
            return false;
        auto api = grid->window()->rendererInterface()->graphicsApi();
        return api == QSGRendererInterface::OpenGL || api == QSGRendererInterface::Vulkan;
    }

    Q_INVOKABLE bool supported(QObject *dialog, QQuickItem *overlay) const
    {
        return matches(dialog) && hostWindow(overlay) && KWindowEffects::isEffectAvailable(KWindowEffects::BlurBehind);
    }

    // Called on background reparenting, before the popup acquires a Wayland role.
    Q_INVOKABLE void prepare(QQuickItem *background, QQuickItem *overlay) const
    {
        auto *popup = background ? background->window() : nullptr;
        QPoint offset;
        auto *host = hostWindow(overlay, &offset);
        if (!host || !popup || popup == host || popup == overlay->window() || popup->isVisible())
            return;

        // System Settings embeds the page in a QQuickWidget. Its offscreen
        // window cannot parent an xdg_popup. Anchor to the page in the real host.
        popup->setTransientParent(host);
        popup->setFlags(Qt::Popup | Qt::FramelessWindowHint | Qt::NoDropShadowWindowHint);
        const auto area = overlay->mapRectToScene(overlay->boundingRect()).toAlignedRect();
        // Private Qt Wayland positioning hints, gated by the exact runtime above.
        popup->setProperty("_q_waylandPopupAnchorRect", area.translated(offset));
        popup->setProperty("_q_waylandPopupAnchor", 0);
        popup->setProperty("_q_waylandPopupGravity", 0);
        popup->setProperty("mistPopupRegion", QVariant());
    }

    Q_INVOKABLE void apply(QQuickItem *background, QQuickItem *overlay, int radius) const
    {
        auto *popup = background ? background->window() : nullptr;
        if (!popup || !popup->isVisible() || popup->type() != Qt::Popup
            || !overlay || popup == overlay->window() || popup->transientParent() != hostWindow(overlay))
            return;
        const auto rect = background->mapRectToScene(background->boundingRect()).toAlignedRect();
        if (rect.isEmpty() || rect == popup->property("mistPopupRegion").toRect())
            return;
        QPainterPath path;
        path.addRoundedRect(rect, radius, radius);
        const QRegion region(path.toFillPolygon().toPolygon());
        if (region.isEmpty()) return;
        popup->setProperty("mistPopupRegion", rect);
        KWindowEffects::enableBlurBehind(popup, true, region);
    }
};

class MistPlugin final : public QQmlExtensionPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)
public:
    void registerTypes(const char *uri) override
    {
        qmlRegisterSingletonType<Bridge>(uri, 1, 0, "MistBlur",
            [](QQmlEngine *, QJSEngine *) -> QObject * { return new Bridge; });
    }
};
#include "bridge.moc"
