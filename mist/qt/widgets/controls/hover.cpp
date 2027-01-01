// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include <QWidget>
#include <QScrollBar>

qreal MistStyle::hover(const QStyleOption *opt, const QWidget *w) const
{
    if (!(opt->state & State_Enabled)) return 0;
    if (auto *anim = fades.value(const_cast<QWidget *>(w)))
        return anim->currentValue().toReal();
    return opt->state & State_MouseOver ? 1 : 0;
}

void MistStyle::transition(QWidget *w, bool entered)
{
    if (!Mist::preferences().motion || !w->isEnabled() || !w->isVisible() || !styleHint(SH_Widget_Animate, nullptr, w)) return;
    auto *anim = fades.value(w);
    qreal from = entered ? 0 : 1;
    if (anim) {
        from = anim->currentValue().toReal();
        anim->stop();
    } else {
        anim = new QVariantAnimation(this);
        fades.insert(w, anim);
        connect(anim, &QVariantAnimation::valueChanged, w, qOverload<>(&QWidget::update));
        connect(anim, &QVariantAnimation::finished, this, [this, w, anim] {
            fades.remove(w);
            anim->deleteLater();
        });
        connect(w, &QObject::destroyed, anim, [this, w, anim] {
            if (fades.value(w)==anim) fades.remove(w);
            anim->stop();
            anim->deleteLater();
        });
    }
    const int base = qobject_cast<QScrollBar *>(w) ? 160 : 135;
    anim->setDuration(qRound(base * Mist::preferences().motion / 100.));
    anim->setEasingCurve(QEasingCurve::OutCubic);
    anim->setStartValue(from);
    anim->setEndValue(entered ? 1.0 : 0.0);
    anim->start();
}
