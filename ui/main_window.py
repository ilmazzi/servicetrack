from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from ui.aziende_page import AziendePage
from ui.clienti_page import ClientiPage
from ui.dashboard_page import DashboardPage
from ui.interventi_page import InterventiPage
from ui.liste_page import ListePage
from ui.report_page import ReportPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Service Track")
        self.resize(1440, 820)
        self.setStyleSheet(APP_STYLE)

        self.pages = QStackedWidget()
        self.pages.setObjectName("Pages")

        self.liste_page = ListePage()
        self.interventi_page = InterventiPage()
        self.report_page = ReportPage()
        self.page_widgets = [
            DashboardPage(),
            AziendePage(),
            ClientiPage(),
            self.liste_page,
            self.interventi_page,
            self.report_page,
        ]
        for page in self.page_widgets:
            self.pages.addWidget(page)

        self.liste_page.set_open_lista_callback(self.open_lista)
        self.interventi_page.set_callbacks(
            lambda: self.switch_page(3),
            self.create_lista_from_interventi,
        )

        self.nav_buttons = []
        sidebar = self.create_sidebar()

        content = QFrame()
        content.setObjectName("ContentPanel")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(18, 16, 18, 18)
        content_layout.addWidget(self.pages)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(12)
        root_layout.addWidget(sidebar)
        root_layout.addWidget(content, 1)

        self.setCentralWidget(root)
        self.switch_page(0)

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(190)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 16, 14, 16)
        layout.setSpacing(6)

        brand = QLabel("Service\nTrack")
        brand.setObjectName("BrandTitle")
        brand_subtitle = QLabel("Controllo aziende, clienti e spese")
        brand_subtitle.setObjectName("BrandSubtitle")

        layout.addWidget(brand)
        layout.addWidget(brand_subtitle)
        layout.addSpacing(14)

        items = [
            ("Dashboard", QStyle.StandardPixmap.SP_ComputerIcon),
            ("Aziende", QStyle.StandardPixmap.SP_DirIcon),
            ("Clienti", QStyle.StandardPixmap.SP_DirHomeIcon),
            ("Liste", QStyle.StandardPixmap.SP_FileDialogListView),
            ("Interventi", QStyle.StandardPixmap.SP_FileIcon),
            ("Report", QStyle.StandardPixmap.SP_FileDialogDetailedView),
        ]

        for index, (label, icon) in enumerate(items):
            button = QPushButton(label)
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setIcon(self.style().standardIcon(icon))
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.clicked.connect(lambda checked=False, i=index: self.switch_page(i))
            self.nav_buttons.append(button)
            layout.addWidget(button)

        layout.addStretch()

        footer = QLabel("SQLite locale")
        footer.setObjectName("SidebarFooter")
        layout.addWidget(footer)

        return sidebar

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)
        for button_index, button in enumerate(self.nav_buttons):
            button.setChecked(button_index == index)
        self.refresh_current_page(index)

    def refresh_current_page(self, index):
        widget = self.pages.widget(index)
        if hasattr(widget, "refresh"):
            widget.refresh()

    def open_lista(self, lista_id):
        self.interventi_page.set_lista(lista_id)
        self.report_page.set_lista(lista_id)
        self.switch_page(4)

    def create_lista_from_interventi(self):
        self.switch_page(3)
        self.liste_page.create_lista()


APP_STYLE = """
QMainWindow {
    background: #eef1ee;
}

QWidget {
    background: transparent;
    color: #202725;
    font-family: Segoe UI, Arial, sans-serif;
    font-size: 12px;
}

QLabel {
    color: #202725;
}

QLabel#PageTitle {
    color: #17463b;
    font-size: 22px;
    font-weight: 800;
}

QLabel#PageSubtitle {
    color: #6b7771;
    font-size: 12px;
}

QLabel#AmountLabel {
    color: #202725;
    font-size: 12px;
    font-weight: 800;
}

QFrame#Card {
    background: #ffffff;
    border: 1px solid #dde5de;
    border-radius: 14px;
}

QFrame#Sidebar {
    background: #163d35;
    border-radius: 24px;
}

QLabel#BrandTitle {
    color: #ffffff;
    font-size: 19px;
    font-weight: 900;
    line-height: 120%;
}

QLabel#BrandSubtitle,
QLabel#SidebarFooter {
    color: #b9ccc5;
    font-size: 12px;
}

QFrame#ContentPanel {
    background: #fbfaf7;
    border: 1px solid #dde3dd;
    border-radius: 18px;
}

QStackedWidget#Pages {
    background: transparent;
}

QPushButton#NavButton {
    background: transparent;
    color: #dce9e4;
    border: none;
    border-radius: 10px;
    padding: 9px 11px;
    text-align: left;
    font-size: 12px;
    font-weight: 700;
}

QPushButton#NavButton:hover {
    background: #22574c;
    color: #ffffff;
}

QPushButton#NavButton:checked {
    background: #f3c969;
    color: #17231f;
}

QLineEdit,
QComboBox,
QDateEdit,
QDoubleSpinBox {
    background: #ffffff;
    color: #202725;
    border: 1px solid #d5ddd6;
    border-radius: 8px;
    padding: 5px 8px;
    min-height: 24px;
    max-height: 28px;
    selection-background-color: #1f5a4d;
}

QComboBox QAbstractItemView {
    background: #ffffff;
    color: #202725;
    border: 1px solid #d5ddd6;
    selection-background-color: #d9ebe4;
    selection-color: #173d35;
}

QLineEdit:focus,
QComboBox:focus,
QDateEdit:focus,
QDoubleSpinBox:focus {
    border: 1px solid #1f5a4d;
}

QPushButton {
    background: #1f5a4d;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 7px 12px;
    font-weight: 700;
    min-height: 26px;
}

QPushButton:hover {
    background: #276b5d;
}

QPushButton:pressed {
    background: #174338;
}

QPushButton#SecondaryButton {
    background: #eef4f1;
    color: #1f5a4d;
    border: 1px solid #c9d9d2;
}

QPushButton#SecondaryButton:hover {
    background: #e2eee9;
}

QPushButton#DangerButton {
    background: #8f3f32;
    color: white;
}

QPushButton#DangerButton:hover {
    background: #a6493b;
}

QCheckBox {
    spacing: 8px;
    color: #3c4844;
}

QDialog,
QMessageBox,
QFileDialog {
    background: #fbfaf7;
    color: #202725;
}

QMessageBox QLabel,
QFileDialog QLabel {
    color: #202725;
}

QToolTip {
    background: #ffffff;
    color: #202725;
    border: 1px solid #cfd9d1;
    padding: 6px;
}

QMenu {
    background: #ffffff;
    color: #202725;
    border: 1px solid #d5ddd6;
}

QMenu::item {
    padding: 6px 18px;
}

QMenu::item:selected {
    background: #d9ebe4;
    color: #173d35;
}

QCalendarWidget {
    background: #ffffff;
    color: #202725;
}

QCalendarWidget QWidget {
    background: #ffffff;
    color: #202725;
}

QCalendarWidget QToolButton {
    background: #ffffff;
    color: #173d35;
    border: 1px solid #d5ddd6;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
}

QCalendarWidget QToolButton:hover {
    background: #eef7f1;
}

QCalendarWidget QMenu {
    background: #ffffff;
    color: #202725;
}

QCalendarWidget QSpinBox {
    background: #ffffff;
    color: #202725;
    border: 1px solid #d5ddd6;
    border-radius: 6px;
    padding: 3px 6px;
}

QCalendarWidget QAbstractItemView {
    background: #ffffff;
    color: #202725;
    selection-background-color: #1f5a4d;
    selection-color: #ffffff;
    alternate-background-color: #f6f8f6;
}

QTableWidget {
    background: #ffffff;
    alternate-background-color: #f6f8f6;
    color: #202725;
    gridline-color: #e3e8e3;
    border: 1px solid #dce4dd;
    border-radius: 16px;
}

QTableWidget::item {
    padding: 5px;
}

QTableWidget::item:selected {
    background: #d9ebe4;
    color: #173d35;
}

QTableWidget::item:hover {
    background: #eef7f1;
}

QListWidget#ClientList {
    background: #ffffff;
    border: 1px solid #dce4dd;
    border-radius: 14px;
    padding: 8px;
    outline: none;
}

QListWidget#ClientList::item {
    color: #202725;
    border-radius: 10px;
    padding: 9px 10px;
    margin: 2px;
}

QListWidget#ClientList::item:hover {
    background: #f3f7f4;
}

QListWidget#ClientList::item:selected {
    background: #d9ebe4;
    color: #173d35;
}

QTableCornerButton::section {
    background: #173d35;
    border: 1px solid #173d35;
    color: white;
}

QHeaderView::section {
    background: #173d35;
    color: #ffffff;
    border: 1px solid #173d35;
    padding: 7px;
    font-weight: 700;
}

QScrollBar:vertical {
    background: #edf1ed;
    width: 12px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #b8c5bc;
    border-radius: 6px;
    min-height: 28px;
}

QScrollBar:horizontal {
    background: #edf1ed;
    height: 12px;
    margin: 0;
}

QScrollBar::handle:horizontal {
    background: #b8c5bc;
    border-radius: 6px;
    min-width: 28px;
}
"""
