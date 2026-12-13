"""Steam-like window chrome and cover rendering, independent of catalogue logic."""
from PySide6.QtCore import Qt, QObject, QEvent, QSize, QVariantAnimation, QEasingCurve, QRect
from PySide6.QtGui import QColor, QPainter, QLinearGradient, QFont, QFontMetrics, QIcon, QPixmap, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QStyledItemDelegate, QStyle, QApplication, QMenu, QListWidget, QListView, QComboBox

def control_icon(kind):
    """Draw monochrome window controls at device-independent size."""
    pixmap=QPixmap(32,32);pixmap.fill(Qt.GlobalColor.transparent);pixmap.setDevicePixelRatio(2)
    painter=QPainter(pixmap);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor('#a8b0ba'),1.2))
    if kind=='brand':
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#98a2ae'))
        painter.drawEllipse(0,0,16,16)
        painter.setPen(QPen(QColor('#171d25'),1.7))
        painter.drawLine(8,3,8,10)
        painter.drawLine(5,7,8,10)
        painter.drawLine(11,7,8,10)
        painter.drawLine(5,12,11,12)
    elif kind=='minimize':painter.drawLine(3,11,13,11)
    elif kind=='maximize':painter.drawRect(3,3,9,9)
    elif kind=='close':painter.drawLine(3,3,12,12);painter.drawLine(12,3,3,12)
    elif kind=='back':painter.drawLine(13,8,3,8);painter.drawLine(3,8,7,4);painter.drawLine(3,8,7,12)
    elif kind=='add':
        painter.setBrush(QColor('#dfe5eb'));painter.setPen(Qt.PenStyle.NoPen);painter.drawRoundedRect(1,1,14,14,2,2);painter.setPen(QPen(QColor('#171d25'),2))
        painter.drawLine(4,8,12,8);painter.drawLine(8,4,8,12)
    painter.end();return QIcon(pixmap)


class Chrome(QFrame):
    def __init__(self, window):
        super().__init__(); self.window=window; self.setObjectName('windowChrome'); self.setFixedHeight(34)
        row=QHBoxLayout(self)
        row.setContentsMargins(14,2,4,0)
        row.setSpacing(0)
        logo=QLabel()
        logo.setPixmap(control_icon('brand').pixmap(QSize(16,16),2.0))
        logo.setFixedSize(16,16)
        row.addWidget(logo)
        row.addSpacing(5)
        row.addWidget(QLabel('WVD',objectName='chromeBrand'))
        row.addSpacing(6)
        for title,actions in [('查看',[('影片库',lambda:window.workspace.home()),('下载任务',lambda:window.workspace.show_tasks()),('设置',window.show_settings)]),('帮助',[('已适配网站',window.show_supported),('日志与故障反馈',window.show_diagnostics)])]:
            button=QPushButton(title);button.setObjectName('chromeMenu');menu=QMenu(button)
            for text,callback in actions:menu.addAction(text,callback)
            button.setMenu(menu);button.setFixedSize(38,26);row.addWidget(button)
        row.addStretch()
        for kind,tip,callback in [('minimize','最小化',window.showMinimized),('maximize','最大化 / 还原',self.toggle),('close','关闭',window.close)]:
            b=QPushButton();b.setIcon(control_icon(kind));b.setObjectName('windowControl');b.setAccessibleName(tip);b.setToolTip(tip);b.setFixedSize(33,28);b.clicked.connect(callback);row.addWidget(b)
    def toggle(self):
        self.window.showNormal() if self.window.isMaximized() else self.window.showMaximized()
    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self.toggle()
    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton and self.window.windowHandle():self.window.windowHandle().startSystemMove()

class EdgeResize(QObject):
    def __init__(self,window):
        super().__init__(window);self.window=window;QApplication.instance().installEventFilter(self)
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.MouseButtonPress and event.button()==Qt.MouseButton.LeftButton and not self.window.isMaximized() and hasattr(obj,'window') and obj.window() is self.window:
            p=self.window.mapFromGlobal(event.globalPosition().toPoint());r=self.window.rect();edges=Qt.Edge(0)
            if p.x()<6:edges|=Qt.Edge.LeftEdge
            if p.x()>r.width()-6:edges|=Qt.Edge.RightEdge
            if p.y()<6:edges|=Qt.Edge.TopEdge
            if p.y()>r.height()-6:edges|=Qt.Edge.BottomEdge
            if edges and self.window.windowHandle():return self.window.windowHandle().startSystemResize(edges)
        return False

def collection_caption(work):
    title, collection = work['title'], work.get('season')
    return f'{title} · {collection}' if collection and collection != title else title


class CoverShelf(QListWidget):
    """Fit whole columns into the actual viewport, including splitter changes."""
    def __init__(self, strip=False):
        super().__init__()
        self.strip = strip
        self.setObjectName('covers')
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setMovement(QListView.Movement.Static)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setWrapping(not strip)
        self.setMouseTracking(True)
        self.setUniformItemSizes(True)
        self.setHorizontalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        if strip:
            self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.setFixedHeight(275)
        else:
            self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setItemDelegate(CoverDelegate(self))
        self.fit_grid()

    def wheelEvent(self, event):
        # Native high resolution trackpads should keep their own momentum.
        if self.strip and not event.pixelDelta().x() and not event.angleDelta().x():
            bar = self.horizontalScrollBar()
            step = event.pixelDelta().y() or round(event.angleDelta().y() * self.gridSize().width() / 120)
            if step and bar.maximum():
                bar.setValue(bar.value() - step)
                event.accept()
                return
        super().wheelEvent(event)

    def fit_grid(self):
        width = self.viewport().width()
        columns = max(1, round(width / 240))
        poster = 160 if self.strip else max(96, min(250, (width - 1) // columns - 20))
        cell = QSize(poster + 20, poster * 3 // 2 + 26)
        if cell != self.gridSize():
            self.setIconSize(QSize(poster, poster * 3 // 2))
            self.setGridSize(cell)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_grid()


class CoverDelegate(QStyledItemDelegate):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.hover = -1
        self.levels = {}
        self.motion = QVariantAnimation(self)
        self.motion.setDuration(180)
        self.motion.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.motion.setStartValue(0.0)
        self.motion.setEndValue(1.0)
        self.motion.valueChanged.connect(self.frame)
        view.entered.connect(lambda index: self.point(index.row()))
        view.viewportEntered.connect(lambda: self.point(-1))
        view.viewport().installEventFilter(self)
        view.model().modelAboutToBeReset.connect(lambda: self.point(-1))

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.Leave, QEvent.Type.Hide):
            self.point(-1)
        return super().eventFilter(obj, event)

    def point(self, row):
        if row == self.hover:
            return
        self.motion.stop()
        self.hover = row
        self.start = self.levels.copy()
        if row >= 0:
            self.start.setdefault(row, 0)
        from motion import enabled
        if enabled():
            self.motion.start()
        else:
            self.frame(1)

    def frame(self, t):
        for row, value in self.start.items():
            level = value * (1 - t) + (t if row == self.hover else 0)
            if level > 0.001:
                self.levels[row] = level
            else:
                self.levels.pop(row, None)
            if row < self.view.count():
                self.view.viewport().update(self.view.visualItemRect(self.view.item(row)))

    def sizeHint(self, option, index):
        return self.view.gridSize()

    def paint(self, painter, option, index):
        painter.save()
        level = self.levels.get(index.row(), 0)
        lift = round(5 * level)
        cover = option.rect.adjusted(10-lift, 9-lift, -10+lift, -17+lift)
        for n in range(6, 0, -1):
            painter.fillRect(cover.adjusted(-n, 2-n, n, n+3), QColor(0,0,0,12+4*(6-n)))
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if icon:
            pix = icon.pixmap(QSize(520,780))
            if not pix.isNull():
                src = pix.rect()
                scale = min(src.width()/cover.width(), src.height()/cover.height())
                src.setSize(cover.size()*scale)
                src.moveCenter(pix.rect().center())
                painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                painter.drawPixmap(cover, pix, src)
        if level:
            title = index.data(Qt.ItemDataRole.DisplayRole).splitlines()[0]
            band = cover.adjusted(0,cover.height()-60,0,0)
            fade = QLinearGradient(band.topLeft(),band.bottomLeft())
            fade.setColorAt(0,QColor(12,17,24,0))
            fade.setColorAt(1,QColor(12,17,24,round(245*level)))
            painter.fillRect(band,fade)
            painter.setPen(QColor(255,255,255,round(255*level)))
            painter.setFont(option.font)
            painter.drawText(band,Qt.AlignmentFlag.AlignCenter,option.fontMetrics.elidedText(title,Qt.TextElideMode.ElideRight,cover.width()-14))
            sheen = QLinearGradient(cover.topLeft(),cover.bottomRight())
            sheen.setColorAt(0, QColor(255,255,255,round(62*level)))
            sheen.setColorAt(.6, QColor(255,255,255,0))
            painter.fillRect(cover,sheen)
        if option.state & (QStyle.StateFlag.State_HasFocus | QStyle.StateFlag.State_Selected):
            painter.setPen(QPen(QColor('#66c0f4'),2))
            painter.drawRect(cover.adjusted(1,1,-1,-1))
        lines = index.data(Qt.ItemDataRole.DisplayRole).splitlines()
        if lines:
            font = QFont('Microsoft YaHei UI')
            font.setPixelSize(12)
            font.setWeight(QFont.Weight.DemiBold)
            painter.setFont(font)
            fm = QFontMetrics(font)
            label = fm.elidedText(lines[-1], Qt.TextElideMode.ElideRight, cover.width()-22)
            tag = QRect(0,0,fm.horizontalAdvance(label)+18,21)
            tag.moveCenter(cover.center())
            tag.moveBottom(cover.bottom()+6)
            painter.fillRect(tag.translated(0,2), QColor(0,0,0,65))
            painter.fillRect(tag, QColor('#3d4450'))
            painter.setPen(QColor('#f4f6fa'))
            painter.drawText(tag, Qt.AlignmentFlag.AlignCenter, label)
        painter.restore()


class SteamCombo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#ffffff' if self.underMouse() else '#bbc6d3'), 1.5))
        x, y = self.width()-13, self.height()//2
        painter.drawLine(x-4, y-2, x, y+2)
        painter.drawLine(x, y+2, x+4, y-2)

class DownloadStatus(QPushButton):
    """Display measured progress without conflating verification with download."""
    def __init__(self):
        super().__init__('下载任务', objectName='downloadStatus')
        self.percent = None
        self.setMinimumHeight(32)
        self.setToolTip('查看下载任务')
        self.setMaximumWidth(760)

    def show_stats(self, stats):
        from transfer_stats import overview, speed_text
        idle = stats.get('idle') or not (stats['count'] or stats['active'] or stats['queued'])
        self.percent = None if idle else stats['percent']
        checks = stats.get('verifications', [])
        if checks:
            from task_progress import percentage
            self.percent = percentage(checks[0]) if len(checks) == stats['active'] == 1 else None
        self.setText('下载任务' if idle else overview(stats) + '   ·   ' + speed_text(stats['speed']))
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.percent is not None:
            painter = QPainter(self)
            track = self.rect().adjusted(8, self.height()-4, -8, -1)
            painter.fillRect(track, QColor('#0e1218'))
            track.setWidth(round(track.width()*max(0,min(100,self.percent))/100))
            painter.fillRect(track, QColor('#1a9fff'))
