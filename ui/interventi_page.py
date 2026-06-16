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
    list_clienti,
    list_interventi,
    update_intervento,
)


class InterventiPage(QWidget):
    def __init__(self):
        super().__init__()
        self.editing_intervento_id = None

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

        refresh_button = QPushButton("Aggiorna")
        refresh_button.setObjectName("SecondaryButton")
        refresh_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload)
        )
        refresh_button.clicked.connect(self.refresh)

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
        actions.addWidget(refresh_button)

        form_card = QFrame()
        form_card.setObjectName("Card")
        form_card_layout = QVBoxLayout(form_card)
        form_card_layout.setContentsMargins(14, 14, 14, 14)
        form_card_layout.setSpacing(10)
        form_card_layout.addLayout(form)
        form_card_layout.addLayout(actions)

        title = QLabel("Interventi clienti")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Spese intervento e calcolo automatico IVA.")
        subtitle.setObjectName("PageSubtitle")

        table_card = QFrame()
        table_card.setObjectName("Card")
        table_card_layout = QVBoxLayout(table_card)
        table_card_layout.setContentsMargins(14, 14, 14, 14)
        table_card_layout.setSpacing(10)
        table_controls = QHBoxLayout()
        table_controls.addWidget(QLabel("Ordinamento"))
        table_controls.addWidget(self.sort_date_input)
        table_controls.addStretch()
        table_card_layout.addLayout(table_controls)
        table_card_layout.addWidget(self.table)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(form_card)
        layout.addWidget(table_card, 1)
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

        self.refresh()
        self.update_gasolio_from_km()
        self.update_totals_preview()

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

    def refresh(self):
        self.load_clienti()
        self.load_interventi()

    def load_clienti(self):
        current_text = self.cliente_input.currentText()
        self.cliente_input.blockSignals(True)
        self.cliente_input.clear()
        for cliente in list_clienti():
            self.cliente_input.addItem(cliente["ragione_sociale"], cliente["id"])
        self.cliente_input.setCurrentText(current_text)
        self.cliente_input.blockSignals(False)

    def load_interventi(self):
        interventi = list_interventi()
        reverse = self.sort_date_input.currentData() == "desc"
        interventi = sorted(
            interventi,
            key=lambda intervento: (intervento["data"], intervento["id"]),
            reverse=reverse,
        )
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
                item = QTableWidgetItem(value)
                if column_index == 0:
                    item.setData(Qt.UserRole, intervento["id"])
                self.table.setItem(row_index, column_index, item)

    def save_intervento(self):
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
            add_intervento(*values)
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

    def _format_money(self, value):
        return f"EUR {value:.2f}"
