from html import escape

from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QFileDialog, QMessageBox

from database import get_lista, get_report_totals, list_interventi
from excel_export import write_xlsx


def _format_money(value):
    return f"EUR {value:.2f}"


def build_lista_report(lista_id, reverse=True):
    lista = get_lista(lista_id)
    if lista is None:
        raise ValueError("Lista non trovata.")

    interventi = sorted(
        list_interventi(lista_id=lista_id),
        key=lambda intervento: (intervento["data"], intervento["id"]),
        reverse=reverse,
    )
    totals = get_report_totals(lista_id=lista_id)
    deduction = round(float(lista["detrazione"] or 0), 2)
    net_total = round(float(totals["totale"]) - deduction, 2)

    headers = [
        "Data",
        "Cliente",
        "Note",
        "KM",
        "Gasolio",
        "Spes.alb.rist.",
        "Costo servizio",
        "Corrispettivo",
        "IVA",
        "Totale con IVA",
    ]
    display_rows = [
        [
            intervento["data"],
            intervento["cliente"],
            intervento["note"] or "",
            f'{intervento["km"]:.2f}',
            _format_money(intervento["gasolio"]),
            _format_money(intervento["spese_albergo_ristorante"]),
            _format_money(intervento["costo_servizio"]),
            _format_money(intervento["corrispettivo"]),
            _format_money(intervento["iva_importo"]),
            _format_money(intervento["totale"]),
        ]
        for intervento in interventi
    ]
    excel_rows = [
        [
            intervento["data"],
            intervento["cliente"],
            intervento["note"] or "",
            float(intervento["km"]),
            float(intervento["gasolio"]),
            float(intervento["spese_albergo_ristorante"]),
            float(intervento["costo_servizio"]),
            float(intervento["corrispettivo"]),
            float(intervento["iva_importo"]),
            float(intervento["totale"]),
        ]
        for intervento in interventi
    ]

    display_rows.append(["", "", "", "", "", "", "", "", "", ""])
    display_rows.append(
        [
            "",
            "Totale",
            "",
            f'{totals["km"]:.2f}',
            _format_money(totals["gasolio"]),
            _format_money(totals["spese"]),
            _format_money(totals["costo_servizio"]),
            _format_money(totals["corrispettivo"]),
            _format_money(totals["iva"]),
            _format_money(totals["totale"]),
        ]
    )
    excel_rows.append(["", "", "", "", "", "", "", "", "", ""])
    excel_rows.append(
        [
            "",
            "Totale",
            "",
            float(totals["km"]),
            float(totals["gasolio"]),
            float(totals["spese"]),
            float(totals["costo_servizio"]),
            float(totals["corrispettivo"]),
            float(totals["iva"]),
            float(totals["totale"]),
        ]
    )
    if deduction > 0:
        display_rows.append(
            ["", "Sottrazione", "", "", "", "", "", "", "", _format_money(-deduction)]
        )
        display_rows.append(
            ["", "Totale netto", "", "", "", "", "", "", "", _format_money(net_total)]
        )
        excel_rows.append(["", "Sottrazione", "", "", "", "", "", "", "", -deduction])
        excel_rows.append(["", "Totale netto", "", "", "", "", "", "", "", net_total])

    period = ""
    dates = [intervento["data"] for intervento in interventi]
    if dates:
        period = f"{min(dates)} - {max(dates)}"

    summary = " • ".join(
        part
        for part in (
            lista["nome"],
            lista["azienda"],
            period,
            f"Totale {_format_money(totals['totale'])}",
            f"Sottrazione {_format_money(deduction)}" if deduction > 0 else "",
            f"Netto {_format_money(net_total)}" if deduction > 0 else "",
        )
        if part
    )

    return {
        "lista": lista,
        "headers": headers,
        "display_rows": display_rows,
        "excel_rows": excel_rows,
        "totals": totals,
        "deduction": deduction,
        "net_total": net_total,
        "summary": summary,
        "default_name": f"{lista['azienda']}_{lista['nome']}".replace(" ", "_"),
    }


def _choose_path(parent, title, default_name, file_filter, extension):
    file_path, _ = QFileDialog.getSaveFileName(
        parent,
        title,
        default_name,
        file_filter,
        options=QFileDialog.Option.DontUseNativeDialog,
    )
    if not file_path:
        return None
    if not file_path.lower().endswith(extension):
        file_path += extension
    return file_path


def export_lista_excel(parent, lista_id):
    report = build_lista_report(lista_id)
    file_path = _choose_path(
        parent,
        "Esporta Excel",
        f"{report['default_name']}.xlsx",
        "Excel (*.xlsx)",
        ".xlsx",
    )
    if not file_path:
        return False
    try:
        write_xlsx(
            file_path,
            report["headers"],
            report["excel_rows"],
            sheet_name="Interventi",
            money_columns={3, 4, 5, 6, 7, 8, 9},
            date_columns={0},
        )
    except OSError as exc:
        QMessageBox.warning(
            parent,
            "Export non riuscito",
            f"Impossibile salvare il file Excel.\n{exc}",
        )
        return False
    QMessageBox.information(parent, "Export completato", "Lista esportata in Excel.")
    return True


def _build_print_html(report):
    header_cells = "".join(f"<th>{escape(header)}</th>" for header in report["headers"])
    row_html = ""
    summary_labels = {"Totale", "IVA", "Totale con IVA", "Sottrazione", "Totale netto"}
    for row in report["display_rows"]:
        cells = "".join(f"<td>{escape(value or '')}</td>" for value in row)
        css_class = (
            ' class="totals-row"'
            if any(value in summary_labels for value in row)
            else ""
        )
        row_html += f"<tr{css_class}>{cells}</tr>"

    return f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; color: #24312d; }}
                    h1 {{
                        color: #17463b;
                        border-bottom: 3px solid #c9a227;
                        padding-bottom: 10px;
                    }}
                    .summary {{
                        background: #f7f1df;
                        border: 1px solid #dccb91;
                        border-radius: 8px;
                        padding: 10px;
                        margin-bottom: 14px;
                    }}
                    table {{
                        width: 100%;
                        border-collapse: collapse;
                        font-size: 8pt;
                    }}
                    th {{ background: #17463b; color: white; }}
                    td, th {{
                        border: 1px solid #d7cfbf;
                        padding: 4px;
                    }}
                    .totals-row {{
                        font-weight: bold;
                        background: #efe0aa;
                    }}
                </style>
            </head>
            <body>
                <h1>Lista interventi</h1>
                <p class="summary">{escape(report["summary"])}</p>
                <table>
                    <thead><tr>{header_cells}</tr></thead>
                    <tbody>{row_html}</tbody>
                </table>
            </body>
        </html>
    """


def export_lista_pdf(parent, lista_id):
    report = build_lista_report(lista_id)
    file_path = _choose_path(
        parent,
        "Esporta PDF",
        f"{report['default_name']}.pdf",
        "PDF (*.pdf)",
        ".pdf",
    )
    if not file_path:
        return False

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(file_path)
    document = QTextDocument()
    document.setHtml(_build_print_html(report))
    document.print_(printer)
    QMessageBox.information(parent, "Export completato", "Lista esportata in PDF.")
    return True


def print_lista(parent, lista_id):
    report = build_lista_report(lista_id)
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    dialog = QPrintDialog(printer, parent)
    if dialog.exec() != QPrintDialog.DialogCode.Accepted:
        return False
    document = QTextDocument()
    document.setHtml(_build_print_html(report))
    document.print_(printer)
    return True
