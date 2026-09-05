from PySide6.QtCore import QDate

from database import get_ultimo_periodo, list_aziende, list_clienti


def apply_ultimo_periodo(data_da_input, data_a_input):
    data_da, data_a = get_ultimo_periodo()
    data_da_input.blockSignals(True)
    data_a_input.blockSignals(True)
    data_da_input.setDate(QDate.fromString(data_da, "yyyy-MM-dd"))
    data_a_input.setDate(QDate.fromString(data_a, "yyyy-MM-dd"))
    data_da_input.blockSignals(False)
    data_a_input.blockSignals(False)


def refill_filter_combo(combo, items, all_label):
    current_id = combo.currentData()
    combo.blockSignals(True)
    combo.clear()
    combo.addItem(all_label, None)
    for item in items:
        combo.addItem(item["ragione_sociale"], item["id"])
    index = combo.findData(current_id)
    if index >= 0:
        combo.setCurrentIndex(index)
    combo.blockSignals(False)


def refill_aziende_filter(combo):
    refill_filter_combo(combo, list_aziende(), "Tutte le aziende")


def refill_clienti_filter(combo):
    refill_filter_combo(combo, list_clienti(), "Tutti i clienti")


def refill_editable_combo(combo, items):
    current_text = combo.currentText()
    combo.blockSignals(True)
    combo.clear()
    for item in items:
        combo.addItem(item["ragione_sociale"], item["id"])
    combo.setCurrentText(current_text)
    combo.blockSignals(False)
