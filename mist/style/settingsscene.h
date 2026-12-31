// SPDX-License-Identifier: MIT
#pragma once
#include <QtWidgets>

namespace MistSettings {
class Scene final : public QWidget {
public:
    QJsonObject values, colors;
    bool dark = true;
    QString focus = "Window";
    int blur = 6;
    QImage wallpapers[2], blurred;
    QSize cachedSize;
    int cachedBlur = -1;
    bool cachedDark = false;
    QVariantAnimation motion;

    Scene()
    {
        setMinimumSize(335, 264);
        setAccessibleName("材质预览");
        const auto root = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation);
        for (int i = 0; i < 2; ++i) {
            const auto folder = i ? "images_dark" : "images";
            wallpapers[i].load(root + "/wallpapers/MistTide/contents/" + folder + "/1536x1024.png");
        }
        motion.setStartValue(0.);
        motion.setEndValue(1.);
        motion.setEasingCurve(QEasingCurve::OutCubic);
        connect(&motion, &QVariantAnimation::valueChanged, this, qOverload<>(&Scene::update));
    }

    void paintEvent(QPaintEvent *) override
    {
        if (values.isEmpty()) return;
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.setRenderHint(QPainter::SmoothPixmapTransform);
        const int w = width(), h = height();
        const QString mode = dark ? "Dark" : "Light";
        const QColor ink(dark ? "#eff6ff" : "#102c43");
        const QColor accent(colors.value("Accent"+mode).toString());
        const QColor edge(dark ? "#50ffffff" : "#38132f53");
        QPainterPath bounds;
        bounds.addRoundedRect(rect(), 15, 15);
        p.setClipPath(bounds);
        const auto &wallpaper = wallpapers[dark];
        if (wallpaper.isNull()) {
            QLinearGradient wash(0, 0, w, h);
            wash.setColorAt(0, QColor(dark ? "#12243b" : "#a3e4f8"));
            wash.setColorAt(.6, QColor(dark ? "#26577b" : "#ecf8ff"));
            wash.setColorAt(1, QColor(dark ? "#132640" : "#66accc"));
            p.fillRect(rect(), wash);
        } else {
            if (cachedSize != this->size() || cachedBlur != blur || cachedDark != dark) {
                cachedSize = this->size();
                cachedBlur = blur;
                cachedDark = dark;
                blurred = wallpaper.scaled(cachedSize / (2 + blur), Qt::KeepAspectRatioByExpanding,
                                           Qt::SmoothTransformation);
            }
            QSize size = wallpaper.size().scaled(this->size(), Qt::KeepAspectRatioByExpanding);
            p.drawImage(QRect(QPoint((w-size.width())/2, (h-size.height())/2), size), wallpaper);
        }
        auto glass = [&](QRectF r, QString role, int radius) {
            QPainterPath path;
            path.addRoundedRect(r, radius, radius);
            if (!wallpaper.isNull()) {
                // Approximate the effect locally. Never ask KWin to change for a preview.
                QSize size = blurred.size().scaled(this->size(), Qt::KeepAspectRatioByExpanding);
                p.save();
                p.setClipPath(path, Qt::IntersectClip);
                p.drawImage(QRect(QPoint((w-size.width())/2, (h-size.height())/2), size), blurred);
                p.restore();
            }
            QColor tint(colors.value(role+mode).toString());
            tint.setAlphaF(values.value(role+mode).toInt() / 100.);
            p.fillPath(path, tint);
            p.setPen(edge);
            p.drawPath(path);
        };
        auto label = [&](QRect r, QString text, int align = Qt::AlignCenter) {
            p.setPen(ink);
            p.drawText(r, align | Qt::AlignVCenter, text);
        };
        int panel = values["PanelRadius"].toInt();
        glass({10,10,30,30}, "Plasma", panel);
        glass({w/2.-52,10,104,30}, "Plasma", panel);
        glass({w-90.,10,80,30}, "Plasma", panel);
        p.setBrush(ink);
        p.setPen(Qt::NoPen);
        for (int i : {-4,4}) for (int j : {-4,4}) p.drawEllipse(QPoint(25+i,25+j),3,3);
        p.setBrush(Qt::NoBrush);
        label({w/2-52,10,104,30}, "周五  10:24");
        p.setPen(QPen(ink, 1.5));
        for (int r : {3,6,9}) p.drawArc(QRect(w-72-r,29-r,2*r,2*r),45*16,90*16);
        label({w-64,10,47,30}, "86%");
        const QString app = focus=="Terminal" || focus=="Calculator" || focus=="Settings" ? focus : "Window";
        const int y = (h-132)/2;
        glass({29.,qreal(y),w-86.,132.}, app, 11);
        const QString title = app == "Terminal" ? "Konsole" : app == "Settings" ? "系统设置"
                            : app == "Calculator" ? "KCalc" : "Dolphin";
        label({46,y+6,w-120,28}, title, Qt::AlignLeft);
        p.setPen(edge);
        p.drawLine(30,y+39,w-58,y+39);
        label({46,y+51,120,26}, app == "Terminal" ? "$  ls" : app == "Calculator" ? "24 × 3" : "个人文件夹", Qt::AlignLeft);
        label({46,y+84,120,26}, app == "Terminal" ? "Mist" : app == "Calculator" ? "72" : "文档", Qt::AlignLeft);
        if (focus == "RunnerRadius") {
            glass({22,54,w-44.,49}, "Plasma", values["RunnerRadius"].toInt());
            label({44,54,w-88,49}, "搜索…", Qt::AlignLeft);
        } else if (focus == "Notification" || focus == "DialogRadius") {
            glass({w-195.,54,181,65}, focus == "Notification" ? focus : "Plasma", values["DialogRadius"].toInt());
            label({w-195,54,181,65}, focus == "Notification" ? "文件已保存" : "桌面弹窗");
        } else {
            const int x = w-163, top = y+53;
            glass({qreal(x),qreal(top),140,92}, "Menu", values["MenuRadius"].toInt());
            QColor selected(accent);
            selected.setAlphaF(.18 + .14 * (motion.state()==QAbstractAnimation::Running ? motion.currentValue().toReal() : 0));
            p.setPen(Qt::NoPen);
            p.setBrush(selected);
            p.drawRoundedRect(QRect(x+7,top+8,126,36),7,7);
            p.setBrush(Qt::NoBrush);
            label({x+21,top+8,110,36}, "打开", Qt::AlignLeft);
            label({x+21,top+47,110,36}, "复制路径", Qt::AlignLeft);
        }
        glass({w/2.-90,h-54.,180,44}, "Plasma", values["DockRadius"].toInt());
        p.setPen(Qt::NoPen);
        const QColor dots[] = {accent, QColor("#79c4b4"), QColor("#a495ef"), QColor("#efb581")};
        for (int i=0; i<4; ++i) {
            p.save();
            p.translate(w/2-72+i*40,h-46);
            p.setBrush(dots[i]);
            p.drawRoundedRect(QRect(0,0,24,24),7,7);
            p.setBrush(Qt::NoBrush);
            p.setPen(QPen(QColor("#183451"), 1.6, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin));
            if (i == 0) {
                p.drawPolyline(QPolygon{{5,17},{5,6},{10,6},{12,9},{19,9},{19,17},{5,17}});
            } else if (i == 1) {
                p.drawEllipse(QRect(5,5,14,14));
                p.drawEllipse(QRect(9,5,6,14));
                p.drawLine(5,12,19,12);
            } else if (i == 2) {
                p.drawPolyline(QPolygon{{6,7},{11,12},{6,17}});
                p.drawLine(12,17,18,17);
            } else {
                p.drawEllipse(QRect(8,8,8,8));
                for (int j=0; j<8; ++j) {
                    p.translate(12,12);
                    p.rotate(45);
                    p.translate(-12,-12);
                    p.drawLine(12,4,12,5);
                }
            }
            p.restore();
        }
        p.setBrush(accent);
        p.drawRoundedRect(QRect(w/2-68,h-16,16,3),1.5,1.5);
    }
};
} // namespace MistSettings
