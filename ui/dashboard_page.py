from PySide6.QtWidgets import QFrame, QLabel, QGridLayout, QVBoxLayout, QWidget

from database import get_totals


class DashboardPage(QWidget):
    def __init__(self):
        super().__init__()

        self.values = {}

        title = QLabel("Dashboard")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Riepilogo generale degli interventi registrati.")
        subtitle.setObjectName("PageSubtitle")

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
        layout.addLayout(grid)
        layout.addStretch()

        self.setLayout(layout)
        self.refresh()

    def refresh(self):
        totals = get_totals()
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
