// SPDX-License-Identifier: MIT
#include "settings.h"
#include "settingsscene.h"

QString settingsBackend()
{
    const QString local = QCoreApplication::applicationDirPath() + "/mist-settings/preferences.py";
    if (QFileInfo::exists(local)) return local;
    return QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation)
         + "/mist/settings/preferences.py";
}

namespace {
const QStringList roles{"Plasma", "Notification", "Window", "Menu", "Terminal", "Settings", "Calculator"};

class Center final : public QDialog {
public:
    QJsonObject baseline, draft;
    MistSettings::Scene *scene = new MistSettings::Scene;
    QComboBox *mode = new QComboBox;
    QTabWidget *tabs = new QTabWidget;
    QLabel *scope = new QLabel;
    QLabel *status = new QLabel;
    QLabel *resizeState = new QLabel;
    QLabel *cacheState = new QLabel;
    QPushButton *resizeOff = new QPushButton("关闭受管启动项");
    QPushButton *cacheOff = new QPushButton("本次会话恢复内置模糊");
    QPushButton *apply = new QPushButton("应用");
    QPushButton *reset = new QPushButton("恢复雾璃默认值");
    QMap<QString, QSpinBox *> controls;
    QMap<QString, QSlider *> sliders;
    bool syncing = false, busy = false;

    Center()
    {
        setWindowTitle("雾璃设置中心");
        setWindowIcon(QIcon::fromTheme("mist-launcher-symbolic"));
        setProperty("mistOpacity", .93);
        auto root = new QVBoxLayout(this);
        root->setContentsMargins(26,22,26,20);
        root->setSpacing(16);
        auto top = new QHBoxLayout;
        auto title = new QLabel("雾璃设置中心");
        QFont f = title->font();
        f.setPixelSize(23);
        f.setWeight(QFont::DemiBold);
        title->setFont(f);
        top->addWidget(title);
        top->addStretch();
        top->addWidget(new QLabel("预览与编辑"));
        mode->addItems({"月夜 · 深色", "晨光 · 浅色"});
        mode->setCurrentIndex(palette().window().color().lightness()<128 ? 0 : 1);
        top->addWidget(mode);
        root->addLayout(top);
        auto body = new QHBoxLayout;
        body->setSpacing(22);
        auto left = new QVBoxLayout;
        left->setSpacing(12);
        left->addWidget(scene,1);
        scope->setWordWrap(true);
        scope->setMinimumHeight(63);
        left->addWidget(scope);
        body->addLayout(left, 10);
        tabs->setDocumentMode(true);
        body->addWidget(tabs, 11);
        root->addLayout(body,1);
        auto materials = page("背景材质");
        hint(materials, "背景不透明度　·　文字和图标保持清晰");
        row(materials, "Plasma", "面板与弹窗");
        row(materials, "Notification", "系统通知");
        row(materials, "Window", "应用窗口");
        row(materials, "Menu", "Qt 菜单");
        row(materials, "Terminal", "Konsole");
        row(materials, "Settings", "系统设置");
        row(materials, "Calculator", "KCalc");
        auto geometry = page("圆角与动效");
        row(geometry, "PanelRadius", "顶栏圆角");
        row(geometry, "DockRadius", "Dock 圆角");
        row(geometry, "DialogRadius", "弹窗圆角");
        row(geometry, "RunnerRadius", "搜索圆角");
        row(geometry, "MenuRadius", "菜单圆角");
        row(geometry, "Motion", "悬停时长");
        row(geometry, "Blur", "全局模糊");
        hint(geometry, "模糊强度由 KWin 管理，影响所有主题。恢复雾璃默认值会保留它。");
        auto experiments = page("实验");
        hint(experiments, "Wayland 缓冲复用　·　Dolphin、Ark、KCalc");
        for (auto label : {resizeState, cacheState}) {
            label->setWordWrap(true);
            label->setTextFormat(Qt::PlainText);
            label->setTextInteractionFlags(Qt::TextSelectableByMouse);
        }
        resizeState->setAlignment(Qt::AlignTop | Qt::AlignLeft);
        auto report = new QScrollArea;
        report->setWidgetResizable(true);
        report->setFrameShape(QFrame::NoFrame);
        report->setMinimumHeight(102);
        report->setWidget(resizeState);
        experiments->addWidget(report,1);
        experiments->addWidget(resizeOff,0,Qt::AlignLeft);
        hint(experiments, "模糊缓存　·　KWin 6.8.4，影响整个会话");
        experiments->addWidget(cacheState);
        experiments->addWidget(cacheOff,0,Qt::AlignLeft);
        auto refresh = new QPushButton("刷新检测");
        experiments->addWidget(refresh,0,Qt::AlignLeft);

        auto footer = new QHBoxLayout;
        auto cancel = new QPushButton("取消");
        apply->setProperty("mistPrimary", true);
        status->setWordWrap(true);
        status->setTextFormat(Qt::PlainText);
        footer->addWidget(reset);
        footer->addWidget(status,1);
        footer->addWidget(cancel);
        footer->addWidget(apply);
        root->addLayout(footer);
        for (auto b : findChildren<QPushButton *>()) {
            b->setAutoDefault(false);
            b->setMinimumHeight(36);
        }
        connect(mode, &QComboBox::currentIndexChanged, this, [this]{ sync(); });
        connect(tabs, &QTabWidget::currentChanged, this, [this](int index) {
            scene->focus = index == 1 ? "PanelRadius" : "Window";
            sync();
            if (index == 2) request("experiments");
        });
        connect(cancel, &QPushButton::clicked, this, &QDialog::reject);
        connect(reset, &QPushButton::clicked, this, [this] {
            draft = baseline["defaults"].toObject();
            controls["Blur"]->setValue(baseline["blur"].toInt());
            sync();
        });
        connect(apply, &QPushButton::clicked, this, [this] {
            QJsonObject input{{"values",draft},{"revision",baseline["revision"]}};
            if (blurChanged()) {
                input["oldBlur"] = baseline["blur"];
                input["blur"] = controls["Blur"]->value();
            }
            request("apply",input);
        });
        connect(refresh, &QPushButton::clicked, this, [this]{ request("experiments"); });
        for (auto button : {resizeOff,cacheOff})
            connect(button,&QPushButton::clicked,this,[this,button] {
                if (QMessageBox::question(this,button->text(),"立即执行此操作？不会应用预览中的设置。")
                        == QMessageBox::Yes)
                    request(button == resizeOff ? "disable-resize" : "disable-cache");
            });
        resize(960,596);
    }

    QVBoxLayout *page(const QString &name)
    {
        auto widget = new QWidget;
        tabs->addTab(widget,name);
        auto layout = new QVBoxLayout(widget);
        layout->setContentsMargins(8,15,8,6);
        layout->setSpacing(10);
        return layout;
    }

    void hint(QVBoxLayout *layout, const QString &text)
    {
        auto label = new QLabel(text);
        label->setWordWrap(true);
        layout->addWidget(label);
    }

    void row(QVBoxLayout *layout, QString key, QString title)
    {
        auto line = new QHBoxLayout;
        auto label = new QLabel(title);
        label->setMinimumWidth(92);
        auto slider = new QSlider(Qt::Horizontal);
        auto spin = new QSpinBox;
        controls.insert(key,spin);
        slider->setAccessibleName(title);
        spin->setAccessibleName(title);
        spin->setMinimumWidth(94);
        spin->setSuffix(key=="Blur" ? " / 15" : key.endsWith("Radius") ? " px" : "%");
        line->addWidget(label);
        line->addWidget(slider,1);
        line->addWidget(spin);
        layout->addLayout(line);
        connect(spin,&QSpinBox::valueChanged,slider,&QSlider::setValue);
        connect(slider,&QSlider::valueChanged,spin,&QSpinBox::setValue);
        connect(spin,&QSpinBox::valueChanged,this,[this,key](int value) {
            if (syncing) return;
            if (key != "Blur") draft[field(key)] = value;
            scene->focus = key;
            if (key=="Motion") {
                scene->motion.stop();
                scene->motion.setDuration(qRound(135 * value / 100.));
                if (value && style()->styleHint(QStyle::SH_Widget_Animate)) scene->motion.start();
            }
            updatePreview();
        });
        sliders.insert(key,slider);
        for (QWidget *control : QList<QWidget *>{spin, slider}) {
            control->setObjectName(key);
            control->installEventFilter(this);
        }
    }

    bool eventFilter(QObject *target, QEvent *event) override
    {
        if (event->type()==QEvent::FocusIn && !busy && !baseline.isEmpty()) {
            scene->focus = target->objectName();
            updatePreview();
        }
        return QDialog::eventFilter(target,event);
    }

    QString field(const QString &key) const
    {
        return roles.contains(key) ? key + (mode->currentIndex()==0 ? "Dark" : "Light") : key;
    }

    bool blurChanged() const { return controls["Blur"]->value()!=baseline["blur"].toInt(); }

    void sync()
    {
        syncing = true;
        const auto limits = baseline["limits"].toObject();
        for (auto it=controls.cbegin(); it!=controls.cend(); ++it) {
            const auto key = field(it.key());
            auto spin = it.value();
            const auto range = limits[key].toArray();
            const int low = key=="Blur" ? 1 : range.at(0).toInt();
            const int high = key=="Blur" ? 15 : range.at(1).toInt();
            auto slider = sliders[it.key()];
            spin->setRange(low,high);
            slider->setRange(low,high);
            if (key!="Blur") spin->setValue(draft[key].toInt());
            slider->setValue(spin->value());
        }
        syncing = false;
        updatePreview();
    }

    void updatePreview()
    {
        scene->dark = mode->currentIndex()==0;
        scene->blur = controls["Blur"]->value();
        scene->values = draft;
        scene->colors = baseline["colors"].toObject();
        scene->update();
        const QString key = scene->focus;
        QString detail;
        if (tabs->currentIndex()==2)
            detail = "实验操作单独确认。关闭启动项只影响新进程，已运行的应用不受影响。";
        else if (key=="Blur")
            detail = "KWin 全局模糊　·　预览为近似效果。应用后请求重载内置模糊，不改变特效开关。";
        else if (key=="Motion")
            detail = "Qt 按钮等控件的悬停时长，100% 为 135 毫秒，滚动条为 160 毫秒。0% 关闭过渡。重开应用生效。";
        else if (key=="Terminal")
            detail = "Konsole 的 Mist 配色、工具栏与标签栏。重新打开终端进程生效，保留个人命令与字体。";
        else if (key=="Menu" || key=="MenuRadius")
            detail = "受支持的 Qt 菜单与 Konsole 标签搜索框。重开应用生效，圆角对深浅色都有效。";
        else if (key=="Window" || key=="Settings" || key=="Calculator")
            detail = (key=="Window" ? QString("Dolphin、Ark、KDialog 和支持的文件对话框") :
                      key=="Settings" ? QString("系统设置主窗口底层") : QString("KCalc 主窗口"))
                   + "　·　重开应用生效，应用自行绘制的区域不变。";
        else {
            const QMap<QString,QString> names{{"Plasma","顶栏、Dock、标准弹窗与 KRunner"},
                {"Notification","系统通知"},{"PanelRadius","三段顶栏"},{"DockRadius","底部 Dock"},
                {"DialogRadius","标准弹窗与通知"},{"RunnerRadius","顶部和浮动 KRunner"}};
            detail = names.value(key) + "　·　更新 Plasma 资源，重新登录后生效。圆角对深浅色都有效。";
        }
        scope->setText(detail);
        bool dirty = draft != baseline["values"].toObject() || blurChanged();
        apply->setEnabled(dirty);
        reset->setEnabled(draft!=baseline["defaults"].toObject() || blurChanged());
        status->setText(dirty ? (blurChanged() ? "将修改 KWin 全局模糊强度" : "尚未应用 · 可同时编辑两种配色")
                              : "预览不会切换桌面主题");
    }

    bool checkPreview()
    {
        if (baseline.isEmpty()) return false;
        const auto initial = draft;
        mode->setCurrentIndex(0);
        controls["Plasma"]->setValue(42);
        mode->setCurrentIndex(1);
        if (controls["Plasma"]->value()!=initial["PlasmaLight"].toInt()) return false;
        controls["Window"]->setValue(65);
        mode->setCurrentIndex(0);
        if (controls["Plasma"]->value()!=42 || draft["WindowLight"].toInt()!=65) return false;
        tabs->setCurrentIndex(1);
        controls["MenuRadius"]->setValue(4);
        if (scene->values["MenuRadius"].toInt()!=4 || !apply->isEnabled()) return false;
        reset->click();
        return draft==baseline["defaults"].toObject() && !blurChanged() && !scene->grab().isNull();
    }

    void reject() override { if (!busy) QDialog::reject(); }

    void request(const QString &action, QJsonObject input={})
    {
        if (busy) return;
        if (action=="experiments") {
            resizeOff->setEnabled(false);
            cacheOff->setEnabled(false);
        }
        busy = true;
        setEnabled(false);
        auto proc = new QProcess(this);
        auto finish = [this,proc,action] {
            const auto result = QJsonDocument::fromJson(proc->readAllStandardOutput()).object();
            const auto message = QString::fromUtf8(proc->readAllStandardError()).trimmed();
            proc->deleteLater();
            busy = false;
            setEnabled(true);
            if (proc->exitCode()!=0 || result.isEmpty()) {
                if (QCoreApplication::arguments().contains("--test")) {
                    qWarning() << message;
                    QCoreApplication::exit(2);
                    return;
                }
                QMessageBox::warning(this,"雾璃设置中心",message.isEmpty() ? "无法读取设置组件，请检查安装。" : message);
                if (action=="read") reject();
                return;
            }
            if (action=="read" || action=="apply") {
                baseline = result;
                draft = baseline["values"].toObject();
                syncing = true;
                controls["Blur"]->setValue(baseline["blur"].toInt());
                sync();
                if (action=="read" && QCoreApplication::arguments().contains("--test")) {
                    QCoreApplication::exit(checkPreview() ? 0 : 3);
                    return;
                }
                if (action=="apply") {
                    status->setText(result.contains("reload") && !result["reload"].toBool()
                        ? "设置已保存。模糊未能重载，请重新登录。" : "已保存 · 重开应用或重新登录后生效");
                    status->setToolTip(result["backup"].toString());
                }
            } else {
                QStringList apps, processes;
                for (auto app : result["configured"].toArray()) apps << app.toString();
                for (auto line : result["processes"].toArray()) processes << line.toString();
                resizeState->setText("适用 Qt " + result["qt"].toString() + "　·　当前 Qt " + qVersion()
                    + "\n受管启动项　" + (apps.isEmpty() ? "无" : apps.join("、")) + "\n"
                    + (processes.isEmpty() ? "未检测到可读取的应用进程" : processes.join("\n")));
                resizeOff->setEnabled(!apps.isEmpty());
                cacheState->setText("当前 KWin " + result["kwin"].toString()
                                    + "　·　mistcache " + result["cache"].toString());
                cacheOff->setEnabled(result["canStop"].toBool());
            }
        };
        connect(proc,&QProcess::finished,this,finish);
        connect(proc,&QProcess::errorOccurred,this,[finish](QProcess::ProcessError error){
            if (error==QProcess::FailedToStart) finish();
        });
        proc->start("python3", {"-B","-E","-s",settingsBackend(),action});
        proc->write(QJsonDocument(input).toJson());
        proc->closeWriteChannel();
    }
};
} // namespace

int runSettings(QApplication &app)
{
    QApplication::setStyle("Mist");
    Center center;
    center.show();
    center.request("read");
    return app.exec();
}
