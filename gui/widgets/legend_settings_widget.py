from PySide6.QtWidgets import (QWidget, QFormLayout, QComboBox, QLineEdit,
                               QCheckBox, QTextEdit, QPushButton, QHBoxLayout,
                               QVBoxLayout, QLabel, QMessageBox)
from PySide6.QtCore import Signal
from PySide6.QtGui import QFontDatabase

from core.config_manager import ConfigManager
from core.txt_reader import EstacasTXTReader
from core.font_manager import FontManager
from core.estaca_adjuster import EstacaAdjuster
from gui.dialogs.coordinate_converter_dialog import CoordinateConverterDialog
from gui.widgets.estaca_adjust_widget import EstacaAdjustWidget
from gui.widgets.pin_button import PinButton

class LegendSettingsWidget(QWidget):
    data_changed = Signal()
    ler_foto_requested = Signal()

    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.pin_buttons: dict[str, PinButton] = {}
        self._init_ui()
        self._load_values_from_config()
        self._connect_signals()
        self._populate_fonts()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        self.obras = ["TT-563/2024", "SR-592/2020", "SR-593/2020"]
        self.servicos = [
            "CORREÇÃO DE FISSURAS", "MFC-01","EDA-01", "DAR-02", "DEB-01", "APLICAÇÃO DE BGS", "APLICAÇÃO DE CBUQ", "CAMADA DE MACADAME SECO",
            "CAMADA DE REFORÇO", "CANTEIRO DE OBRAS", "CHECKLIST DE EQUIPAMENTO",
            "CORREÇÃO DE ENROCAMENTO", "DESCARREGAMENTO DE BALSA", "ENROCAMENTO",
            "EROSÃO", "ESTOQUE DE MATERIAL", "EXECUÇÃO DE BUEIRO",
            "EXECUÇÃO DE PONTILHÃO", "FAIXA DE DOMÍNIO", "HIDROSSEMEADURA",
            "IMPLANTAÇÃO DE PLACAS", "IMPRIMAÇÃO", "LANÇAMENTO DE BGS",
            "LASTRO DE BRITA", "LASTRO DE AREIA", "LIMPEZA DE SARJETA", "LIMPEZA DE VALA DE DRENAGEM",
            "PATRULHA DE EQUIPAMENTOS", "PINTURA DE LIGAÇÃO", "PLANTIO DE GRAMA",
            "PONTE DE MADEIRA IG. FLORES", "COMPACTAÇÃO",
            "REFORMA DE PONTE", "REGULARIZAÇÃO DE SUBLEITO", "REMENDO PROFUNDO", "DESMOBILIZAÇÃO",
            "REMOÇÃO DE ÁRVORES", "REMOÇÃO E TRANSPORTE", "REVESTIMENTO PRIMÁRIO 01",
            "REVESTIMENTO PRIMÁRIO 02", "ROÇADA", "SINALIZAÇÃO TEMPORÁRIA", "DESMOBILIZAÇÃO",
            "SINALIZAÇÃO VERTICAL", "TAPA BURACO", "TEMPO CHUVOSO", "VALA DE DRENAGEM"
        ]
        self.meses = [f"{i:02d}" for i in range(1, 13)]
        self.lados = ["E", "D", "D/E", "EIXO"]

        form = QFormLayout()

        self.combo_obra = QComboBox()
        self.combo_obra.addItems(self.obras)
        form.addRow("Obra:", self._with_pin(self.combo_obra, "obra", "Obra"))

        self.combo_servico = QComboBox()
        self.combo_servico.addItems(self.servicos)
        form.addRow("Serviço:", self._with_pin(self.combo_servico, "servico", "Serviço"))

        self.edit_utm = QLineEdit()
        form.addRow("Coordenada UTM:", self._with_pin(self.edit_utm, "utm", "Coordenada UTM"))

        hbox_estaca = QHBoxLayout()
        hbox_estaca.setSpacing(4)
        self.edit_estaca = QLineEdit()
        self.edit_estaca.setMaximumWidth(90)
        pin_estaca = self._create_pin_button("estaca", "Estaca")
        self.combo_lado = QComboBox()
        self.combo_lado.addItems(self.lados)
        pin_lado = self._create_pin_button("lado", "Lado")
        self.btn_buscar_utm = QPushButton("Buscar UTM")
        hbox_estaca.addWidget(self.edit_estaca)
        hbox_estaca.addWidget(pin_estaca)
        hbox_estaca.addWidget(self.combo_lado)
        hbox_estaca.addWidget(pin_lado)
        hbox_estaca.addWidget(self.btn_buscar_utm)
        form.addRow("Estaca/Lado:", hbox_estaca)

        # Ajuste de estaca
        self.estaca_adjust = EstacaAdjustWidget()
        form.addRow("", self.estaca_adjust)

        hbox_data = QHBoxLayout()
        self.edit_dia = QLineEdit()
        self.edit_dia.setMaxLength(2)
        self.edit_dia.setMaximumWidth(40)
        self.combo_mes = QComboBox()
        self.combo_mes.addItems(self.meses)
        self.edit_ano = QLineEdit()
        self.edit_ano.setMaxLength(4)
        self.edit_ano.setMaximumWidth(60)
        hbox_data.addWidget(self.edit_dia)
        hbox_data.addWidget(self.combo_mes)
        hbox_data.addWidget(self.edit_ano)
        form.addRow("Dia/Mês/Ano:", hbox_data)

        self.check_data = QCheckBox("Exibir data no texto final")
        hbox_show_date = QHBoxLayout()
        hbox_show_date.setContentsMargins(0, 0, 0, 0)
        hbox_show_date.addWidget(self.check_data)
        hbox_show_date.addWidget(self._create_pin_button("show_date", "Exibir data"))
        hbox_show_date.addStretch()
        form.addRow("", hbox_show_date)

        self.edit_obs = QTextEdit()
        self.edit_obs.setMaximumHeight(80)
        form.addRow("Observação:", self.edit_obs)

        layout.addLayout(form)

        hbox_fonte = QHBoxLayout()
        lbl_fonte = QLabel("Fonte:")
        self.combo_fonte = QComboBox()
        hbox_fonte.addWidget(lbl_fonte)
        hbox_fonte.addWidget(self.combo_fonte)
        layout.addLayout(hbox_fonte)

        hbox_buttons = QHBoxLayout()
        self.btn_ler_foto = QPushButton("Ler Dados da Foto")
        self.btn_conv_coord = QPushButton("Converter Coordenada")
        hbox_buttons.addWidget(self.btn_ler_foto)
        hbox_buttons.addWidget(self.btn_conv_coord)
        layout.addLayout(hbox_buttons)

    def _create_pin_button(self, field_key: str, field_label: str) -> PinButton:
        """Cria e registra um botão de pin checkable para o campo informado."""
        pin = PinButton(field_label, self)
        self.pin_buttons[field_key] = pin
        return pin

    def _with_pin(self, widget: QWidget, field_key: str, field_label: str) -> QHBoxLayout:
        """Retorna um layout horizontal com o widget e seu botão de pin."""
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        row.addWidget(widget, 1)
        row.addWidget(self._create_pin_button(field_key, field_label))
        return row

    def is_pinned(self, field_key: str) -> bool:
        """Indica se o campo está atualmente fixado pelo botão de pin."""
        pin = self.pin_buttons.get(field_key)
        return pin.isChecked() if pin is not None else False

    def get_pinned_data(self) -> dict:
        """Retorna apenas as chaves de get_data() pertencentes aos campos fixados."""
        full_data = self.get_data()
        mapping = {
            "obra": ("obra_idx", "obra_text"),
            "servico": ("servico_idx", "servico_text"),
            "utm": ("utm",),
            "estaca": ("estaca", "estaca_adjust"),
            "lado": ("lado_idx", "lado_text"),
            "show_date": ("show_date",),
        }
        pinned = {}
        for field_key, data_keys in mapping.items():
            if self.is_pinned(field_key):
                for key in data_keys:
                    pinned[key] = full_data[key]
        return pinned

    def _connect_signals(self):
        for combo in [self.combo_obra, self.combo_servico, self.combo_lado, self.combo_mes]:
            combo.currentIndexChanged.connect(self._emit_data_changed)
        for edit in [self.edit_utm, self.edit_estaca, self.edit_dia, self.edit_ano]:
            edit.textChanged.connect(self._emit_data_changed)
        self.check_data.toggled.connect(self._emit_data_changed)
        self.edit_obs.textChanged.connect(self._emit_data_changed)
        self.combo_fonte.currentIndexChanged.connect(self._emit_data_changed)
        self.estaca_adjust.adjustment_changed.connect(self._emit_data_changed)

        self.btn_buscar_utm.clicked.connect(self._on_buscar_utm)
        self.btn_conv_coord.clicked.connect(self._on_converter_coordenada)
        self.btn_ler_foto.clicked.connect(self._on_ler_foto)

    def _populate_fonts(self):
        araboto_family = FontManager.load_araboto_font()
        font_db = QFontDatabase()
        families = font_db.families()

        if araboto_family and araboto_family not in families:
            self.combo_fonte.addItem(araboto_family)

        self.combo_fonte.addItems(families)

        if araboto_family:
            idx = self.combo_fonte.findText(araboto_family)
            if idx >= 0:
                self.combo_fonte.setCurrentIndex(idx)
        else:
            idx = self.combo_fonte.findText("Arial")
            if idx >= 0:
                self.combo_fonte.setCurrentIndex(idx)

    def _load_values_from_config(self):
        self.combo_obra.setCurrentIndex(self.config.get("obra_idx", 0))
        self.combo_servico.setCurrentIndex(self.config.get("servico_idx", 0))
        self.edit_utm.setText(self.config.get("last_utm", ""))
        self.edit_estaca.setText(self.config.get("estaca", ""))
        idx = self.combo_lado.findText(self.config.get("lado", "D"))
        if idx >= 0:
            self.combo_lado.setCurrentIndex(idx)
        self.edit_dia.setText(self.config.get("dia", ""))
        mes_str = str(self.config.get("mes_idx", 1)).zfill(2)
        idx = self.combo_mes.findText(mes_str)
        if idx >= 0:
            self.combo_mes.setCurrentIndex(idx)
        self.edit_ano.setText(self.config.get("ano", ""))
        self.check_data.setChecked(self.config.get("show_date", True))
        self.edit_obs.setPlainText(self.config.get("obs", ""))

    def _emit_data_changed(self):
        if not getattr(self, '_is_updating', False):
            self.data_changed.emit()

    def clear_fields(self):
        self._is_updating = True
        try:
            if not self.is_pinned("utm"):
                self.edit_utm.clear()
            if not self.is_pinned("estaca"):
                self.edit_estaca.clear()
                self.estaca_adjust.set_adjustment(0)
            self.edit_dia.clear()
            self.combo_mes.setCurrentIndex(0)
            self.edit_ano.clear()
            self.edit_obs.clear()
            if not self.is_pinned("obra"):
                self.combo_obra.setCurrentIndex(self.config.get("obra_idx", 0))
            if not self.is_pinned("servico"):
                self.combo_servico.setCurrentIndex(self.config.get("servico_idx", 0))
            if not self.is_pinned("lado"):
                lado_default = self.config.get("lado", "D")
                idx_lado = self.combo_lado.findText(lado_default)
                if idx_lado >= 0:
                    self.combo_lado.setCurrentIndex(idx_lado)
                else:
                    self.combo_lado.setCurrentIndex(0)
            if not self.is_pinned("show_date"):
                self.check_data.setChecked(self.config.get("show_date", True))
        finally:
            self._is_updating = False
        self.data_changed.emit()

    def get_data(self) -> dict:
        return {
            "obra_idx": self.combo_obra.currentIndex(),
            "obra_text": self.combo_obra.currentText(),
            "servico_idx": self.combo_servico.currentIndex(),
            "servico_text": self.combo_servico.currentText(),
            "utm": self.edit_utm.text(),
            "estaca": self.edit_estaca.text(),
            "lado_idx": self.combo_lado.currentIndex(),
            "lado_text": self.combo_lado.currentText(),
            "estaca_adjust": self.estaca_adjust.get_adjustment(),
            "dia": self.edit_dia.text(),
            "mes_idx": self.combo_mes.currentIndex(),
            "ano": self.edit_ano.text(),
            "show_date": self.check_data.isChecked(),
            "obs": self.edit_obs.toPlainText(),
            "fonte_idx": self.combo_fonte.currentIndex(),
            "fonte_text": self.combo_fonte.currentText()
        }

    def set_data(self, data: dict):
        if not data:
            self.clear_fields()
            return

        self._is_updating = True
        try:
            if not self.is_pinned("obra"):
                if "obra_idx" in data and 0 <= data["obra_idx"] < self.combo_obra.count():
                    self.combo_obra.setCurrentIndex(data["obra_idx"])
                elif "obra_text" in data:
                    idx = self.combo_obra.findText(data["obra_text"])
                    if idx >= 0:
                        self.combo_obra.setCurrentIndex(idx)

            if not self.is_pinned("servico"):
                if "servico_idx" in data and 0 <= data["servico_idx"] < self.combo_servico.count():
                    self.combo_servico.setCurrentIndex(data["servico_idx"])
                elif "servico_text" in data:
                    idx = self.combo_servico.findText(data["servico_text"])
                    if idx >= 0:
                        self.combo_servico.setCurrentIndex(idx)

            if not self.is_pinned("utm"):
                self.edit_utm.setText(data.get("utm", ""))
            if not self.is_pinned("estaca"):
                self.edit_estaca.setText(data.get("estaca", ""))

            if not self.is_pinned("lado"):
                if "lado_idx" in data and 0 <= data["lado_idx"] < self.combo_lado.count():
                    self.combo_lado.setCurrentIndex(data["lado_idx"])
                elif "lado_text" in data:
                    idx = self.combo_lado.findText(data["lado_text"])
                    if idx >= 0:
                        self.combo_lado.setCurrentIndex(idx)

            if not self.is_pinned("estaca"):
                self.estaca_adjust.set_adjustment(data.get("estaca_adjust", 0))
            self.edit_dia.setText(data.get("dia", ""))

            if "mes_idx" in data and 0 <= data["mes_idx"] < self.combo_mes.count():
                self.combo_mes.setCurrentIndex(data["mes_idx"])

            self.edit_ano.setText(data.get("ano", ""))

            if not self.is_pinned("show_date") and "show_date" in data:
                self.check_data.setChecked(bool(data["show_date"]))

            self.edit_obs.setPlainText(data.get("obs", ""))

            if "fonte_idx" in data and 0 <= data["fonte_idx"] < self.combo_fonte.count():
                self.combo_fonte.setCurrentIndex(data["fonte_idx"])
            elif "fonte_text" in data:
                idx = self.combo_fonte.findText(data["fonte_text"])
                if idx >= 0:
                    self.combo_fonte.setCurrentIndex(idx)
        finally:
            self._is_updating = False

        self.data_changed.emit()

    def _on_buscar_utm(self):
        obra = self.combo_obra.currentText()
        estaca = self.edit_estaca.text().strip()
        if not estaca:
            QMessageBox.warning(self, "Aviso", "Digite um número de estaca.")
            return

        reader = EstacasTXTReader()
        resultado = reader.buscar_utm(obra, estaca)
        if resultado:
            easting, northing, zone = resultado
            self.edit_utm.setText(f"{zone}M {easting} {northing}")
            self.data_changed.emit()
        else:
            QMessageBox.information(self, "Não encontrado",
                                    f"Estaca '{estaca}' não encontrada para a obra '{obra}'.")

    def _on_converter_coordenada(self):
        dialog = CoordinateConverterDialog(self)
        if dialog.exec():
            if hasattr(dialog, 'result_utm'):
                self.edit_utm.setText(dialog.result_utm)
                self.data_changed.emit()

    def _on_ler_foto(self):
        self.ler_foto_requested.emit()

    def fill_from_metadata(self, meta: dict):
        if not meta:
            self.clear_fields()
            return

        self._is_updating = True
        try:
            # Limpa campos dinâmicos previamente para não reter lixo de fotos anteriores
            if not self.is_pinned("utm"):
                self.edit_utm.clear()
            if not self.is_pinned("estaca"):
                self.edit_estaca.clear()
                self.estaca_adjust.set_adjustment(0)
            self.edit_dia.clear()
            self.combo_mes.setCurrentIndex(0)
            self.edit_ano.clear()
            self.edit_obs.clear()

            if not self.is_pinned("obra"):
                obra = meta.get("obra", "").upper()
                idx = self.combo_obra.findText(obra)
                if idx >= 0:
                    self.combo_obra.setCurrentIndex(idx)
                else:
                    self.combo_obra.setCurrentIndex(self.config.get("obra_idx", 0))

            if not self.is_pinned("servico"):
                servico = meta.get("servico", "").upper()
                idx = self.combo_servico.findText(servico)
                if idx < 0:
                    for i in range(self.combo_servico.count()):
                        item_text = self.combo_servico.itemText(i).upper()
                        if item_text in servico or servico in item_text:
                            idx = i
                            break
                if idx >= 0:
                    self.combo_servico.setCurrentIndex(idx)
                else:
                    self.combo_servico.setCurrentIndex(self.config.get("servico_idx", 0))

            if not self.is_pinned("estaca"):
                self.edit_estaca.setText(meta.get("estaca", ""))

            if not self.is_pinned("lado"):
                lado = meta.get("lado", "").upper()
                idx = self.combo_lado.findText(lado)
                if idx >= 0:
                    self.combo_lado.setCurrentIndex(idx)
                else:
                    idx_lado = self.combo_lado.findText(self.config.get("lado", "D"))
                    if idx_lado >= 0:
                        self.combo_lado.setCurrentIndex(idx_lado)

            if not self.is_pinned("utm"):
                self.edit_utm.setText(meta.get("utm", ""))

            data = meta.get("data", "")
            partes = data.split("/")
            if len(partes) == 3:
                self.edit_dia.setText(partes[0].strip())
                try:
                    mes = int(partes[1]) - 1
                    if 0 <= mes < 12:
                        self.combo_mes.setCurrentIndex(mes)
                except ValueError:
                    pass
                self.edit_ano.setText(partes[2].strip())

            if meta.get("extra"):
                self.edit_obs.setPlainText(meta.get("extra"))
        finally:
            self._is_updating = False

        self.data_changed.emit()

    def get_estaca_adjustment(self):
        return self.estaca_adjust.get_adjustment()

    def build_legend_text(self, data: dict = None):
        if data is not None:
            linha_coord = data.get("utm", "")
            estaca_orig = data.get("estaca", "")
            ajuste = data.get("estaca_adjust", 0)
            estaca_final = EstacaAdjuster.apply_adjustment_to_text(estaca_orig, ajuste)

            show_date = data.get("show_date", True)
            if show_date:
                mes_idx = data.get("mes_idx", 0)
                mes_str = f"{mes_idx + 1:02d}"
                linha_data = f"{data.get('dia', '')}/{mes_str}/{data.get('ano', '')}"
            else:
                linha_data = " "

            obra = data.get("obra_text", "")
            lado = data.get("lado_text", "")
            servico = data.get("servico_text", "")
            obs = data.get("obs", "").strip()
        else:
            linha_coord = self.edit_utm.text()
            estaca_original = self.edit_estaca.text()
            ajuste = self.get_estaca_adjustment()
            estaca_final = EstacaAdjuster.apply_adjustment_to_text(estaca_original, ajuste)

            if self.check_data.isChecked():
                linha_data = f"{self.edit_dia.text()}/{self.combo_mes.currentText()}/{self.edit_ano.text()}"
            else:
                linha_data = " "

            obra = self.combo_obra.currentText()
            lado = self.combo_lado.currentText()
            servico = self.combo_servico.currentText()
            obs = self.edit_obs.toPlainText().strip()

        texto = (
            linha_coord + "\r"
            "BR-319/AM\r"
            f"{obra}\r"
            f"ESTACA: {estaca_final}\r"
            f"LADO: {lado}\r"
            f"SERVIÇO: {servico}\r"
            f"{linha_data}"
        )

        if obs:
            texto += "\r" + obs

        return texto

    def get_selected_font(self):
        return self.combo_fonte.currentText()