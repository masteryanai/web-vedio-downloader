"""Task browsing, filtering and ID-based actions, independent of download workers."""
from PySide6.QtCore import Qt, QTimer, QEvent, QSignalBlocker, QRect, QUrl
from PySide6.QtGui import QFontMetrics, QColor, QPixmap, QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QTabBar,
    QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,QProgressBar,
    QPushButton,QInputDialog,QMessageBox,QStyledItemDelegate,QWidget,QRadioButton,QDialogButtonBox,QStyle,QStyleOptionButton)
from pathlib import Path, PureWindowsPath
from transfer_stats import row_speed,speed_text
import download_tasks as tasks
from task_progress import percentage,detail as stage_detail

# Fixed application messages form the stable default width. Variable source logs
# (titles, extractor details, errors) use the same cell clipping and tooltip.
TABS=((1,'进行中'),(2,'已完成'),(0,'全部'),(3,'已取消'))
TASK_STATES={'queued':'排队中','paused':'已暂停','failed':'失败，待处理','completed':'已完成','cancelled':'已取消'}
STATUS_SHORTCUTS={'AGE：连接视频源，确认已下载进度。':'确认已下载进度'}
STATUS_TEXTS=tuple(TASK_STATES.values())+(
    '准备中','其他窗口运行或上次中断','准备媒体地址','重新解析媒体地址',
    '确认已下载进度','下载中','续传中','下载文件已就绪',
    '源站未提供可靠续传标识，重新下载当前文件','源文件变化或不支持续传，重新下载当前文件',
    '检查已下载的媒体信息','校验视频完整性','无损封装为 MP4','下载央视视频',
    '处理已下载的央视分片','下载音视频文件','合并或处理音视频文件','下载完成',
    '打包原图','处理图文画面','合成带配乐的视频',
    'AGE：启动浏览器并加载播放页。','AGE：播放器元数据不足，正在探测正片信息。',
    'AGE：媒体地址已失效，正在刷新一次。',
    '央视高清处理组件报告错误；将检查处理结果。',
    '正在获取央视原始高清流并进行专用媒体处理。','正在下载好看视频原始媒体文件。',
    '下载已完成，正在核对分辨率、时长并解码全片。','视频已通过完整性校验并保存。',
)


def group_of(task):
    return {'completed':2,'cancelled':3}.get(task['state'],1)


def matches(task,group,query):
    return (not group or group_of(task)==group) and query.strip().casefold() in ' '.join(
        str(task.get(key,'')) for key in ('title','site','output')).casefold()


def row_details(task):
    details=[task.get('site','')]
    height=task.get('format',{}).get('height')
    if isinstance(height,(int,float)) and height>0:details.append(f'{height:g}p')
    size=task.get('total_bytes')
    if isinstance(size,(int,float)) and size>0:
        details.append(f'{size/1024**3:.1f} GB' if size>=1024**3 else f'{size/1024**2:.1f} MB')
    output=task.get('output','')
    if output:details.append(PureWindowsPath(output).name or output)
    return '  ·  '.join(value for value in details if value)


class ElidingDelegate(QStyledItemDelegate):
    def initStyleOption(self,option,index):
        super().initStyleOption(option,index)
        option.textElideMode=Qt.TextElideMode.ElideRight

    def paint(self,painter,option,index):
        painter.save()
        painter.setClipRect(option.rect,Qt.ClipOperation.IntersectClip)
        super().paint(painter,option,index)
        painter.restore()


class DownloadRowDelegate(ElidingDelegate):
    """Wide Steam-style rows; the table model remains the action identity boundary."""
    def __init__(self,table,dialog):
        super().__init__(table);self.dialog=dialog;self.covers={}

    def editorEvent(self,event,model,option,index):
        if event.type()==QEvent.Type.MouseButtonRelease and event.button()==Qt.MouseButton.LeftButton and event.position().x()<option.rect.x()+34:
            checked=index.data(Qt.ItemDataRole.CheckStateRole)==Qt.CheckState.Checked.value
            return model.setData(index,Qt.CheckState.Unchecked.value if checked else Qt.CheckState.Checked.value,Qt.ItemDataRole.CheckStateRole)
        return super().editorEvent(event,model,option,index)

    def paint(self,painter,option,index):
        dialog=self.dialog
        task=dialog.visible.get(index.data(Qt.ItemDataRole.UserRole))
        if not task:return
        painter.save();painter.setClipRect(option.rect)
        rect=option.rect
        selected=bool(option.state & QStyle.StateFlag.State_Selected)
        painter.fillRect(rect,QColor('#3e4652' if selected else '#363e49' if option.state & QStyle.StateFlag.State_MouseOver else '#2b3038'))
        if dialog.current_group()==0 and (index.row()==0 or group_of(dialog.visible[dialog.table.item(index.row()-1,0).data(Qt.ItemDataRole.UserRole)])!=group_of(task)):
            painter.setPen(QColor('#c5d0dc'));painter.drawText(rect.adjusted(8,0,-8,0),Qt.AlignmentFlag.AlignTop,{1:'即将进行',2:'已完成',3:'已取消'}[group_of(task)])
            painter.setPen(QColor('#454b55'));painter.drawLine(rect.x()+110,rect.y()+12,rect.right()-8,rect.y()+12)
            rect=rect.adjusted(0,28,0,0)
        check=QStyleOptionButton();check.rect=QRect(rect.x()+8,rect.center().y()-9,18,18)
        check.state=QStyle.StateFlag.State_Enabled | (QStyle.StateFlag.State_On if index.data(Qt.ItemDataRole.CheckStateRole)==Qt.CheckState.Checked.value else QStyle.StateFlag.State_Off)
        self.parent().style().drawControl(QStyle.ControlElement.CE_CheckBox,check,painter,self.parent())
        left=rect.x()+40;width=max(0,rect.right()-left-18)
        font=option.font;font.setPointSize(11);painter.setFont(font);painter.setPen(QColor('#f1f3f5'))
        painter.drawText(QRect(left,rect.y()+16,width,25),Qt.AlignmentFlag.AlignVCenter,painter.fontMetrics().elidedText(index.data(),Qt.TextElideMode.ElideRight,width))
        font.setPointSize(9);painter.setFont(font);painter.setPen(QColor('#a5b4c4'))
        state=dialog.table.item(index.row(),3).text();speed=dialog.table.item(index.row(),5).text()
        percent=percentage(task);completed=task['state']=='completed'
        label=((state+' · ' if task['state'] not in ('running','completed') or state=='其他窗口运行或上次中断' else '')+stage_detail(task) if task.get('verification') or task.get('phase')=='verify' else state)+('  ·  '+speed if task['state']=='running' and task.get('phase')!='verify' and speed != '—' else '')
        if isinstance(percent,(int,float)):label+=f'  ·  {percent:.1f}%'
        painter.setPen(QColor('#8fce61' if completed else '#ff9c8f' if task['state']=='failed' else '#66c0f4'))
        painter.drawText(QRect(left,rect.y()+43,width,18),Qt.AlignmentFlag.AlignVCenter,painter.fontMetrics().elidedText(label,Qt.TextElideMode.ElideRight,width))
        if task['state'] not in tasks.TERMINAL:
            progress=QRect(left,rect.y()+68,width,3);painter.fillRect(progress,QColor('#1b2028'))
            painter.fillRect(QRect(progress.x(),progress.y(),int(progress.width()*max(0,min(100,percent or 0))/100),3),QColor('#1a9fff'))
        painter.restore()


class RowBackgroundDelegate(QStyledItemDelegate):
    def paint(self,painter,option,index):
        painter.fillRect(option.rect,QColor('#3e4652' if option.state & QStyle.StateFlag.State_Selected else '#2b3038'))


class DeleteDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWindowTitle('删除历史记录');self.resize(480,230)
        layout=QVBoxLayout(self)
        description=QLabel('请选择删除范围。两种方式均保留已下载完成的 MP4／ZIP 文件。')
        description.setWordWrap(True);layout.addWidget(description)
        self.record_only=QRadioButton('仅删除记录');self.record_only.setChecked(True);layout.addWidget(self.record_only)
        self.with_cache=QRadioButton('删除记录及该任务的临时缓存');layout.addWidget(self.with_cache)
        note=QLabel('已取消任务通常已清理缓存。缓存清理失败时会保留记录，便于重试。')
        note.setWordWrap(True);layout.addWidget(note)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText('确认删除')
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('取消')
        buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);layout.addWidget(buttons)


class TaskDialog(QDialog):
    def __init__(self,queue,resume,parent=None,cover_provider=None):
        super().__init__(parent)
        self.queue=queue;self.resume_task=resume;self.all_rows=[];self.visible={};self.cover_provider=cover_provider
        self.fit_pending=False;self.closing=False;self.checked_ids=set();self.status_default_width=None
        self.setWindowTitle('下载任务');self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout=QVBoxLayout(self)
        self.summary=QLabel();self.summary.setWordWrap(True);layout.addWidget(self.summary)
        self.tabs=QTabBar();self.tabs.setExpanding(False);self.tabs.setAutoFillBackground(False)
        self.tabs.setStyleSheet('QTabBar{background:transparent;}')
        for group,name in TABS:
            index=self.tabs.addTab(name);self.tabs.setTabData(index,group)
        layout.addWidget(self.tabs)
        self.search=QLineEdit();self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText('搜索作品名、网站或保存路径（当前分组）');layout.addWidget(self.search)
        self.group_heading=QLabel();self.group_heading.setStyleSheet('color:#d7e1eb;font-size:18px;padding:14px 4px 6px;border-bottom:1px solid #454b55;');layout.addWidget(self.group_heading)
        self.table=QTableWidget(0,7);table=self.table
        table.setHorizontalHeaderLabels(['作品','进度','网站','状态','保存位置','下载速度'])
        table.horizontalHeader().moveSection(5,2)
        table.horizontalHeaderItem(4).setTextAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        table.horizontalHeader().setStretchLastSection(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.setWordWrap(False);table.setTextElideMode(Qt.TextElideMode.ElideNone)
        table.setItemDelegateForColumn(0,DownloadRowDelegate(table,self))
        table.setItemDelegateForColumn(3,ElidingDelegate(table))
        table.setItemDelegateForColumn(5,ElidingDelegate(table))
        table.setItemDelegateForColumn(6,RowBackgroundDelegate(table))
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        table.setMouseTracking(True)
        table.verticalHeader().setDefaultSectionSize(108)
        table.verticalHeader().hide();table.horizontalHeader().hide();table.setShowGrid(False)
        for column in (1,2,3,4,5):table.setColumnHidden(column,True)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.setStyleSheet('QTableWidget{background:#2b3038;border:0;} QTableWidget::item{border:0;} QTableWidget::item:selected{background:#3e4652;}')
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.viewport().installEventFilter(self);table.installEventFilter(self);layout.addWidget(table)
        self.empty_label=QLabel(objectName='emptyState')
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty_label,1)
        selection=QHBoxLayout()
        self.select_all=QPushButton('全选');self.select_none=QPushButton('全不选');self.check_count=QLabel()
        self.select_all.clicked.connect(lambda:self.set_checks(True))
        self.select_none.clicked.connect(lambda:self.set_checks(False))
        selection.addWidget(self.select_all);selection.addWidget(self.select_none);selection.addWidget(self.check_count);selection.addStretch()
        layout.addLayout(selection)
        self.batch_result=QLabel();self.batch_result.setWordWrap(True);layout.addWidget(self.batch_result)
        controls=QHBoxLayout();self.buttons={}
        for key,text,action in (('pause','暂停所选任务',self.pause),('resume','继续所选任务',self.resume),
                                ('cancel','取消所选下载',self.cancel),('delete','删除所选记录…',self.delete),('clear','清除下载记录',self.delete)):
            button=QPushButton(text);button.clicked.connect(action);controls.addWidget(button);self.buttons[key]=button
        layout.addLayout(controls)
        footer=QHBoxLayout();footer.addStretch();self.total_speed=QLabel();footer.addWidget(self.total_speed);layout.addLayout(footer)
        table.itemSelectionChanged.connect(self.update_actions)
        table.itemChanged.connect(self.check_changed)
        self.tabs.currentChanged.connect(lambda _:self.filter_changed())
        self.search.textChanged.connect(lambda _:self.filter_changed())
        self.timer=QTimer(self);self.timer.setInterval(500);self.timer.timeout.connect(self.refresh)
        self.timer.start();self.resize(1100,520);self.refresh()

    def hideEvent(self,event):
        self.timer.stop();super().hideEvent(event)

    def showEvent(self,event):
        if not self.closing:self.timer.start();self.refresh()
        super().showEvent(event)

    def eventFilter(self,watched,event):
        if watched==self.table.viewport() and event.type()==QEvent.Type.Resize:
            self.schedule_fit()
        if watched==self.table and event.type() in (QEvent.Type.FontChange,QEvent.Type.StyleChange,QEvent.Type.DevicePixelRatioChange):
            self.schedule_fit()
        return super().eventFilter(watched,event)

    def schedule_fit(self):
        if not self.closing and not self.fit_pending:
            self.fit_pending=True;QTimer.singleShot(0,self.fit_columns)

    def fit_columns(self):
        self.fit_pending=False
        if self.closing:return
        width=self.table.viewport().width()
        actions=140 if width>=650 else 108
        self.table.setColumnWidth(6,actions)
        self.table.setColumnWidth(0,max(1,width-actions))

    def current_group(self):return self.tabs.tabData(self.tabs.currentIndex())

    def selected(self):
        if not self.table.selectionModel().hasSelection():return None
        item=self.table.item(self.table.currentRow(),0)
        return self.visible.get(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def refresh(self):
        if self.closing:return
        self.all_rows=self.queue.rows();self.render()

    def render(self,reset_scroll=False):
        selected=self.selected();selected_id=selected['id'] if selected else None
        counts=[len(self.all_rows)]+[sum(group_of(row)==group for row in self.all_rows) for group in (1,2,3)]
        for i,(group,name) in enumerate(TABS):self.tabs.setTabText(i,f'{name} ({counts[group]})')
        group=self.current_group();query=self.search.text()
        rows=sorted([row for row in self.all_rows if matches(row,group,query)],key=group_of)
        names={1:'即将进行',2:'已完成',3:'已取消',0:'全部下载'}
        self.group_heading.setText(f'{names[group]}  ({len(rows)})')
        self.empty_label.setText('没有匹配的下载任务' if query else '当前分组暂无任务' if self.all_rows else '暂无下载任务')
        self.empty_label.setVisible(not rows)
        self.table.setVisible(bool(rows))
        old_ids=list(self.visible);ids=[row['id'] for row in rows]
        self.checked_ids.intersection_update(ids)
        scroll=0 if reset_scroll else self.table.horizontalScrollBar().value()
        vertical=0 if reset_scroll else self.table.verticalScrollBar().value()
        with QSignalBlocker(self.table):
            if ids!=old_ids:
                self.table.setRowCount(0);self.table.setRowCount(len(rows))
            self.visible={row['id']:row for row in rows}
            for i,task in enumerate(rows):
                section=group==0 and (i==0 or group_of(rows[i-1])!=group_of(task))
                self.table.setRowHeight(i,110 if section else 82)
                state=TASK_STATES.get(task['state'],task.get('stage') or '准备中')
                if task['state']=='failed' and str(task.get('stage')).startswith('AGE：'):
                    state=task['stage']
                if task['state']=='running' and task['id'] not in self.queue.active:state='其他窗口运行或上次中断'
                for j,value in ((0,task['title']),(2,task['site']),(3,state),(4,task['output']),(5,speed_text(row_speed(self.queue,task)))):
                    item=self.table.item(i,j)
                    if item is None:item=QTableWidgetItem();self.table.setItem(i,j,item)
                    display=STATUS_SHORTCUTS.get(value,value) if j==3 else value
                    item.setText(display.replace('\r',' ').replace('\n',' ') if j in (0,3) else display)
                    item.setToolTip(value)
                    if j==0:
                        item.setToolTip(f"{task['title']}\n{task.get('site','')} · {state}\n{task.get('url','')}\n{task.get('output','')}")
                        item.setData(Qt.ItemDataRole.AccessibleTextRole,task['title'])
                        value=percentage(task)
                        item.setData(Qt.ItemDataRole.AccessibleDescriptionRole,f'{row_details(task)}，{state}，'+(f'{value:.1f}%' if value is not None else '进度未知'))
                        item.setData(Qt.ItemDataRole.UserRole,task['id'])
                        item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
                        item.setCheckState(Qt.CheckState.Checked if task['id'] in self.checked_ids else Qt.CheckState.Unchecked)
                cell=self.table.cellWidget(i,1)
                if cell is None:
                    cell=QWidget();box=QVBoxLayout(cell);box.setContentsMargins(3,0,3,0)
                    bar=QProgressBar(cell);bar.setFixedHeight(20);bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    box.addWidget(bar,0,Qt.AlignmentFlag.AlignVCenter)
                    self.table.setCellWidget(i,1,cell)
                else:bar=cell.findChild(QProgressBar)
                percent=percentage(task);bar.setRange(0,100 if percent is not None else 0);bar.setValue(int(percent or 0))
                bar.setFormat(f'{percent:.1f}%' if isinstance(percent,(int,float)) else '总量未知')
                bar.setTextVisible(True)
                action=self.table.cellWidget(i,6)
                if action is None:
                    self.table.setItem(i,6,QTableWidgetItem())
                    action=QWidget();action.setAutoFillBackground(False);action.setStyleSheet('QWidget{background:transparent;}')
                    box=QVBoxLayout(action);box.setContentsMargins(8,20,12,20)
                    button=QPushButton();box.addWidget(button);self.table.setCellWidget(i,6,action)
                else:button=action.findChild(QPushButton)
                if getattr(button,'task_connected',False):button.clicked.disconnect()
                button.task_connected=True
                task_id=task['id'];completed=task['state']=='completed'
                if task['state']=='failed' and task.get('age_routes'):
                    button.setText('重试 / 换线')
                    button.setEnabled(self.eligible(task,'resume'))
                    button.clicked.connect(lambda checked=False,key=task_id:self.retry_age(key))
                    button.setStyleSheet('QPushButton{background:#315574;color:white;border:0;padding:6px;} QPushButton:hover{background:#4175a1;}')
                elif completed:
                    button.setText('打开目录');button.setEnabled(bool(task.get('result',{}).get('path')))
                    button.clicked.connect(lambda checked=False,key=task_id:self.open_result(key))
                    button.setStyleSheet('QPushButton{background:#388620;color:white;border:0;padding:10px;} QPushButton:hover{background:#337a1e;}')
                else:
                    active=self.eligible(task,'pause');button.setText('暂停校验' if active and task.get('verification') else 'Ⅱ  暂停' if active else '继续校验' if task.get('verification') else '↓  继续')
                    button.setEnabled(self.eligible(task,'pause' if active else 'resume'))
                    button.clicked.connect(lambda checked=False,key=task_id,kind='pause' if active else 'resume':self.apply_batch(kind,[key],0))
                    button.setStyleSheet('QPushButton{background:#414a56;color:#dce7f1;border:0;padding:10px;} QPushButton:hover{background:#556474;}')
            self.table.clearSelection();self.table.setCurrentCell(-1,-1)
            if selected_id in self.visible:self.table.selectRow(ids.index(selected_id))
        self.table.horizontalScrollBar().setValue(scroll);self.table.verticalScrollBar().setValue(vertical)
        self.summary.setText(f'运行 {len(self.queue.active)} / 并行上限 {self.queue.limit} · 排队 {len(self.queue.waiting)} · 当前显示 {len(rows)} / {counts[group]} 条；关闭此窗口不影响下载。')
        rate=self.queue.statistics()['speed'] if hasattr(self.queue,'statistics') else 0
        self.total_speed.setText('整体下载速度：'+speed_text(rate))
        self.update_actions()
        if ids!=old_ids or not old_ids:self.schedule_fit()

    def open_result(self,task_id):
        row=self.visible.get(task_id)
        path=(row or {}).get('result',{}).get('path')
        # Playback belongs to the season's player/confirmation flow. The task
        # shortcut reveals the result without silently launching another player.
        if path:QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).resolve().parent)))

    def filter_changed(self):
        self.checked_ids.clear();self.render(reset_scroll=True)

    def check_changed(self,item):
        if item.column()!=0:return
        task_id=item.data(Qt.ItemDataRole.UserRole)
        if item.checkState()==Qt.CheckState.Checked:self.checked_ids.add(task_id)
        else:self.checked_ids.discard(task_id)
        self.update_actions()

    def set_checks(self,checked):
        self.checked_ids=set(self.visible) if checked else set()
        self.render()

    def checked(self):
        return [row for key,row in self.visible.items() if key in self.checked_ids]

    def retry_age(self, task_id):
        task = self.visible.get(task_id)
        if not task or not self.eligible(task, 'resume'):
            return
        options = {f'线路 {line}':line for line in task.get('age_routes', [])}
        original = '原线路'
        choice, ok = QInputDialog.getItem(self, '重试当前选集', '选择线路（仅当前任务，其他线路尚未验证）',
                                          [original, *options], 0, False)
        if not ok:
            return
        if choice == original:
            self.apply_batch('resume', [task_id], 0)
            return
        try:
            if not self.queue.enqueue(task_id, [], age_line=options[choice]):
                raise ValueError('任务状态已改变，请刷新后重试。')
        except Exception as error:
            QMessageBox.warning(self, '无法切换线路', str(error))

    def eligible(self,task,action):
        task_id=task['id'];terminal=task['state'] in tasks.TERMINAL
        busy=task_id in self.queue.active or any(row[0]==task_id for row in self.queue.waiting)
        return {'pause':not terminal and busy,'resume':not terminal and not busy,
                'cancel':not terminal,'delete':terminal and not busy}[action]

    def update_actions(self):
        rows=self.checked();group=self.current_group()
        self.check_count.setText(f'已勾选 {len(rows)} 条（仅当前列表）')
        self.select_all.setEnabled(bool(self.visible));self.select_none.setEnabled(bool(rows))
        for action in ('pause','resume','cancel','delete'):
            self.buttons[action].setEnabled(any(self.eligible(row,action) for row in rows))
        self.buttons['delete'].setVisible(group==3 or (group==0 and bool(rows) and all(row['state'] in tasks.TERMINAL for row in rows)))
        self.buttons['clear'].setVisible(group==2)
        self.buttons['clear'].setEnabled(bool(rows) and any(self.eligible(row,'delete') for row in rows))

    def targets(self,action):
        rows=self.checked()
        return [row['id'] for row in rows if self.eligible(row,action)],sum(not self.eligible(row,action) for row in rows)

    def apply_batch(self,action,ids,skipped,clean_cache=False):
        submitted=failed=0;errors=[]
        for task_id in ids:
            try:
                # Recheck state, but never add a task to the captured target IDs.
                row=tasks.load_record(task_id)
                if not self.eligible(row,action):skipped+=1;continue
                if action=='resume':result=self.resume_task(task_id)
                elif action=='delete':result=self.queue.delete_record(task_id,clean_cache=clean_cache)
                else:result=getattr(self.queue,'discard' if action=='cancel' else action)(task_id)
                if result is False:
                    if action=='cancel':failed+=1
                    else:skipped+=1
                else:submitted+=1
            except Exception as error:
                failed+=1;errors.append(str(error))
        self.batch_result.setText(f'已提交 {submitted} 条，跳过 {skipped} 条，失败 {failed} 条。'+('；'.join(errors[:3]) if errors else '最终处理状态见任务列表。'))
        self.refresh()

    def pause(self):
        ids,skipped=self.targets('pause');self.apply_batch('pause',ids,skipped)

    def resume(self):
        ids,skipped=self.targets('resume');self.apply_batch('resume',ids,skipped)

    def cancel(self):
        ids,skipped=self.targets('cancel')
        if not ids:return
        if QMessageBox.question(self,'取消下载',f'停止勾选的 {len(ids)} 条任务并清理缓存？另跳过 {skipped} 条。取消记录会保留，已完成的文件不会删除。')==QMessageBox.StandardButton.Yes:
            self.apply_batch('cancel',ids,skipped)

    def delete(self):
        ids,skipped=self.targets('delete')
        if not ids:return
        choice=DeleteDialog(self)
        choice.setWindowTitle(f'删除 {len(ids)} 条历史记录（跳过 {skipped} 条）')
        if choice.exec()==QDialog.DialogCode.Accepted:
            self.apply_batch('delete',ids,skipped,choice.with_cache.isChecked())
        choice.deleteLater()

    def closeEvent(self,event):
        self.closing=True;self.timer.stop();super().closeEvent(event)
