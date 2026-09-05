from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from database import add_azienda, list_aziende


class AziendePage(QWidget):
    def __init__(self):
        super().__init__()

        self.azienda_input = QLineEdit()
        self.azienda_input.setPlaceholderText("Nome azienda")

        add_button = QPushButton("Aggiungi azienda")
        add_button.setObjectName("PrimaryButton")
        add_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogNewFolder)
        )
        add_button.clicked.connect(self.save_azienda)

        self.azienda_count_label = QLabel()
        self.azienda_count_label.setObjectName("PageSubtitle")

        self.azienda_list = QListWidget()
        self.azienda_list.setObjectName("ClientList")

        title = QLabel("Aziende")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Anagrafica aziende per cui rendiconti gli interventi.")
        subtitle.setObjectName("PageSubtitle")

        form = QHBoxLayout()
        form.addWidget(self.azienda_input)
        form.addWidget(add_button)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)
        card_layout.addLayout(form)
        card_layout.addWidget(self.azienda_count_label)
        card_layout.addWidget(self.azienda_list)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(card, 1)
        self.setLayout(layout)

        self.refresh()

    def refresh(self):
        aziende = list_aziende()
        self.azienda_count_label.setText(f"{len(aziende)} aziende registrate")
        self.azienda_list.clear()
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)

        for azienda in aziende:
            item = QListWidgetItem(icon, azienda["ragione_sociale"])
            self.azienda_list.addItem(item)

    def save_azienda(self):
        nome = self.azienda_input.text().strip()
        if not nome:
            QMessageBox.warning(self, "Azienda mancante", "Inserisci l'azienda.")
            return

        add_azienda(nome)
        self.azienda_input.clear()
        self.refresh()
