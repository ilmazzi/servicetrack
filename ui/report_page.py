from html import escape

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QFont, QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from database import (
    get_report_dettaglio,
    get_report_mensile,
    get_report_totals,
    list_clienti,
)


class ReportPage(QWidget):
    def __init__(self):
        super().__init__()

        self.current_rows = []
        self.current_headers = []
        self.current_totals = None

        self.use_date_filter = QCheckBox("Usa periodo")
        self.use_date_filter.setChecked(True)
        self.use_date_filter.toggled.connect(self.refresh)

        today = QDate.currentDate()
        self.data_da_input = QDateEdit(QDate(today.year(), 1, 1))
        self.data_da_input.setDisplayFormat("dd/MM/yyyy")
        self.data_da_input.setCalendarPopup(True)
        self.data_da_input.dateChanged.connect(self.refresh)
        self.data_a_input = QDateEdit(today)
        self.data_a_input.setDisplayFormat("dd/MM/yyyy")
        self.data_a_input.setCalendarPopup(True)
        self.data_a_input.dateChanged.connect(self.refresh)

        self.cliente_filter = QComboBox()
        self.cliente_filter.addItem("Tutti i clienti", None)

        self.sort_date_input = QComboBox()
        self.sort_date_input.addItem("Data: recenti prima", "desc")
        self.sort_date_input.addItem("Data: meno recenti prima", "asc")
        self.sort_date_input.currentIndexChanged.connect(self.refresh)

        self.detail_checkbox = QCheckBox("Mostra dettaglio righe clienti")
        self.detail_checkbox.setChecked(True)

        self.table = QTableWidget()
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

        self.total_interventi_label = QLabel("0")
        self.total_km_label = QLabel("0.00")
        self.total_gasolio_label = QLabel("EUR 0.00")
        self.total_spese_label = QLabel("EUR 0.00")
        self.total_costo_servizio_label = QLabel("EUR 0.00")
        self.total_without_iva_label = QLabel("EUR 0.00")
        self.iva_label = QLabel("EUR 0.00")
        self.total_with_iva_label = QLabel("EUR 0.00")
        for label in self.get_total_labels():
            label.setStyleSheet("font-size: 18px; font-weight: bold;")

        refresh_button = QPushButton("Aggiorna report")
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
        print_button = QPushButton("Stampa")
        print_button.setObjectName("SecondaryButton")
        print_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView)
        )
        print_button.clicked.connect(self.print_report)

        title = QLabel("Report")
        title.setObjectName("PageTitle")
        subtitle = QLabel(
            "Formato tipo Excel: righe intervento e totali in fondo alla tabella."
        )
        subtitle.setObjectName("PageSubtitle")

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
        filters.addWidget(QLabel("Cliente"), 1, 0)
        filters.addWidget(self.cliente_filter, 1, 1, 1, 2)
        filters.addWidget(self.detail_checkbox, 1, 3, 1, 2)
        filters.addWidget(QLabel("Ordinamento"), 2, 0)
        filters.addWidget(self.sort_date_input, 2, 1, 1, 2)
        filters.addWidget(refresh_button, 3, 1)
        filters.addWidget(export_button, 3, 2)
        filters.addWidget(print_button, 3, 3)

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
        layout.addWidget(subtitle)
        layout.addWidget(filters_card)
        layout.addWidget(table_card, 1)

        self.setLayout(layout)
        self.refresh()

    def refresh(self):
        self.load_clienti()
        data_da, data_a, cliente_id = self.get_filters()

        self.current_totals = get_report_totals(data_da, data_a, cliente_id)
        self.update_total_labels()

        if self.detail_checkbox.isChecked():
            rows = get_report_dettaglio(data_da, data_a, cliente_id)
            rows = self.sort_rows_by_date(rows, "data")
            self.show_detail_rows(rows)
        else:
            rows = get_report_mensile(data_da, data_a, cliente_id)
            rows = self.sort_rows_by_date(rows, "mese")
            self.show_monthly_rows(rows)

    def load_clienti(self):
        current_cliente_id = self.cliente_filter.currentData()
        self.cliente_filter.blockSignals(True)
        self.cliente_filter.clear()
        self.cliente_filter.addItem("Tutti i clienti", None)
        for cliente in list_clienti():
            self.cliente_filter.addItem(
                cliente["ragione_sociale"],
                cliente["id"],
            )

        index = self.cliente_filter.findData(current_cliente_id)
        if index >= 0:
            self.cliente_filter.setCurrentIndex(index)
        self.cliente_filter.blockSignals(False)

    def get_total_labels(self):
        return (
            self.total_interventi_label,
            self.total_km_label,
            self.total_gasolio_label,
            self.total_spese_label,
            self.total_costo_servizio_label,
            self.total_without_iva_label,
            self.iva_label,
            self.total_with_iva_label,
        )

    def update_total_labels(self):
        totals = self.current_totals
        self.total_interventi_label.setText(str(totals["interventi"]))
        self.total_km_label.setText(f'{totals["km"]:.2f}')
        self.total_gasolio_label.setText(self._format_money(totals["gasolio"]))
        self.total_spese_label.setText(self._format_money(totals["spese"]))
        self.total_costo_servizio_label.setText(
            self._format_money(totals["costo_servizio"])
        )
        self.total_without_iva_label.setText(
            self._format_money(totals["corrispettivo"])
        )
        self.iva_label.setText(self._format_money(totals["iva"]))
        self.total_with_iva_label.setText(self._format_money(totals["totale"]))

    def get_filters(self):
        data_da = None
        data_a = None
        if self.use_date_filter.isChecked():
            data_da = self.data_da_input.date().toString("yyyy-MM-dd")
            data_a = self.data_a_input.date().toString("yyyy-MM-dd")

        return data_da, data_a, self.cliente_filter.currentData()

    def sort_rows_by_date(self, rows, key):
        reverse = self.sort_date_input.currentData() == "desc"
        return sorted(rows, key=lambda row: row[key], reverse=reverse)

    def toggle_date_filters(self, enabled):
        self.refresh()

    def show_monthly_rows(self, report):
        self.current_headers = [
            "Mese",
            "Interventi",
            "KM",
            "Gasolio",
            "Spes.alb.rist.",
            "Costo servizio",
            "Corrispettivo",
            "IVA",
            "Totale con IVA",
        ]
        self.current_rows = [
            [
                row["mese"],
                str(row["interventi"]),
                f'{row["km"]:.2f}',
                self._format_money(row["gasolio"]),
                self._format_money(row["spese"]),
                self._format_money(row["costo_servizio"]),
                self._format_money(row["corrispettivo"]),
                self._format_money(row["iva"]),
                self._format_money(row["totale"]),
            ]
            for row in report
        ]
        self.current_rows.append(["", "", "", "", "", "", "", "", ""])
        self.current_rows.append(
            [
                "Totale",
                str(self.current_totals["interventi"]),
                f'{self.current_totals["km"]:.2f}',
                self._format_money(self.current_totals["gasolio"]),
                self._format_money(self.current_totals["spese"]),
                self._format_money(self.current_totals["costo_servizio"]),
                self._format_money(self.current_totals["corrispettivo"]),
                "",
                "",
            ]
        )
        self.current_rows.append(
            [
                "IVA",
                "",
                "",
                "",
                "",
                "",
                "",
                self._format_money(self.current_totals["iva"]),
                "",
            ]
        )
        self.current_rows.append(
            [
                "Totale con IVA",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                self._format_money(self.current_totals["totale"]),
            ]
        )
        self.populate_table()

    def show_detail_rows(self, rows):
        self.current_headers = [
            "Data",
            "Cliente",
            "Note",
            "KM",
            "Gasolio",
            "Spes.alb.rist.",
            "Costo servizio",
            "Corrispettivo",
        ]
        self.current_rows = [
            [
                row["data"],
                row["cliente"],
                row["note"],
                f'{row["km"]:.2f}',
                self._format_money(row["gasolio"]),
                self._format_money(row["spese_albergo_ristorante"]),
                self._format_money(row["costo_servizio"]),
                self._format_money(row["corrispettivo"]),
            ]
            for row in rows
        ]
        self.current_rows.append(["", "", "", "", "", "", "", ""])
        self.current_rows.append(
            [
                "",
                "Totale",
                "",
                f'{self.current_totals["km"]:.2f}',
                self._format_money(self.current_totals["gasolio"]),
                self._format_money(self.current_totals["spese"]),
                self._format_money(self.current_totals["costo_servizio"]),
                self._format_money(self.current_totals["corrispettivo"]),
            ]
        )
        self.current_rows.append(
            [
                "",
                "IVA",
                "",
                "",
                "",
                "",
                "",
                self._format_money(self.current_totals["iva"]),
            ]
        )
        self.current_rows.append(
            [
                "",
                "Totale con IVA",
                "",
                "",
                "",
                "",
                "",
                self._format_money(self.current_totals["totale"]),
            ]
        )
        self.populate_table()

    def populate_table(self):
        self.table.setColumnCount(len(self.current_headers))
        self.table.setHorizontalHeaderLabels(self.current_headers)
        self.table.setRowCount(len(self.current_rows))

        for row_index, row in enumerate(self.current_rows):
            is_summary = self.is_summary_row(row)
            for column_index, value in enumerate(row):
                item = QTableWidgetItem(value or "")
                if column_index >= 3 or value in {"IVA", "Totale", "Totale con IVA"}:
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

    def is_summary_row(self, row):
        return any(value in {"Totale", "IVA", "Totale con IVA"} for value in row)

    def export_pdf(self):
        self.refresh()
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Esporta report",
            "report_interventi.pdf",
            "PDF (*.pdf)",
            options=QFileDialog.Option.DontUseNativeDialog,
        )
        if not file_path:
            return

        if not file_path.lower().endswith(".pdf"):
            file_path += ".pdf"

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(file_path)

        document = QTextDocument()
        document.setHtml(self.build_print_html())
        document.print_(printer)

        QMessageBox.information(self, "Export completato", "Report PDF esportato.")

    def print_report(self):
        self.refresh()
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        if dialog.exec() != QPrintDialog.DialogCode.Accepted:
            return

        document = QTextDocument()
        document.setHtml(self.build_print_html())
        document.print_(printer)

    def build_print_html(self):
        column_widths = self.get_pdf_column_widths()
        colgroup = "".join(f'<col style="width: {width};">' for width in column_widths)
        header_cells = "".join(
            f"<th>{escape(header)}</th>" for header in self.current_headers
        )
        row_html = ""
        for row in self.current_rows:
            cells = "".join(f"<td>{escape(value or '')}</td>" for value in row)
            css_class = ' class="totals-row"' if self.is_summary_row(row) else ""
            row_html += f"<tr{css_class}>{cells}</tr>"

        return f"""
        <html>
            <head>
                <style>
                    body {{
                        font-family: Arial, sans-serif;
                        color: #24312d;
                        background: #ffffff;
                    }}
                    h1 {{
                        color: #17463b;
                        border-bottom: 3px solid #c9a227;
                        padding-bottom: 10px;
                        letter-spacing: 0.3px;
                    }}
                    .summary {{
                        background: #f7f1df;
                        border: 1px solid #dccb91;
                        border-radius: 8px;
                        padding: 10px;
                        margin-bottom: 14px;
                        color: #4b4030;
                    }}
                    table {{
                        width: 100%;
                        table-layout: fixed;
                        border-collapse: collapse;
                        font-size: 7.5pt;
                    }}
                    th {{
                        background: #17463b;
                        color: white;
                    }}
                    td, th {{
                        border: 1px solid #d7cfbf;
                        padding: 3px;
                        vertical-align: top;
                    }}
                    td {{
                        word-wrap: break-word;
                    }}
                    tr:nth-child(even) {{
                        background: #f8f4ec;
                    }}
                    .totals-row {{
                        font-weight: bold;
                        background: #efe0aa;
                        color: #24312d;
                    }}
                </style>
            </head>
            <body>
                <h1>Report interventi</h1>
                <p class="summary">Report interventi clienti</p>
                <table border="1" cellspacing="0" cellpadding="4" width="100%">
                    <colgroup>{colgroup}</colgroup>
                    <thead><tr>{header_cells}</tr></thead>
                    <tbody>{row_html}</tbody>
                </table>
            </body>
        </html>
        """

    def get_pdf_column_widths(self):
        if self.current_headers == [
            "Data",
            "Cliente",
            "Note",
            "KM",
            "Gasolio",
            "Spes.alb.rist.",
            "Costo servizio",
            "Corrispettivo",
        ]:
            return ["8%", "22%", "30%", "6%", "8%", "8%", "9%", "9%"]
        return [f"{100 / len(self.current_headers):.2f}%"] * len(self.current_headers)

    def _format_money(self, value):
        return f"EUR {value:.2f}"
