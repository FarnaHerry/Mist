// SPDX-License-Identifier: MIT
#include "miststyle.h"
#include <QWidget>

using namespace Mist;

int MistStyle::pixelMetric(PixelMetric m, const QStyleOption *o, const QWidget *w) const
{
    switch (m) {
    case PM_IndicatorWidth: return isSwitch(w) ? 35 : 19;
    case PM_IndicatorHeight: return isSwitch(w) ? 20 : 19;
    case PM_ExclusiveIndicatorWidth: case PM_ExclusiveIndicatorHeight: return 19;
    case PM_CheckBoxLabelSpacing: case PM_RadioButtonLabelSpacing: return 8;
    case PM_MenuPanelWidth: return 4;
    case PM_DefaultFrameWidth:
        if (comboPopup(w) || multiLine(w)) return 4;
        break;
    case PM_SplitterWidth: return qMax(5,QProxyStyle::pixelMetric(m,o,w));
    default: break;
    }
    return QProxyStyle::pixelMetric(m,o,w);
}

QSize MistStyle::sizeFromContents(ContentsType t, const QStyleOption *o, const QSize &s, const QWidget *w) const
{
    QSize size = QProxyStyle::sizeFromContents(t,o,s,w);
    switch(t) {
    case CT_PushButton: case CT_LineEdit: case CT_ComboBox: case CT_SpinBox:
        size.setHeight(qMax(size.height(), 35)); break;
    case CT_CheckBox:
        if (isSwitch(w)) size.setWidth(qMax(size.width(), s.width()+46));
        break;
    case CT_MenuItem:
        if (auto *item=qstyleoption_cast<const QStyleOptionMenuItem *>(o);
            item && item->menuItemType!=QStyleOptionMenuItem::Separator)
            size.setHeight(qMax(size.height(), 32));
        break;
    default: break;
    }
    return size;
}
