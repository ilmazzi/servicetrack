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

from database import add_cliente, list_clienti


class ClientiPage(QWidget):
    def __init__(self):
        super().__init__()

        self.cliente_input = QLineEdit()
        self.cliente_input.setPlaceholderText("Nome cliente")

        add_button = QPushButton("Aggiungi cliente")
        add_button.setObjectName("PrimaryButton")
        add_button.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogNewFolder)
        )
        add_button.clicked.connect(self.save_cliente)

        self.client_count_label = QLabel()
        self.client_count_label.setObjectName("PageSubtitle")

        self.client_list = QListWidget()
        self.client_list.setObjectName("ClientList")

        title = QLabel("Clienti")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Anagrafica clienti")
        subtitle.setObjectName("PageSubtitle")

        form = QHBoxLayout()
        form.addWidget(self.cliente_input)
        form.addWidget(add_button)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 14, 14, 14)
        card_layout.setSpacing(10)
        card_layout.addLayout(form)
        card_layout.addWidget(self.client_count_label)
        card_layout.addWidget(self.client_list)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(card, 1)

        self.setLayout(layout)

        self.refresh()

    def refresh(self):
        clienti = list_clienti()
        self.client_count_label.setText(f"{len(clienti)} clienti registrati")
        self.client_list.clear()
        icon = self.style().standardIcon(QStyle.StandardPixmap.SP_DirHomeIcon)

        for cliente in clienti:
            item = QListWidgetItem(icon, cliente["ragione_sociale"])
            self.client_list.addItem(item)

    def save_cliente(self):
        nome = self.cliente_input.text().strip()
        if not nome:
            QMessageBox.warning(self, "Cliente mancante", "Inserisci il cliente.")
            return

        add_cliente(nome)
        self.cliente_input.clear()
        self.refresh()
