"""Botão 📌 alternável (toggle) para fixar o valor de um campo entre imagens."""

from PySide6.QtWidgets import QPushButton


class PinButton(QPushButton):
    """Botão de pin checkable (estilo 📌 do BatchEditor) para travar um campo."""

    def __init__(self, field_label: str = "", parent=None):
        super().__init__("📌", parent)
        self._field_label = field_label
        self.setCheckable(True)
        self.setFixedWidth(28)
        self.setStyleSheet(
            "QPushButton {"
            "  padding: 2px;"
            "}"
            "QPushButton:checked {"
            "  background-color: #dbeafe;"
            "  border: 1px solid #3b82f6;"
            "  border-radius: 3px;"
            "}"
        )
        self.toggled.connect(self._update_tooltip)
        self._update_tooltip(False)

    def _update_tooltip(self, checked: bool) -> None:
        alvo = f" '{self._field_label}'" if self._field_label else ""
        if checked:
            self.setToolTip(
                f"Campo{alvo} fixado (mantido ao trocar de imagem)\n"
                "Clique para desafixar"
            )
        else:
            self.setToolTip(
                f"Fixar campo{alvo}\n"
                "Clique para manter o valor atual ao trocar de imagem"
            )
