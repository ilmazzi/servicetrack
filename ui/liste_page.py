from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStyle,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database import add_lista, delete_lista, list_aziende, list_liste
from ui.filter_utils import refill_aziende_filter, refill_editable_combo
from ui.lista_export import export_lista_excel, export_lista_pdf, print_lista


class NuovaListaDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuova lista interventi")
        self.setMinimumWidth(420)

        self.azienda_input = QComboBox()
        self.azienda_input.setEditable(True)
        refill_editable_combo(self.azienda_input, list_aziende())

        self.nome_input = QLineEdit()
        self.nome_input.setText(f"Lista {QDate.currentDate().toString('dd/MM/yyyy')}")

        form = QFormLayout()
        form.addRow("Azienda", self.azienda_input)
        form.addRow("Nome lista", self.nome_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return (
            self.azienda_input.currentText().strip(),
            self.nome_input.text().strip(),
        )


class ListePage(QWidget):
    def __init__(self):
        super().__init__()
        self.open_lista_callback = None

        title = QLabel("Liste interventi")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Ogni lista appartiene a un'azienda. Aprila per modificarla, stamparla o eliminarla."
        )
        subtitle.setObjectName("PageSubtitle")

        self.azienda_filter = QComboBox()
        self.azienda_filter.addItem("Tutte le aziende", None)
        self.azienda_filter.currentIndexChanged.connect(self.load_liste)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            [
                "Azienda",
                "Nome lista",
                "Periodo",
                "Interventi",
                "Totale",
                "Totale netto",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemDoubleClicked.connect(self.open_selected_lista)

        new_button = QPushButton("Nuova lista")
        new_button.setObjectName("PrimaryButton")
        new_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogNewFolder)
        )
        new_button.clicked.connect(self.create_lista)

        open_button = QPushButton("Apri")
        open_button.setObjectName("SecondaryButton")
        open_button.clicked.connect(self.open_selected_lista)

        print_button = QPushButton("Stampa")
        print_button.setObjectName("SecondaryButton")
        print_button.clicked.connect(self.print_selected_lista)

        pdf_button = QPushButton("Esporta PDF")
        pdf_button.setObjectName("SecondaryButton")
        pdf_button.clicked.connect(self.export_selected_pdf)

        excel_button = QPushButton("Esporta Excel")
        excel_button.setObjectName("SecondaryButton")
        excel_button.clicked.connect(self.export_selected_excel)

        delete_button = QPushButton("Elimina")
        delete_button.setObjectName("DangerButton")
        delete_button.clicked.connect(self.delete_selected_lista)

        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel("Azienda"))
        toolbar.addWidget(self.azienda_filter)
        toolbar.addStretch()
        toolbar.addWidget(new_button)
        toolbar.addWidget(open_button)
        toolbar.addWidget(print_button)
        toolbar.addWidget(pdf_button)
        toolbar.addWidget(excel_button)
        toolbar.addWidget(delete_button)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)
        card_layout.addLayout(toolbar)
        card_layout.addWidget(self.table)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(card, 1)
        self.setLayout(layout)
        self.refresh()

    def set_open_lista_callback(self, callback):
        self.open_lista_callback = callback

    def refresh(self):
        refill_aziende_filter(self.azienda_filter)
        self.load_liste()

    def load_liste(self):
        liste = list_liste(self.azienda_filter.currentData())
        self.table.setRowCount(len(liste))
        for row_index, lista in enumerate(liste):
            data_da = lista["data_da"] or "-"
            data_a = lista["data_a"] or "-"
            periodo = data_da if data_da == data_a else f"{data_da} / {data_a}"
            totale = float(lista["totale"] or 0)
            netto = round(totale - float(lista["detrazione"] or 0), 2)
            values = [
                lista["azienda"],
                lista["nome"],
                periodo,
                str(lista["interventi"]),
                f"EUR {totale:.2f}",
                f"EUR {netto:.2f}",
            ]
            for column_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column_index == 0:
                    item.setData(Qt.UserRole, lista["id"])
                self.table.setItem(row_index, column_index, item)

    def selected_lista_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.UserRole) if item else None

    def require_selection(self):
        lista_id = self.selected_lista_id()
        if lista_id is None:
            QMessageBox.information(
                self,
                "Nessuna selezione",
                "Seleziona una lista.",
            )
        return lista_id

    def create_lista(self):
        dialog = NuovaListaDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        azienda, nome = dialog.values()
        if not azienda:
            QMessageBox.warning(self, "Azienda mancante", "Inserisci l'azienda.")
            return
        lista_id = add_lista(azienda, nome)
        self.refresh()
        if self.open_lista_callback:
            self.open_lista_callback(lista_id)

    def open_selected_lista(self):
        lista_id = self.require_selection()
        if lista_id is None or self.open_lista_callback is None:
            return
        self.open_lista_callback(lista_id)

    def print_selected_lista(self):
        lista_id = self.require_selection()
        if lista_id is not None:
            print_lista(self, lista_id)

    def export_selected_pdf(self):
        lista_id = self.require_selection()
        if lista_id is not None:
            export_lista_pdf(self, lista_id)

    def export_selected_excel(self):
        lista_id = self.require_selection()
        if lista_id is not None:
            export_lista_excel(self, lista_id)

    def delete_selected_lista(self):
        lista_id = self.require_selection()
        if lista_id is None:
            return
        confirm = QMessageBox.question(
            self,
            "Elimina lista",
            "Vuoi eliminare la lista selezionata e tutti i suoi interventi?",
        )
        if confirm == QMessageBox.StandardButton.Yes:
            delete_lista(lista_id)
            self.refresh()
