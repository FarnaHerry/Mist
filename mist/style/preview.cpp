// SPDX-License-Identifier: MIT
#include <QtWidgets>
#include <KWindowEffects>
#include "settings.h"

static QPalette mistPalette(bool dark, int color)
{
    QPalette p;
    const QStringList accents = dark ? QStringList{"#84d5ff","#70e6c2","#bea6ff","#ffa8c0","#ffca84"}
                                      : QStringList{"#036eae","#007c65","#7150ba","#b63668","#995512"};
    const QColor ink(dark?"#eff6ff":"#102c43"), panel(dark?"#122033":"#f1f9ff");
    for (auto role:{QPalette::ButtonText,QPalette::Text,QPalette::WindowText,QPalette::ToolTipText})
        p.setColor(role,ink);
    for (auto role:{QPalette::Button,QPalette::Window,QPalette::ToolTipBase,QPalette::AlternateBase})
        p.setColor(role,panel);
    p.setColor(QPalette::Base,QColor(dark?"#122338":"#ffffff"));
    p.setColor(QPalette::PlaceholderText,QColor(dark?"#9aafc6":"#506c81"));
    for (auto role:{QPalette::Highlight,QPalette::Accent,QPalette::Link}) p.setColor(role,QColor(accents.at(color)));
    p.setColor(QPalette::HighlightedText,dark?QColor("#062841"):QColor("#ffffff"));
    for (auto role:{QPalette::Text,QPalette::WindowText,QPalette::ButtonText})
        p.setColor(QPalette::Disabled,role,QColor(dark?"#8293a7":"#8296a3"));
    return p;
}

static QPushButton *button(QString name, QString icon={})
{
    auto *b=new QPushButton(name);
    if (!icon.isEmpty()) b->setIcon(QIcon::fromTheme(icon));
    b->setMinimumHeight(39);
    return b;
}

static QCheckBox *toggle(QString name, bool value)
{
    auto *box=new QCheckBox(name);
    box->setProperty("mistSwitch",true);
    box->setChecked(value);
    return box;
}

static QVBoxLayout *section(QString text)
{
    auto *layout=new QVBoxLayout;
    layout->setSpacing(15);
    auto *title=new QLabel(text);
    QFont f=title->font(); f.setPixelSize(18); f.setWeight(QFont::DemiBold); title->setFont(f);
    layout->addWidget(title);
    return layout;
}

static QFrame *rule()
{
    auto *line=new QFrame;
    line->setFrameShape(QFrame::HLine);
    return line;
}

static QWidget *workspace()
{
    auto *page=new QWidget;
    auto *layout=new QVBoxLayout(page);
    layout->setContentsMargins(4,10,4,4);
    layout->setSpacing(10);
    auto *toolbar=new QToolBar;
    toolbar->setToolButtonStyle(Qt::ToolButtonTextBesideIcon);
    auto *expand=toolbar->addAction(QIcon::fromTheme("list-add"),"全部展开");
    auto *collapse=toolbar->addAction(QIcon::fromTheme("go-up"),"全部折叠");
    toolbar->addSeparator();
    auto *order=new QToolButton;
    order->setAutoRaise(true);
    order->setText("按名称排序");
    order->setPopupMode(QToolButton::MenuButtonPopup);
    auto *sortMenu=new QMenu(order);
    order->setMenu(sortMenu);
    toolbar->addWidget(order);
    layout->addWidget(toolbar);

    auto *split=new QSplitter;
    split->setHandleWidth(18);
    split->setChildrenCollapsible(false);
    layout->addWidget(split,1);
    auto *tree=new QTreeWidget;
    tree->setProperty("mistFileView",true);
    tree->setHeaderLabels({"资源名称","类型","大小"});
    tree->setUniformRowHeights(true);
    tree->setSelectionMode(QAbstractItemView::ExtendedSelection);
    tree->header()->setStretchLastSection(false);
    tree->header()->setSectionResizeMode(0,QHeaderView::Stretch);
    tree->setColumnWidth(1,98);
    tree->setColumnWidth(2,90);
    tree->setMinimumWidth(335);
    const QStringList types={"PNG","SVG","QML","Colors"};
    int n=0;
    for (const QString group:{"桌面壁纸","冰璃指针","窗口装饰","配色方案"}) {
        auto *parent=new QTreeWidgetItem(tree,{group,"文件夹"});
        parent->setFlags(parent->flags() | Qt::ItemIsAutoTristate);
        for (const QString name:{"月夜","晨光","松屿","远山"}) {
            auto *item=new QTreeWidgetItem(parent,{name,types[n],
                                                  QString::number(84+17*n+parent->childCount()*8)+" KB"});
            item->setSizeHint(0,{120,30});
            item->setCheckState(0,parent->childCount()<=2 ? Qt::Checked : Qt::Unchecked);
        }
        parent->setCheckState(0,Qt::PartiallyChecked);
        parent->setSizeHint(0,{120,30});
        parent->setExpanded(n++<2);
    }
    tree->setSortingEnabled(true);
    tree->sortByColumn(0,Qt::AscendingOrder);
    tree->setCurrentItem(tree->topLevelItem(0)->child(0));
    tree->topLevelItem(0)->setExpanded(true);
    QObject::connect(expand,&QAction::triggered,tree,&QTreeWidget::expandAll);
    QObject::connect(collapse,&QAction::triggered,tree,&QTreeWidget::collapseAll);
    QObject::connect(order,&QToolButton::clicked,tree,[tree]{
        tree->sortByColumn(0,tree->header()->sortIndicatorOrder()==Qt::AscendingOrder
                              ? Qt::DescendingOrder : Qt::AscendingOrder);
    });
    sortMenu->addAction("名称升序",tree,[tree]{tree->sortByColumn(0,Qt::AscendingOrder);});
    sortMenu->addAction("名称降序",tree,[tree]{tree->sortByColumn(0,Qt::DescendingOrder);});
    split->addWidget(tree);
    auto *group=new QGroupBox("导出选项");
    group->setCheckable(true);
    auto *form=new QFormLayout(group);
    form->setContentsMargins(18,14,18,18);
    form->setHorizontalSpacing(16);
    form->setFieldGrowthPolicy(QFormLayout::AllNonFixedFieldsGrow);
    form->setLabelAlignment(Qt::AlignLeft|Qt::AlignVCenter);
    form->setVerticalSpacing(12);
    auto *date=new QDateEdit(QDate::currentDate());
    date->setCalendarPopup(true);
    date->setDisplayFormat("yyyy-MM-dd");
    form->addRow("日期",date);
    auto *quality=new QDial;
    quality->setRange(0,100);
    quality->setFixedSize(72,72);
    quality->setNotchesVisible(true);
    auto *value=new QSpinBox;
    value->setSuffix("%");
    value->setRange(0,100);
    QObject::connect(quality,&QDial::valueChanged,value,&QSpinBox::setValue);
    QObject::connect(value,&QSpinBox::valueChanged,quality,&QDial::setValue);
    quality->setValue(72);
    auto *row=new QHBoxLayout;
    row->setSpacing(16);
    row->addWidget(quality);
    row->addWidget(value);
    form->addRow("质量",row);
    auto *notes=new QPlainTextEdit;
    notes->setPlaceholderText("添加导出备注…");
    form->addRow("备注",notes);
    split->addWidget(group);
    split->setSizes({510,318});
    return page;
}

int main(int argc,char **argv)
{
    QCoreApplication::setApplicationName("mist-style-preview");
    QApplication app(argc,argv);
    const auto args=app.arguments();
    const bool test=args.contains("--test");
    if (args.contains("--settings")) return runSettings(app);
    if (!args.contains("--system") && !QApplication::setStyle("Mist")) {
        qCritical("Mist is not on the Qt plugin path");
        return 1;
    }
    qInfo()<<"active style:"<<app.style()->objectName();
    const bool kv=args.contains("--system") &&
        app.style()->objectName().startsWith("kvantum",Qt::CaseInsensitive);
    if (!kv && app.style()->objectName().compare("Mist",Qt::CaseInsensitive)) return 2;
    const bool systemDark=app.palette().color(QPalette::Window).lightness()<128;
    bool dark=kv ? app.style()->objectName().endsWith("-dark") : test||systemDark;
    int accent=0;
    app.setPalette(mistPalette(dark,accent));
    QWidget window;
    window.setWindowTitle("Mist Style  ·  雾璃控件预览");
    window.setWindowIcon(QIcon::fromTheme("mist-launcher-symbolic"));
    auto *root=new QVBoxLayout(&window);
    root->setContentsMargins(32,24,32,20);
    root->setSpacing(18);
    auto *top=new QHBoxLayout;
    auto *title=new QLabel("Mist Style");
    QFont font=title->font(); font.setPixelSize(22);font.setWeight(QFont::DemiBold);title->setFont(font);
    top->addWidget(title);
    top->addStretch();
    auto *colors=new QComboBox;
    colors->addItems({"冰蓝","薄荷","紫藤","蔷薇","琥珀"});
    top->addWidget(colors);
    auto *mode=button(dark?"晨光":"月夜");
    top->addWidget(mode);
    root->addLayout(top);
    auto *tabs=new QTabWidget;
    tabs->setDocumentMode(true);
    auto *page=new QWidget;
    tabs->addTab(page,"控件总览");
    root->addWidget(tabs);
    auto *grid=new QGridLayout(page);
    grid->setContentsMargins(18,23,18,22); grid->setHorizontalSpacing(42);grid->setVerticalSpacing(22);
    grid->setColumnStretch(0,1);grid->setColumnStretch(1,1);
    auto *commands=section("按钮与工具栏");
    grid->addLayout(commands,0,0);
    auto *actions=new QHBoxLayout;
    auto *create=button("新建","list-add");create->setProperty("mistPrimary",true);
    if (kv) create->setDefault(true);
    auto *open=button("打开","folder-open");
    auto *disabled=button("禁用");disabled->setEnabled(false);
    for (auto *b:{create,open,disabled}) actions->addWidget(b);
    commands->addLayout(actions);
    auto *tools=new QHBoxLayout;
    auto *alignment=new QButtonGroup(page);
    auto *line=new QLineEdit;line->setPlaceholderText("搜索文件…");line->setClearButtonEnabled(true);
    line->addAction(QIcon::fromTheme("edit-find"),QLineEdit::LeadingPosition);
    line->setMinimumHeight(39);
    int i=0;
    for (const char *key:{"left","center","right","fill"}) {
        auto *t=new QToolButton;
        t->setIcon(QIcon::fromTheme("format-justify-"+QString::fromLatin1(key)));
        t->setIconSize({19,19});t->setFixedSize(42,37);t->setCheckable(true);
        t->setToolTip(QStringList{"左对齐","居中","右对齐","两端对齐"}.at(i));
        alignment->addButton(t,i++);tools->addWidget(t);
    }
    alignment->button(0)->setChecked(true);
    QObject::connect(alignment,&QButtonGroup::idClicked,line,[line](int n){
        line->setAlignment(QList<Qt::Alignment>{Qt::AlignLeft,Qt::AlignCenter,Qt::AlignRight,Qt::AlignJustify}.at(n));
    });
    tools->addStretch();
    auto *star=new QToolButton;
    star->setCheckable(true);star->setToolTip("收藏");star->setIcon(QIcon::fromTheme("rating"));star->setFixedSize(41,37);
    tools->addWidget(star);
    auto *more=button("更多");
    auto *menu=new QMenu(more);
    menu->addAction(QIcon::fromTheme("document-new"),"新建文件",create,&QPushButton::click);
    menu->addAction(QIcon::fromTheme("folder-open"),"打开列表",open,&QPushButton::click);
    menu->addSeparator();
    menu->addAction("切换明暗",mode,&QPushButton::click);
    more->setMenu(menu);tools->addWidget(more);commands->addLayout(tools);
    auto *inputs=section("输入控件");grid->addLayout(inputs,0,1);
    inputs->addWidget(line);
    auto *row=new QHBoxLayout;
    auto *sort=new QComboBox;sort->addItems({"按名称排序","按名称倒序","按添加顺序"});
    sort->setMinimumHeight(39);
    auto *spin=new QSpinBox;spin->setButtonSymbols(QAbstractSpinBox::PlusMinus);
    spin->setAlignment(Qt::AlignCenter);spin->setValue(24);spin->setMinimumHeight(39);
    row->addWidget(sort,3);row->addWidget(spin,2);inputs->addLayout(row);
    grid->addWidget(rule(),1,0,1,2);
    auto *options=section("选择控件");grid->addLayout(options,2,0);
    auto *choices=new QGridLayout;choices->setVerticalSpacing(15);
    auto *first=new QCheckBox("复选框");first->setChecked(true);
    auto *half=new QCheckBox("三态选择");half->setCheckState(Qt::PartiallyChecked);
    choices->addWidget(first,0,0);choices->addWidget(half,0,1);choices->addWidget(new QCheckBox("禁用"),0,2);
    auto *normal=new QRadioButton("标准");normal->setChecked(true);
    auto *compact=new QRadioButton("紧凑");
    choices->addWidget(normal,1,0);choices->addWidget(compact,1,1);choices->addWidget(new QRadioButton("禁用"),1,2);
    auto *blur=toggle("模糊",true), *tips=toggle("提示",true);
    choices->addWidget(blur,2,0);choices->addWidget(tips,2,1);choices->addWidget(toggle("禁用",false),2,2);
    for(int r=0;r<3;++r)choices->itemAtPosition(r,2)->widget()->setEnabled(false);
    options->addLayout(choices);
    auto *range=section("滑块与进度");grid->addLayout(range,2,1);
    auto *progress=new QProgressBar;progress->setValue(42);progress->setFixedHeight(26);
    auto *timer=new QTimer(&window);
    timer->setInterval(120);
    QVector<QSlider*> sliders;
    for (int n=0;n<3;++n) {
        auto *r=new QHBoxLayout;
        auto *control=new QToolButton;
        control->setAutoRaise(true);control->setFixedSize(28,26);
        control->setIcon(QIcon::fromTheme(QStringList{"audio-volume-high","brightness-high","media-playback-start"}.at(n)));
        control->setToolTip(QStringList{"示例音量归零","示例亮度归零","播放或暂停"}.at(n));r->addWidget(control);
        if (n!=2) {
            auto *s=new QSlider(Qt::Horizontal);s->setRange(0,100);s->setValue(n==0?68:45);
            s->setMinimumHeight(26);sliders<<s;
            auto *val=new QLabel(QString::number(s->value())+"%");val->setFixedWidth(47);val->setAlignment(Qt::AlignRight|Qt::AlignVCenter);
            QObject::connect(s,&QSlider::valueChanged,val,[val](int v){val->setText(QString::number(v)+"%");});
            QObject::connect(control,&QToolButton::clicked,s,[s]{s->setValue(0);});
            r->addWidget(s);r->addWidget(val);
        } else {
            r->addWidget(progress);
            QObject::connect(control,&QToolButton::clicked,timer,[=]{
                if (timer->isActive()) timer->stop();
                else { if(progress->value()==100)progress->setValue(0);timer->start(); }
                control->setIcon(QIcon::fromTheme(timer->isActive()?"media-playback-pause":"media-playback-start"));
            });
            QObject::connect(timer,&QTimer::timeout,progress,[=]{
                progress->setValue(progress->value()+1);
                if(progress->value()==100)control->click();
            });
        }
        range->addLayout(r);
    }
    auto *files=new QListWidget;
    files->setProperty("mistFileView",true);
    tabs->addTab(files,"列表与菜单");
    auto *details=workspace();
    tabs->addTab(details,"工具栏与分栏");
    files->setSelectionMode(QAbstractItemView::ExtendedSelection);
    const QStringList sample={"松屿","冰璃.svg","晨光.png","月夜.png","设计记录.txt","雾璃配色.colors","系统设置","桌面主题","下载","窗口装饰","其他资源","图标","截图","视频","草稿","文档"};
    for (const auto &name:sample) {
        auto *item=new QListWidgetItem(QIcon::fromTheme(name.contains('.')?"text-x-generic":"folder"),name,files);
        item->setSizeHint({180,38});
    }
    files->setCurrentRow(0);
    files->setContextMenuPolicy(Qt::CustomContextMenu);
    QObject::connect(files,&QListWidget::customContextMenuRequested,menu,[=](QPoint pos){menu->popup(files->viewport()->mapToGlobal(pos));});
    QObject::connect(sort,&QComboBox::currentIndexChanged,files,[=](int n){
        if(n<2)files->sortItems(n==0?Qt::AscendingOrder:Qt::DescendingOrder);
        else for (const auto &name:sample) {
            auto matches=files->findItems(name,Qt::MatchExactly);
            if(!matches.isEmpty())files->addItem(files->takeItem(files->row(matches.first())));
        }
    });
    QObject::connect(line,&QLineEdit::textChanged,files,[=](const QString &s){
        for(int j=0;j<files->count();++j)files->item(j)->setHidden(!files->item(j)->text().contains(s,Qt::CaseInsensitive));
    });
    QObject::connect(line,&QLineEdit::returnPressed,open,&QPushButton::click);
    QObject::connect(open,&QPushButton::clicked,tabs,[=]{tabs->setCurrentIndex(1);});
    QObject::connect(create,&QPushButton::clicked,&window,[&]{
        bool ok=false;
        auto name=QInputDialog::getText(&window,"新建示例文件","文件名",QLineEdit::Normal,"未命名.txt",&ok).trimmed();
        if (ok&&!name.isEmpty()){line->clear();files->addItem(name);files->setCurrentRow(files->count()-1);tabs->setCurrentIndex(1);}
    });
    QObject::connect(compact,&QRadioButton::toggled,page,[=](bool value){
        grid->setVerticalSpacing(value?9:22);
        for (auto *s:{commands,options,inputs,range})s->setSpacing(value?6:15);
    });
    QObject::connect(blur,&QCheckBox::toggled,&window,[&](bool value){
        if (window.windowHandle() && !test) KWindowEffects::enableBlurBehind(window.windowHandle(),value);
    });
    QObject::connect(tips,&QCheckBox::toggled,page,[=](bool value){
        for (auto *t:page->findChildren<QToolButton *>()) {
            if (!value) t->setProperty("tip",t->toolTip());
            t->setToolTip(value?t->property("tip").toString():QString());
        }
    });
    // A preview may use a different palette from the desktop icon pack.
    auto palette=[&]{
        app.setPalette(mistPalette(dark,accent));
        mode->setText(dark?"晨光":"月夜");
        for (auto *b:window.findChildren<QAbstractButton *>()) {
            if (b->icon().isNull()) continue;
            auto pix=b->icon().pixmap(44,44);
            if (pix.isNull()) continue;
            QPainter pp(&pix);
            pp.setCompositionMode(QPainter::CompositionMode_SourceIn);
            pp.fillRect(pix.rect(),app.palette().color(QPalette::WindowText));
            pp.end();
            b->setIcon(QIcon(pix));
        }
        window.update();
    };
    QObject::connect(colors,&QComboBox::currentIndexChanged,&window,[&](int n){accent=n;palette();});
    QObject::connect(mode,&QPushButton::clicked,&window,[&]{dark=!dark;palette();});
    auto *foot=new QHBoxLayout;
    foot->addWidget(new QLabel("透明度"));
    auto *opacity=new QSlider(Qt::Horizontal);
    opacity->setRange(0,75);
    opacity->setFixedWidth(170);
    auto *opacityLabel=new QLabel;
    opacityLabel->setMinimumWidth(54);
    QObject::connect(opacity,&QSlider::valueChanged,&window,[&](int n){
        window.setProperty("mistOpacity",1.-n/100.);
        window.update();
        opacityLabel->setText(QString::number(n)+"%");
    });
    opacity->setValue(dark ? 33 : 27);
    foot->addWidget(opacity);
    foot->addWidget(opacityLabel);
    foot->addStretch();
    foot->addWidget(new QLabel("仅操作示例数据   "));
    if (!test && !kv && QFileInfo::exists(settingsBackend())) {
        auto *settings = button("设置中心", "configure");
        foot->addWidget(settings);
        QObject::connect(settings, &QPushButton::clicked, &window, [] {
            QProcess::startDetached(QCoreApplication::applicationFilePath(), {"--settings"});
        });
    }
    auto *done=button("关闭");foot->addWidget(done);
    QObject::connect(done,&QPushButton::clicked,&window,&QWidget::close);
    root->addLayout(foot);
    if (kv) {
        window.setWindowTitle("Mist KV · 雾璃控件预览");
        title->setText("Mist KV");
        mode->setText(dark ? "月夜" : "晨光");
        // The SVGs have fixed colors and opacity.
        for (auto *control : QList<QWidget *>{mode, colors, opacity}) {
            control->setEnabled(false);
            control->setToolTip("Kvantum 的配色和透明度由主题文件指定");
        }
    }
    window.ensurePolished();
    palette();
    window.resize(924,588);
    if (args.contains("--workspace")) tabs->setCurrentWidget(details);
    window.show();
    if(test) {
        for (const QString key:{"dark","light"}) {
            if (kv && dark != (key=="dark")) continue;
            app.processEvents();
            const QImage img=window.grab().toImage();
            if (img.pixelColor(4,4).alpha()==255) return 5;
            if(img.isNull() || !img.save(key+".png"))return 3;
            tabs->setCurrentWidget(details);app.processEvents();
            if(!window.grab().save("workspace-"+key+".png"))return 3;
            tabs->setCurrentIndex(0);
            mode->click();app.processEvents();
        }
        create->setFocus();
        half->click();compact->click();star->click();spin->stepUp();sliders.front()->setValue(50);
        tabs->setCurrentIndex(1);app.processEvents();window.grab().save("list.png");
        if (!star->isChecked()||spin->value()!=25)return 4;
        tabs->setCurrentIndex(0);
        menu->popup(window.mapToGlobal(QPoint(80,80)));app.processEvents();
        menu->grab().save("menu.png");menu->close();
        for (auto key:{"Fusion","Mist","Breeze","Mist"}) {
            if (!QApplication::setStyle(key)) continue;
            app.processEvents(); window.grab();
        }
        return 0;
    }
    return app.exec();
}
