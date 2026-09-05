from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFrame,
    QGridLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from database import get_totals
from ui.filter_utils import (
    apply_ultimo_periodo,
    refill_aziende_filter,
    refill_clienti_filter,
)


class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()

        self.values = {}

        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Riepilogo interventi filtrati per azienda, cliente e periodo.")
        subtitle.setObjectName("PageSubtitle")

        self.use_date_filter = QCheckBox("Usa periodo")
        self.use_date_filter.setChecked(True)
        self.use_date_filter.toggled.connect(self.refresh)

        self.data_da_input = QDateEdit(QDate.currentDate())
        self.data_da_input.setDisplayFormat("dd/MM/yyyy")
        self.data_da_input.setCalendarPopup(True)
        self.data_a_input = QDateEdit(QDate.currentDate())
        self.data_a_input.setDisplayFormat("dd/MM/yyyy")
        self.data_a_input.setCalendarPopup(True)
        apply_ultimo_periodo(self.data_da_input, self.data_a_input)
        self.data_da_input.dateChanged.connect(self.refresh)
        self.data_a_input.dateChanged.connect(self.refresh)

        self.azienda_filter = QComboBox()
        self.azienda_filter.addItem("Tutte le aziende", None)
        self.azienda_filter.currentIndexChanged.connect(self.refresh)

        self.cliente_filter = QComboBox()
        self.cliente_filter.addItem("Tutti i clienti", None)
        self.cliente_filter.currentIndexChanged.connect(self.refresh)

        filters = QGridLayout()
        filters.setHorizontalSpacing(12)
        filters.setVerticalSpacing(8)
        filters.setColumnStretch(2, 1)
        filters.setColumnStretch(4, 1)
        filters.addWidget(self.use_date_filter, 0, 0)
        filters.addWidget(QLabel("Da"), 0, 1)
        filters.addWidget(self.data_da_input, 0, 2)
        filters.addWidget(QLabel("A"), 0, 3)
        filters.addWidget(self.data_a_input, 0, 4)
        filters.addWidget(QLabel("Azienda"), 1, 0)
        filters.addWidget(self.azienda_filter, 1, 1, 1, 2)
        filters.addWidget(QLabel("Cliente"), 1, 3)
        filters.addWidget(self.cliente_filter, 1, 4)

        filters_card = QFrame()
        filters_card.setObjectName("Card")
        filters_card_layout = QVBoxLayout(filters_card)
        filters_card_layout.setContentsMargins(14, 14, 14, 14)
        filters_card_layout.addLayout(filters)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        rows = [
            ("Interventi", "interventi"),
            ("KM", "km"),
            ("Gasolio", "gasolio"),
            ("Spes.alb.rist.", "spese"),
            ("Costo servizio", "costo_servizio"),
            ("Corrispettivo senza IVA", "corrispettivo"),
            ("IVA", "iva"),
            ("Corrispettivo con IVA", "totale"),
        ]

        for index, (label, key) in enumerate(rows):
            card = QFrame()
            card.setObjectName("Card")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)

            name_label = QLabel(label)
            name_label.setStyleSheet("color: #6b7771; font-weight: 700;")
            value_label = QLabel("-")
            value_label.setStyleSheet(
                """
                color: #17463b;
                font-size: 18px;
                font-weight: 800;
                """
            )
            card_layout.addWidget(name_label)
            card_layout.addWidget(value_label)
            grid.addWidget(card, index // 4, index % 4)
            self.values[key] = value_label

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(filters_card)
        layout.addLayout(grid)
        layout.addStretch()

        self.setLayout(layout)
        self.refresh()

    def get_filters(self):
        data_da = None
        data_a = None
        if self.use_date_filter.isChecked():
            data_da = self.data_da_input.date().toString("yyyy-MM-dd")
            data_a = self.data_a_input.date().toString("yyyy-MM-dd")
        return (
            data_da,
            data_a,
            self.azienda_filter.currentData(),
            self.cliente_filter.currentData(),
        )

    def refresh(self):
        refill_aziende_filter(self.azienda_filter)
        refill_clienti_filter(self.cliente_filter)
        data_da, data_a, azienda_id, cliente_id = self.get_filters()
        totals = get_totals(data_da, data_a, azienda_id, cliente_id)
        self.values["interventi"].setText(str(totals["interventi"]))
        self.values["km"].setText(f'{totals["km"]:.2f}')
        self.values["gasolio"].setText(self._format_money(totals["gasolio"]))
        self.values["spese"].setText(self._format_money(totals["spese"]))
        self.values["costo_servizio"].setText(
            self._format_money(totals["costo_servizio"])
        )
        self.values["corrispettivo"].setText(self._format_money(totals["corrispettivo"]))
        self.values["iva"].setText(self._format_money(totals["iva"]))
        self.values["totale"].setText(self._format_money(totals["totale"]))

    def _format_money(self, value):
        return f"EUR {value:.2f}"
