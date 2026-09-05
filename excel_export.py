import zipfile
from datetime import date, datetime
from xml.sax.saxutils import escape


_SUMMARY_LABELS = {"Totale", "IVA", "Totale con IVA", "Sottrazione", "Totale netto"}
_INVALID_SHEET_CHARS = set(r':\/?*[]')
_EXCEL_EPOCH = date(1899, 12, 30)


def write_xlsx(
    path,
    headers,
    rows,
    sheet_name="Interventi",
    money_columns=None,
    date_columns=None,
):
    money_columns = set(money_columns or [])
    date_columns = set(date_columns or [])
    sheet_name = _sanitize_sheet_name(sheet_name)
    data_row_count = _data_row_count(rows)
    last_col = _column_letter(len(headers) - 1)
    last_data_row = 1 + data_row_count

    sheet_xml = _build_sheet_xml(
        headers,
        rows,
        money_columns,
        date_columns,
        last_col,
        last_data_row,
    )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
        archive.writestr("_rels/.rels", _ROOT_RELS)
        archive.writestr("xl/workbook.xml", _workbook_xml(sheet_name))
        archive.writestr("xl/_rels/workbook.xml.rels", _WORKBOOK_RELS)
        archive.writestr("xl/styles.xml", _STYLES)
        archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def _sanitize_sheet_name(name):
    cleaned = "".join(" " if char in _INVALID_SHEET_CHARS else char for char in name)
    cleaned = cleaned.strip() or "Foglio1"
    return cleaned[:31]


def _data_row_count(rows):
    count = 0
    for row in rows:
        if _is_empty_row(row) or _is_summary_row(row):
            break
        count += 1
    return count


def _is_empty_row(row):
    return all(value in (None, "") for value in row)


def _is_summary_row(row):
    return any(value in _SUMMARY_LABELS for value in row)


def _column_letter(index):
    result = ""
    number = index + 1
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def _xml_text(value):
    return escape(str(value), {"'": "&apos;", '"': "&quot;"})


def _excel_date(value):
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return (value - _EXCEL_EPOCH).days
    text = str(value).strip()
    parsed = date.fromisoformat(text[:10])
    return (parsed - _EXCEL_EPOCH).days


def _cell_style(column_index, is_header, is_summary, money_columns, date_columns):
    if is_header:
        return 1
    if is_summary and column_index in money_columns:
        return 5
    if is_summary:
        return 4
    if column_index in money_columns:
        return 2
    if column_index in date_columns:
        return 3
    return 0


def _cell_xml(column_index, row_number, value, style_id, date_columns):
    ref = f"{_column_letter(column_index)}{row_number}"
    if value in (None, ""):
        return f'<c r="{ref}" s="{style_id}"/>'

    if column_index in date_columns:
        try:
            serial = _excel_date(value)
        except ValueError:
            return (
                f'<c r="{ref}" s="{style_id}" t="inlineStr">'
                f"<is><t>{_xml_text(value)}</t></is></c>"
            )
        return f'<c r="{ref}" s="{style_id}" t="n"><v>{serial}</v></c>'

    if isinstance(value, bool):
        return (
            f'<c r="{ref}" s="{style_id}" t="inlineStr">'
            f"<is><t>{_xml_text(value)}</t></is></c>"
        )

    if isinstance(value, (int, float)):
        return f'<c r="{ref}" s="{style_id}" t="n"><v>{value}</v></c>'

    return (
        f'<c r="{ref}" s="{style_id}" t="inlineStr">'
        f"<is><t>{_xml_text(value)}</t></is></c>"
    )


def _col_width(header, column_index, rows):
    max_len = len(str(header))
    for row in rows:
        if column_index < len(row) and row[column_index] not in (None, ""):
            max_len = max(max_len, len(str(row[column_index])))
    return min(max(max_len + 4, 12), 40)


def _build_sheet_xml(headers, rows, money_columns, date_columns, last_col, last_data_row):
    cols = "".join(
        (
            f'<col min="{index + 1}" max="{index + 1}" '
            f'width="{_col_width(header, index, rows)}" customWidth="1"/>'
        )
        for index, header in enumerate(headers)
    )

    header_cells = "".join(
        _cell_xml(index, 1, header, 1, set())
        for index, header in enumerate(headers)
    )
    body = [f'<row r="1">{header_cells}</row>']

    for offset, row in enumerate(rows, start=2):
        is_summary = _is_summary_row(row)
        cells = []
        for column_index, value in enumerate(row):
            style_id = _cell_style(
                column_index,
                False,
                is_summary,
                money_columns,
                date_columns,
            )
            cells.append(
                _cell_xml(column_index, offset, value, style_id, date_columns)
            )
        body.append(f'<row r="{offset}">{"".join(cells)}</row>')

    filter_ref = f"A1:{last_col}{max(last_data_row, 1)}"
    dimension = f"A1:{last_col}{1 + len(rows)}"
    auto_filter = (
        f'<autoFilter ref="{filter_ref}"/>' if last_data_row > 1 else ""
    )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<dimension ref="{dimension}"/>'
        "<sheetViews>"
        '<sheetView tabSelected="1" workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        "</sheetView>"
        "</sheetViews>"
        f"<cols>{cols}</cols>"
        f'<sheetData>{"".join(body)}</sheetData>'
        f"{auto_filter}"
        "</worksheet>"
    )


def _workbook_xml(sheet_name):
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>"
        f'<sheet name="{_xml_text(sheet_name)}" sheetId="1" r:id="rId1"/>'
        "</sheets>"
        "</workbook>"
    )


_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>
"""

_ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>
"""

_WORKBOOK_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
"""

_STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="2">
    <numFmt numFmtId="164" formatCode="0.00"/>
    <numFmt numFmtId="165" formatCode="DD/MM/YYYY"/>
  </numFmts>
  <fonts count="3">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
  </fonts>
  <fills count="4">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF17463B"/><bgColor indexed="64"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFEFE0AA"/><bgColor indexed="64"/></patternFill></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFD7CFBF"/></left>
      <right style="thin"><color rgb="FFD7CFBF"/></right>
      <top style="thin"><color rgb="FFD7CFBF"/></top>
      <bottom style="thin"><color rgb="FFD7CFBF"/></bottom>
    </border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="6">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="164" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyNumberFormat="1"/>
  </cellXfs>
</styleSheet>
"""
