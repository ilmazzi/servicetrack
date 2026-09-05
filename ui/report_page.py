from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database import get_lista, list_liste, update_lista
from ui.lista_export import (
    build_lista_report,
    export_lista_excel,
    export_lista_pdf,
    print_lista,
)


class ReportPage(QWidget):
    def __init__(self):
        super().__init__()
        self.lista_id = None
        self.current_headers = []
        self.current_rows = []

        self.lista_filter = QComboBox()
        self.lista_filter.currentIndexChanged.connect(self.on_lista_changed)

        self.sort_date_input = QComboBox()
        self.sort_date_input.addItem("Data: recenti prima", "desc")
        self.sort_date_input.addItem("Data: meno recenti prima", "asc")
        self.sort_date_input.currentIndexChanged.connect(self.load_report)

        self.deduction_input = QDoubleSpinBox()
        self.deduction_input.setDecimals(2)
        self.deduction_input.setMaximum(999999)
        self.deduction_input.setPrefix("EUR ")
        self.deduction_input.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.deduction_input.editingFinished.connect(self.save_deduction)

        self.table = QTableWidget()
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        refresh_button = QPushButton("Aggiorna")
        refresh_button.setObjectName("SecondaryButton")
        refresh_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload)
        )
        refresh_button.clicked.connect(self.refresh)
        export_button = QPushButton("Esporta PDF")
        export_button.setObjectName("PrimaryButton")
        export_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton)
        )
        export_button.clicked.connect(self.export_pdf)
        export_excel_button = QPushButton("Esporta Excel")
        export_excel_button.setObjectName("SecondaryButton")
        export_excel_button.clicked.connect(self.export_excel)
        print_button = QPushButton("Stampa")
        print_button.setObjectName("SecondaryButton")
        print_button.clicked.connect(self.print_report)

        title = QLabel("Report")
        title.setObjectName("PageTitle")
        self.subtitle = QLabel("Scegli una lista salvata per stamparla o esportarla.")
        self.subtitle.setObjectName("PageSubtitle")

        filters = QGridLayout()
        filters.setHorizontalSpacing(12)
        filters.setVerticalSpacing(8)
        filters.setColumnStretch(1, 1)
        filters.setColumnStretch(3, 1)
        filters.addWidget(QLabel("Lista"), 0, 0)
        filters.addWidget(self.lista_filter, 0, 1, 1, 3)
        filters.addWidget(QLabel("Ordinamento"), 1, 0)
        filters.addWidget(self.sort_date_input, 1, 1)
        filters.addWidget(QLabel("Sottrai dal totale"), 1, 2)
        filters.addWidget(self.deduction_input, 1, 3)
        filters.addWidget(refresh_button, 2, 1)
        filters.addWidget(export_button, 2, 2)
        filters.addWidget(export_excel_button, 2, 3)
        filters.addWidget(print_button, 2, 4)

        filters_card = QFrame()
        filters_card.setObjectName("Card")
        filters_card_layout = QVBoxLayout(filters_card)
        filters_card_layout.setContentsMargins(14, 14, 14, 14)
        filters_card_layout.addLayout(filters)

        table_card = QFrame()
        table_card.setObjectName("Card")
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(0, 0, 0, 0)
        table_card_layout.addWidget(self.table)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(self.subtitle)
        layout.addWidget(filters_card)
        layout.addWidget(table_card, 1)
        self.setLayout(layout)
        self.refresh()

    def set_lista(self, lista_id):
        self.lista_id = lista_id
        self.refresh()

    def refresh(self):
        current_id = self.lista_id
        self.lista_filter.blockSignals(True)
        self.lista_filter.clear()
        self.lista_filter.addItem("Seleziona una lista", None)
        for lista in list_liste():
            label = f"{lista['azienda']} — {lista['nome']}"
            self.lista_filter.addItem(label, lista["id"])
        index = self.lista_filter.findData(current_id)
        if index >= 0:
            self.lista_filter.setCurrentIndex(index)
        self.lista_filter.blockSignals(False)
        self.load_report()

    def on_lista_changed(self):
        self.lista_id = self.lista_filter.currentData()
        self.load_report()

    def load_report(self):
        if self.lista_id is None:
            self.subtitle.setText("Scegli una lista salvata per stamparla o esportarla.")
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            self.deduction_input.blockSignals(True)
            self.deduction_input.setValue(0)
            self.deduction_input.blockSignals(False)
            return

        lista = get_lista(self.lista_id)
        if lista is None:
            self.lista_id = None
            self.refresh()
            return

        self.subtitle.setText(f"{lista['nome']} • {lista['azienda']}")
        self.deduction_input.blockSignals(True)
        self.deduction_input.setValue(float(lista["detrazione"] or 0))
        self.deduction_input.blockSignals(False)

        reverse = self.sort_date_input.currentData() == "desc"
        report = build_lista_report(self.lista_id, reverse=reverse)
        self.current_headers = report["headers"]
        self.current_rows = report["display_rows"]
        self.populate_table()

    def save_deduction(self):
        if self.lista_id is None:
            return
        update_lista(self.lista_id, detrazione=self.deduction_input.value())
        self.load_report()

    def populate_table(self):
        self.table.setColumnCount(len(self.current_headers))
        self.table.setHorizontalHeaderLabels(self.current_headers)
        self.table.setRowCount(len(self.current_rows))
        for row_index, row in enumerate(self.current_rows):
            is_summary = any(
                value in {"Totale", "Sottrazione", "Totale netto"} for value in row
            )
            for column_index, value in enumerate(row):
                item = QTableWidgetItem(value or "")
                if column_index >= 3 or value in {
                    "Totale",
                    "Sottrazione",
                    "Totale netto",
                }:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                if is_summary:
                    item.setBackground(QColor("#efe0aa"))
                    item.setForeground(QColor("#24312d"))
                    font = QFont()
                    font.setBold(True)
                    item.setFont(font)
                self.table.setItem(row_index, column_index, item)
        self.table.resizeColumnsToContents()

    def export_pdf(self):
        if self.lista_id:
            self.save_deduction()
            export_lista_pdf(self, self.lista_id)

    def export_excel(self):
        if self.lista_id:
            self.save_deduction()
            export_lista_excel(self, self.lista_id)

    def print_report(self):
        if self.lista_id:
            self.save_deduction()
            print_lista(self, self.lista_id)
