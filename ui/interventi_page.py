from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from database import (
    add_intervento,
    delete_intervento,
    get_intervento,
    get_lista,
    list_aziende,
    list_clienti,
    list_interventi,
    update_intervento,
    update_lista,
)
from ui.filter_utils import refill_editable_combo
from ui.lista_export import export_lista_excel, export_lista_pdf, print_lista


class InterventiPage(QWidget):
    def __init__(self):
        super().__init__()
        self.editing_intervento_id = None
        self.lista_id = None
        self.open_liste_callback = None
        self.new_lista_callback = None

        self.title = QLabel("Interventi")
        self.title.setObjectName("PageTitle")
        self.subtitle = QLabel("Apri una lista per aggiungere o modificare gli interventi.")
        self.subtitle.setObjectName("PageSubtitle")

        self.pages = QStackedWidget()
        self.pages.addWidget(self._create_empty_state())
        self.pages.addWidget(self._create_editor())

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(self.title)
        layout.addWidget(self.subtitle)
        layout.addWidget(self.pages, 1)
        self.setLayout(layout)

        for widget in (
            self.gasolio_input,
            self.spese_input,
            self.costo_servizio_input,
            self.iva_percentuale_input,
        ):
            widget.valueChanged.connect(self.update_totals_preview)

        self.km_input.valueChanged.connect(self.update_gasolio_from_km)
        self.gasolio_tariffa_input.valueChanged.connect(self.update_gasolio_from_km)
        self.update_gasolio_from_km()
        self.update_totals_preview()
        self.show_empty_state()

    def set_callbacks(self, open_liste_callback, new_lista_callback):
        self.open_liste_callback = open_liste_callback
        self.new_lista_callback = new_lista_callback

    def set_lista(self, lista_id):
        self.lista_id = lista_id
        self.clear_form()
        self.refresh()

    def _create_empty_state(self):
        card = QFrame()
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 28, 24, 28)
        layout.setSpacing(12)

        message = QLabel(
            "Nessuna lista aperta.\nCrea una nuova lista oppure aprine una gia' salvata."
        )
        message.setObjectName("PageSubtitle")

        new_button = QPushButton("Nuova lista")
        new_button.setObjectName("PrimaryButton")
        new_button.clicked.connect(self._create_new_lista)

        open_button = QPushButton("Vai alle liste")
        open_button.setObjectName("SecondaryButton")
        open_button.clicked.connect(self._go_to_liste)

        actions = QHBoxLayout()
        actions.addWidget(new_button)
        actions.addWidget(open_button)
        actions.addStretch()

        layout.addWidget(message)
        layout.addLayout(actions)
        layout.addStretch()
        return card

    def _create_editor(self):
        self.nome_input = QLineEdit()
        self.nome_input.editingFinished.connect(self.save_lista_details)

        self.azienda_input = QComboBox()
        self.azienda_input.setEditable(True)
        self.azienda_input.activated.connect(self.save_lista_details)
        self.azienda_input.lineEdit().editingFinished.connect(self.save_lista_details)

        self.deduction_input = QDoubleSpinBox()
        self.deduction_input.setDecimals(2)
        self.deduction_input.setMaximum(999999)
        self.deduction_input.setPrefix("EUR ")
        self.deduction_input.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.deduction_input.editingFinished.connect(self.save_lista_details)

        self.data_input = QDateEdit()
        self.data_input.setDate(QDate.currentDate())
        self.data_input.setCalendarPopup(True)
        self.data_input.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)

        self.cliente_input = QComboBox()
        self.cliente_input.setEditable(True)

        self.note_input = QLineEdit()
        self.km_input = self._create_number_input()
        self.gasolio_tariffa_input = self._create_money_input()
        self.gasolio_tariffa_input.setValue(0.30)
        self.gasolio_tariffa_input.setSuffix(" / KM")
        self.gasolio_input = self._create_money_input()
        self.spese_input = self._create_money_input()
        self.costo_servizio_input = self._create_money_input()
        self.iva_percentuale_input = self._create_number_input(decimals=2, maximum=100)
        self.iva_percentuale_input.setValue(22)
        self.iva_percentuale_input.setSuffix(" %")

        self.corrispettivo_label = QLabel("EUR 0.00")
        self.iva_importo_label = QLabel("EUR 0.00")
        self.totale_label = QLabel("EUR 0.00")
        for label in (
            self.corrispettivo_label,
            self.iva_importo_label,
            self.totale_label,
        ):
            label.setObjectName("AmountLabel")

        self.table = QTableWidget()
        self.table.setColumnCount(10)
        self.table.setHorizontalHeaderLabels(
            [
                "Data",
                "Cliente",
                "Note",
                "KM",
                "Gasolio",
                "Spes.alb.rist.",
                "Costo servizio",
                "Corrispettivo senza IVA",
                "IVA",
                "Corrispettivo con IVA",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemDoubleClicked.connect(self.load_selected_intervento_for_edit)

        self.sort_date_input = QComboBox()
        self.sort_date_input.addItem("Data: recenti prima", "desc")
        self.sort_date_input.addItem("Data: meno recenti prima", "asc")
        self.sort_date_input.currentIndexChanged.connect(self.load_interventi)

        self.save_button = QPushButton("Salva intervento")
        self.save_button.setObjectName("PrimaryButton")
        self.save_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogApplyButton)
        )
        self.save_button.clicked.connect(self.save_intervento)

        self.cancel_edit_button = QPushButton("Annulla modifica")
        self.cancel_edit_button.setObjectName("SecondaryButton")
        self.cancel_edit_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCancelButton)
        )
        self.cancel_edit_button.clicked.connect(self.cancel_edit)
        self.cancel_edit_button.hide()

        delete_button = QPushButton("Elimina selezionato")
        delete_button.setObjectName("DangerButton")
        delete_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogDiscardButton)
        )
        delete_button.clicked.connect(self.delete_selected_intervento)

        back_button = QPushButton("Tutte le liste")
        back_button.setObjectName("SecondaryButton")
        back_button.clicked.connect(self._go_to_liste)

        print_button = QPushButton("Stampa")
        print_button.setObjectName("SecondaryButton")
        print_button.clicked.connect(self.print_current_lista)

        pdf_button = QPushButton("Esporta PDF")
        pdf_button.setObjectName("SecondaryButton")
        pdf_button.clicked.connect(self.export_current_pdf)

        excel_button = QPushButton("Esporta Excel")
        excel_button.setObjectName("SecondaryButton")
        excel_button.clicked.connect(self.export_current_excel)

        header = QGridLayout()
        header.setHorizontalSpacing(12)
        header.setVerticalSpacing(8)
        header.setColumnStretch(1, 1)
        header.setColumnStretch(3, 1)
        header.addWidget(QLabel("Nome lista"), 0, 0)
        header.addWidget(self.nome_input, 0, 1)
        header.addWidget(QLabel("Azienda"), 0, 2)
        header.addWidget(self.azienda_input, 0, 3)
        header.addWidget(QLabel("Sottrai dal totale"), 1, 0)
        header.addWidget(self.deduction_input, 1, 1)
        header.addWidget(back_button, 1, 3)

        form = QGridLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        form.setColumnStretch(1, 1)
        form.setColumnStretch(3, 1)
        form.addWidget(QLabel("Data"), 0, 0)
        form.addWidget(self.data_input, 0, 1)
        form.addWidget(QLabel("Cliente"), 0, 2)
        form.addWidget(self.cliente_input, 0, 3)
        form.addWidget(QLabel("Note"), 1, 0)
        form.addWidget(self.note_input, 1, 1, 1, 3)
        form.addWidget(QLabel("KM"), 2, 0)
        form.addWidget(self.km_input, 2, 1)
        form.addWidget(QLabel("EUR/KM gasolio"), 2, 2)
        form.addWidget(self.gasolio_tariffa_input, 2, 3)
        form.addWidget(QLabel("Gasolio"), 3, 0)
        form.addWidget(self.gasolio_input, 3, 1)
        form.addWidget(QLabel("Spes.alb.rist."), 3, 2)
        form.addWidget(self.spese_input, 3, 3)
        form.addWidget(QLabel("Costo servizio"), 4, 0)
        form.addWidget(self.costo_servizio_input, 4, 1)
        form.addWidget(QLabel("Corrispettivo senza IVA"), 4, 2)
        form.addWidget(self.corrispettivo_label, 4, 3)
        form.addWidget(QLabel("IVA %"), 5, 0)
        form.addWidget(self.iva_percentuale_input, 5, 1)
        form.addWidget(QLabel("IVA"), 5, 2)
        form.addWidget(self.iva_importo_label, 5, 3)
        form.addWidget(QLabel("Corrispettivo con IVA"), 6, 2)
        form.addWidget(self.totale_label, 6, 3)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(self.save_button)
        actions.addWidget(self.cancel_edit_button)
        actions.addWidget(delete_button)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card_layout = QVBoxLayout(form_card)
        form_card_layout.setContentsMargins(14, 14, 14, 14)
        form_card_layout.setSpacing(10)
        form_card_layout.addLayout(header)
        form_card_layout.addLayout(form)
        form_card_layout.addLayout(actions)

        table_controls = QHBoxLayout()
        table_controls.addWidget(QLabel("Ordinamento"))
        table_controls.addWidget(self.sort_date_input)
        table_controls.addStretch()
        table_controls.addWidget(print_button)
        table_controls.addWidget(pdf_button)
        table_controls.addWidget(excel_button)

        table_card = QFrame()
        table_card.setObjectName("Card")
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(14, 14, 14, 14)
        table_card_layout.setSpacing(10)
        table_card_layout.addLayout(table_controls)
        table_card_layout.addWidget(self.table)

        editor = QWidget()
        editor_layout = QVBoxLayout(editor)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.setSpacing(10)
        editor_layout.addWidget(form_card)
        editor_layout.addWidget(table_card, 1)
        return editor

    def _create_number_input(self, decimals=2, maximum=999999):
        spinbox = QDoubleSpinBox()
        spinbox.setDecimals(decimals)
        spinbox.setMaximum(maximum)
        spinbox.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        return spinbox

    def _create_money_input(self):
        spinbox = self._create_number_input()
        spinbox.setPrefix("EUR ")
        return spinbox

    def _go_to_liste(self):
        if self.open_liste_callback:
            self.open_liste_callback()

    def _create_new_lista(self):
        if self.new_lista_callback:
            self.new_lista_callback()

    def show_empty_state(self):
        self.pages.setCurrentIndex(0)
        self.title.setText("Interventi")
        self.subtitle.setText("Apri una lista per aggiungere o modificare gli interventi.")

    def refresh(self):
        if self.lista_id is None:
            self.show_empty_state()
            return

        lista = get_lista(self.lista_id)
        if lista is None:
            self.lista_id = None
            self.show_empty_state()
            return

        self.pages.setCurrentIndex(1)
        self.title.setText(lista["nome"])
        self.subtitle.setText(f"Lista interventi per {lista['azienda']}.")
        self.nome_input.blockSignals(True)
        self.deduction_input.blockSignals(True)
        self.nome_input.setText(lista["nome"])
        self.deduction_input.setValue(float(lista["detrazione"] or 0))
        self.nome_input.blockSignals(False)
        self.deduction_input.blockSignals(False)
        refill_editable_combo(self.azienda_input, list_aziende())
        refill_editable_combo(self.cliente_input, list_clienti())
        self.azienda_input.setCurrentText(lista["azienda"])
        self.load_interventi()

    def save_lista_details(self):
        if self.lista_id is None:
            return
        try:
            update_lista(
                self.lista_id,
                self.nome_input.text(),
                self.deduction_input.value(),
                self.azienda_input.currentText(),
            )
        except ValueError as exc:
            QMessageBox.warning(self, "Lista non valida", str(exc))
            return
        lista = get_lista(self.lista_id)
        if lista:
            self.title.setText(lista["nome"])
            self.subtitle.setText(f"Lista interventi per {lista['azienda']}.")

    def _sorted_interventi(self):
        reverse = self.sort_date_input.currentData() == "desc"
        return sorted(
            list_interventi(lista_id=self.lista_id),
            key=lambda intervento: (intervento["data"], intervento["id"]),
            reverse=reverse,
        )

    def load_interventi(self):
        interventi = self._sorted_interventi()
        self.table.setRowCount(len(interventi))

        for row_index, intervento in enumerate(interventi):
            values = [
                intervento["data"],
                intervento["cliente"],
                intervento["note"],
                f'{intervento["km"]:.2f}',
                self._format_money(intervento["gasolio"]),
                self._format_money(intervento["spese_albergo_ristorante"]),
                self._format_money(intervento["costo_servizio"]),
                self._format_money(intervento["corrispettivo"]),
                self._format_money(intervento["iva_importo"]),
                self._format_money(intervento["totale"]),
            ]
            for column_index, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                if column_index == 0:
                    item.setData(Qt.UserRole, intervento["id"])
                self.table.setItem(row_index, column_index, item)

    def update_totals_preview(self):
        gasolio = self.gasolio_input.value()
        spese = self.spese_input.value()
        costo_servizio = self.costo_servizio_input.value()
        iva_percentuale = self.iva_percentuale_input.value()
        corrispettivo = round(gasolio + spese + costo_servizio, 2)
        iva_importo = round(corrispettivo * iva_percentuale / 100, 2)
        totale = round(corrispettivo + iva_importo, 2)
        self.corrispettivo_label.setText(f"EUR {corrispettivo:.2f}")
        self.iva_importo_label.setText(f"EUR {iva_importo:.2f}")
        self.totale_label.setText(f"EUR {totale:.2f}")

    def update_gasolio_from_km(self):
        gasolio = round(self.km_input.value() * self.gasolio_tariffa_input.value(), 2)
        self.gasolio_input.setValue(gasolio)

    def save_intervento(self):
        if self.lista_id is None:
            return
        cliente = self.cliente_input.currentText().strip()
        if not cliente:
            QMessageBox.warning(self, "Cliente mancante", "Inserisci il cliente.")
            return

        values = (
            self.data_input.date().toString("yyyy-MM-dd"),
            cliente,
            self.note_input.text(),
            self.km_input.value(),
            self.gasolio_input.value(),
            self.spese_input.value(),
            self.costo_servizio_input.value(),
            self.iva_percentuale_input.value(),
        )
        if self.editing_intervento_id is None:
            add_intervento(self.lista_id, *values)
        else:
            update_intervento(self.editing_intervento_id, *values)
        self.clear_form()
        self.refresh()

    def load_selected_intervento_for_edit(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            return
        item = self.table.item(selected_row, 0)
        intervento_id = item.data(Qt.UserRole)
        intervento = get_intervento(intervento_id)
        if intervento is None:
            QMessageBox.warning(
                self,
                "Intervento non trovato",
                "L'intervento selezionato non esiste piu'.",
            )
            self.refresh()
            return

        self.editing_intervento_id = intervento_id
        self.data_input.setDate(QDate.fromString(intervento["data"], "yyyy-MM-dd"))
        self.cliente_input.setCurrentText(intervento["cliente"])
        self.note_input.setText(intervento["note"] or "")
        self.km_input.setValue(intervento["km"])
        if intervento["km"]:
            self.gasolio_tariffa_input.setValue(intervento["gasolio"] / intervento["km"])
        else:
            self.gasolio_tariffa_input.setValue(0.30)
        self.gasolio_input.setValue(intervento["gasolio"])
        self.spese_input.setValue(intervento["spese_albergo_ristorante"])
        self.costo_servizio_input.setValue(intervento["costo_servizio"])
        self.iva_percentuale_input.setValue(intervento["iva_percentuale"])
        self.update_totals_preview()
        self.save_button.setText("Aggiorna intervento")
        self.cancel_edit_button.show()

    def cancel_edit(self):
        self.clear_form()

    def reset_edit_state(self):
        self.editing_intervento_id = None
        self.save_button.setText("Salva intervento")
        self.cancel_edit_button.hide()

    def delete_selected_intervento(self):
        selected_row = self.table.currentRow()
        if selected_row < 0:
            QMessageBox.information(
                self,
                "Nessuna selezione",
                "Seleziona un intervento da eliminare.",
            )
            return
        item = self.table.item(selected_row, 0)
        intervento_id = item.data(Qt.UserRole)
        confirm = QMessageBox.question(
            self,
            "Elimina intervento",
            "Vuoi eliminare l'intervento selezionato?",
        )
        if confirm == QMessageBox.StandardButton.Yes:
            delete_intervento(intervento_id)
            if self.editing_intervento_id == intervento_id:
                self.clear_form()
            self.refresh()

    def clear_form(self):
        self.note_input.clear()
        self.km_input.setValue(0)
        self.gasolio_tariffa_input.setValue(0.30)
        self.gasolio_input.setValue(0)
        self.spese_input.setValue(0)
        self.costo_servizio_input.setValue(0)
        self.iva_percentuale_input.setValue(22)
        self.update_totals_preview()
        self.reset_edit_state()

    def print_current_lista(self):
        if self.lista_id:
            self.save_lista_details()
            print_lista(self, self.lista_id)

    def export_current_pdf(self):
        if self.lista_id:
            self.save_lista_details()
            export_lista_pdf(self, self.lista_id)

    def export_current_excel(self):
        if self.lista_id:
            self.save_lista_details()
            export_lista_excel(self, self.lista_id)

    def _format_money(self, value):
        return f"EUR {value:.2f}"
