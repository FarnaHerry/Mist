// SPDX-License-Identifier: MIT
#pragma once
#include "adapters/applications.h"
#include "surfaces/menushadow.h"
#include <QHash>
#include <QProxyStyle>
#include <QStyleOption>
#include <QVariantAnimation>

namespace Mist { bool comboPopup(const QWidget *); }

// A top-level QWidget may acquire its platform surface before the first polish.
class SurfaceFilter final : public QObject {
public:
    explicit SurfaceFilter(const Mist::Applications &apps) : apps(apps) {}
    void prepare(QWidget *) const;
private:
    const Mist::Applications &apps;
    bool eventFilter(QObject *obj, QEvent *event) override;
};

class MistStyle final : public QProxyStyle {
    Q_OBJECT
public:
    MistStyle();
    void polish(QApplication *) override;
    void unpolish(QApplication *) override;
    QRect subElementRect(SubElement, const QStyleOption *, const QWidget *) const override;
    QRect subControlRect(ComplexControl, const QStyleOptionComplex *, SubControl, const QWidget *) const override;
    SubControl hitTestComplexControl(ComplexControl, const QStyleOptionComplex *, const QPoint &, const QWidget *) const override;
    using QProxyStyle::polish;
    using QProxyStyle::unpolish;
    void polish(QWidget *) override;
    void unpolish(QWidget *) override;
    int pixelMetric(PixelMetric, const QStyleOption *, const QWidget *) const override;
    QSize sizeFromContents(ContentsType, const QStyleOption *, const QSize &, const QWidget *) const override;
    void drawPrimitive(PrimitiveElement, const QStyleOption *, QPainter *, const QWidget *) const override;
    void drawControl(ControlElement, const QStyleOption *, QPainter *, const QWidget *) const override;
    void drawComplexControl(ComplexControl, const QStyleOptionComplex *, QPainter *, const QWidget *) const override;

protected:
    bool eventFilter(QObject *, QEvent *) override;
private:
    Mist::Applications apps;
    SurfaceFilter surfaceFilter{apps};
    Mist::MenuShadow menuShadow;
    void updateWindowEffects(QWidget *);
    QHash<QWidget *, QVariantAnimation *> fades;
    qreal hover(const QStyleOption *opt, const QWidget *w) const;
    void transition(QWidget *, bool);
    void drawScrollBar(const QStyleOptionSlider *, QPainter *, const QWidget *) const;
    void drawTool(const QStyleOptionToolButton *, QPainter *, const QWidget *) const;
    void drawDial(const QStyleOptionSlider *, QPainter *, const QWidget *) const;
    void drawButton(const QStyleOption *, QPainter *, const QWidget *, bool) const;
    void drawField(const QStyleOption *, QPainter *, const QWidget *) const;

    static bool multiLine(const QWidget *);
    static bool isSwitch(const QWidget *);
    void updateSearchPanel(QWidget *);
    void updateFindBar(QWidget *);
    static void drawSearchPanel(QPainter *, const QRect &, const Mist::Colors &);
    QColor backdrop(const QWidget *window, const Mist::Colors &) const;
    bool paintGlassGutter(QPainter *, const QRect &, const QWidget *) const;

    void drawPopup(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w, bool mistApp) const;
    void drawMenuItem(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawFieldControl(ComplexControl cc, const QStyleOptionComplex *o, QPainter *p, const QWidget *w) const;
    void drawIndicator(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawButtonControl(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawViewPrimitive(PrimitiveElement pe, const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawViewControl(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawTabClose(const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawTab(ControlElement ce, const QStyleOption *o, QPainter *p, const QWidget *w) const;
    void drawSlider(const QStyleOptionSlider *, QPainter *, const QWidget *) const;
    void drawProgress(const QStyleOptionProgressBar *, QPainter *) const;
};
