STYLE='''
QWidget { color:#dce1e8; font-family:"Microsoft YaHei UI"; font-size:13px; }
QMainWindow,QDialog {background:#171d25;} QWidget#steamShell {background:#171d25;}
QFrame#sidebar,QFrame#librarySidebar {background:#292c33;border:0;}
QFrame#card,QFrame#panel {background:#2b3038;border:1px solid #353b45;border-radius:4px;}
QLabel#brand {font-size:19px;color:#edf5ff;font-weight:700;} QLabel#title {font-size:26px;font-weight:700;color:#f3f7fc;}
QLabel#videoTitle,QLabel#sectionTitle {font-size:16px;font-weight:600;color:#e5eff8;}
QLabel#muted,QLabel#sideMuted {color:#abb8c5;} QLabel#metrics {font-size:24px;color:#66c0f4;font-weight:700;}
QFrame#updateProgress {background:#282f39;border:1px solid #39424d;border-radius:5px;}
QFrame#updateProgress QLabel {color:#e0ebf5;}
QFrame#updateProgress QLabel#metrics {color:#66c0f4;}
QLabel#stateBadge {color:#85d5ee;background:#263e51;padding:6px;}
QPushButton {background:#3d4450;color:#eef1f5;border:1px solid #434b57;border-radius:2px;padding:5px 12px;min-height:18px;}
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus {border-color:#66c0f4;}
QPushButton:focus {border-color:#66c0f4;}
QPushButton:hover {background:#505b6a;color:white;} QPushButton:pressed {background:#24384a;}
QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #0876b9,stop:1 #245bd2);color:white;border-color:transparent;font-weight:600;}
QPushButton#primary:hover {background:#087ac0;border-color:#66c0f4;} QPushButton#primary:pressed {background:#075986;border-color:#075986;}
QPushButton#nav {background:transparent;border:0;font-size:21px;font-weight:600;}
QPushButton#sideButton {text-align:left;background:transparent;border:0;color:#b8bcbf;}
QPushButton:disabled {color:#9aa9b7;background:#25303b;border-color:#3a4652;}
QPushButton#primary:disabled {color:#9aa9b7;background:#25303b;border-color:#3a4652;}
QLineEdit,QPlainTextEdit,QTextEdit,QTextBrowser,QComboBox,QSpinBox,QDoubleSpinBox {background:#202329;color:#e3e7ec;placeholder-text-color:#a6b7c7;border:1px solid #3d434d;border-radius:3px;padding:6px;selection-background-color:#3e5068;}
QComboBox QAbstractItemView {background:#1c2e3e;color:#d1e4f4;selection-background-color:#345772;}
QTableWidget,QListWidget,QTreeView,QListView,QScrollArea {background:#202329;color:#d7dee8;border:0;alternate-background-color:#292e36;gridline-color:#34485b;}
QTableWidget::item:selected,QListWidget::item:selected {background:#3e5068;color:#effaff;}
QHeaderView::section {background:#292e36;color:#b9c5d1;padding:7px;border:0;border-bottom:1px solid #405368;}
QTableWidget QHeaderView {background:#292e36;} QTableCornerButton::section {background:#292e36;border:0;}
QTabBar::tab {background:#242932;color:#bac6d4;padding:10px 18px;} QTabBar::tab:selected {background:#3e5068;color:#e7f5ff;border-bottom:2px solid #1a9fff;}
QProgressBar {background:#10202d;border:0;border-radius:2px;color:#dfedf8;text-align:center;} QProgressBar::chunk {background:#086b9f;border-radius:2px;}
QMenu {background:#3d4450;border:1px solid #414855;} QMenu::item {padding:8px 25px;} QMenu::item:selected {background:#565f6d;}
QScrollBar:vertical {background:#20242b;width:11px;} QScrollBar::handle:vertical {background:#646e7c;min-height:25px;} QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QToolTip {background:#233a4c;color:#dfecf7;border:1px solid #53748c;}
QCheckBox {spacing:6px;} QSplitter::handle {background:#30485b;}
QWidget#settingsContent,QScrollArea#settingsScroll,QWidget#chrome {background:#171d25;}
QFrame#settingsSidebar {background:#292c33;border:0;}
QLabel#settingsBrand {color:#1a9fff;font-size:18px;font-weight:600;}
QLabel#dialogTitle {color:#f5f5f5;font-size:25px;font-weight:600;margin-bottom:12px;}
QListWidget#settingsNavigation {background:transparent;border:0;outline:0;font-size:14px;}
QListWidget#settingsNavigation::item {padding:12px 9px;border:0;}
QListWidget#settingsNavigation::item:selected {background:#3e5068;color:white;}
QListWidget#settingsNavigation::item:hover {background:#353b45;}
QComboBox#diskSelector {background:#2b3038;border:0;font-size:16px;font-weight:600;padding:12px;}
QLabel#shelfTitle {font-size:19px;font-weight:600;color:#dcdedf;}
QPushButton#nav:checked {color:#1a9fff;border-bottom:2px solid #1a9fff;}
QCheckBox::indicator {width:16px;height:16px;border:1px solid #59626e;border-radius:2px;background:#22262d;}
QCheckBox::indicator:checked {background:#1a9fff;border-color:#66c0f4;image:none;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent;}
QScrollBar:horizontal {background:#202329;height:9px;}
QScrollBar::handle:horizontal {background:#59616d;min-width:25px;}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0;}
QAbstractItemView::item {padding:6px;}
QListWidget#storageEntries {background:transparent;outline:0;}
QListWidget#storageEntries::item {padding:0;border:0;}
QFrame#storageRow {background:#20262e;border:0;}
QLabel#storageTitle {font-size:14px;font-weight:600;color:#f0f2f5;}
QLabel#storageSize {font-size:14px;font-weight:600;color:#f0f2f5;}
QLabel#storageSemantics {font-size:11px;color:#b0bac6;}
QFrame#storageRule {color:#343b45;background:#343b45;max-height:1px;border:0;}
QComboBox#diskSelector::drop-down {width:42px;border-left:1px solid #61768a;background:#35485c;}
QComboBox#diskSelector::drop-down:hover {background:#476783;}
QComboBox#diskSelector {min-height:32px;padding-right:46px;}

QPushButton#downloadStatus {background:transparent;color:#b6bfca;border:0;padding:0 8px;}
QPushButton#downloadStatus:hover,QPushButton#downloadStatus:focus {color:white;}
QPushButton#sideButton:hover,QPushButton#sideButton:focus {background:transparent;color:white;}
QMenu::separator {height:1px;background:#606771;margin:3px 8px;}
QMenu::item:disabled,QComboBox:disabled,QLineEdit:disabled {color:#a5adb8;}
QComboBox::drop-down {width:24px;border:0;background:transparent;}
QComboBox:hover {background:#303741;}
QComboBox QAbstractItemView {background:#343b45;color:#e4e8ed;selection-background-color:#505966;outline:0;}
QTabBar::tab:hover:!selected {background:#343c48;color:white;}
QScrollBar::handle:vertical:hover,QScrollBar::handle:horizontal:hover {background:#85909f;}
QToolTip {background:#303640;color:#f0f2f5;border:1px solid #515a67;padding:6px;}
QProgressBar::chunk {background:#168bd1;}
QLabel#emptyState {font-size:16px;color:#b7c2ce;}
QComboBox::down-arrow {image:none;}
QCheckBox:focus {color:#75ceff;}
QMessageBox,QInputDialog {background:#171d25;}
'''
