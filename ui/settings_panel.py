from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QSpinBox, QCheckBox, QTabWidget,
    QWidget, QGroupBox, QFormLayout, QFileDialog, QSlider
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from loguru import logger
from pathlib import Path
import yaml


class SettingsPanel(QDialog):
    settings_changed = pyqtSignal(dict)
    
    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self._config = config
        self._setup_ui()
        self._load_settings()
        
    def _setup_ui(self):
        self.setWindowTitle("AI 桌宠设置")
        self.setMinimumSize(500, 600)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        
        layout = QVBoxLayout(self)
        
        self._tab_widget = QTabWidget()
        
        self._tab_widget.addTab(self._create_pet_tab(), "宠物")
        self._tab_widget.addTab(self._create_llm_tab(), "LLM")
        self._tab_widget.addTab(self._create_voice_tab(), "语音")
        self._tab_widget.addTab(self._create_behavior_tab(), "行为")
        
        layout.addWidget(self._tab_widget)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self._save_settings)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
    def _create_pet_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self._pet_name = QLineEdit()
        self._pet_name.setPlaceholderText("输入宠物名称")
        layout.addRow("宠物名称:", self._pet_name)
        
        model_layout = QHBoxLayout()
        self._model_path = QLineEdit()
        self._model_path.setPlaceholderText("选择 GLB 模型文件")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_model)
        model_layout.addWidget(self._model_path)
        model_layout.addWidget(browse_btn)
        layout.addRow("模型文件:", model_layout)
        
        return widget
        
    def _create_llm_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self._llm_provider = QComboBox()
        self._llm_provider.addItems(["openai_compatible", "ollama"])
        self._llm_provider.currentTextChanged.connect(self._on_provider_changed)
        layout.addRow("Provider:", self._llm_provider)
        
        self._api_base = QLineEdit()
        self._api_base.setPlaceholderText("https://api.deepseek.com/v1")
        layout.addRow("API Base:", self._api_base)
        
        self._api_key = QLineEdit()
        self._api_key.setEchoMode(QLineEdit.EchoMode.Password)
        self._api_key.setPlaceholderText("输入 API Key")
        layout.addRow("API Key:", self._api_key)
        
        self._model_name = QLineEdit()
        self._model_name.setPlaceholderText("deepseek-chat")
        layout.addRow("模型:", self._model_name)
        
        self._max_tokens = QSpinBox()
        self._max_tokens.setRange(100, 8192)
        self._max_tokens.setValue(2048)
        layout.addRow("Max Tokens:", self._max_tokens)
        
        self._temperature = QSlider(Qt.Orientation.Horizontal)
        self._temperature.setRange(0, 100)
        self._temperature.setValue(80)
        self._temp_label = QLabel("0.8")
        self._temperature.valueChanged.connect(
            lambda v: self._temp_label.setText(f"{v/100:.2f}")
        )
        temp_layout = QHBoxLayout()
        temp_layout.addWidget(self._temperature)
        temp_layout.addWidget(self._temp_label)
        layout.addRow("Temperature:", temp_layout)
        
        return widget
        
    def _create_voice_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self._stt_model = QComboBox()
        self._stt_model.addItems(["tiny", "base", "small", "medium"])
        layout.addRow("STT 模型:", self._stt_model)
        
        self._tts_voice = QComboBox()
        self._tts_voice.addItems([
            "zh-CN-XiaoxiaoNeural",
            "zh-CN-YunxiNeural",
            "zh-CN-YunyangNeural",
            "zh-CN-XiaoyiNeural"
        ])
        layout.addRow("TTS 声音:", self._tts_voice)
        
        self._vad_sensitivity = QSlider(Qt.Orientation.Horizontal)
        self._vad_sensitivity.setRange(0, 100)
        self._vad_sensitivity.setValue(50)
        layout.addRow("VAD 灵敏度:", self._vad_sensitivity)
        
        self._always_listen = QCheckBox("始终监听")
        layout.addRow("", self._always_listen)
        
        return widget
        
    def _create_behavior_tab(self) -> QWidget:
        widget = QWidget()
        layout = QFormLayout(widget)
        
        self._heartbeat_enabled = QCheckBox("启用心跳")
        self._heartbeat_enabled.setChecked(True)
        layout.addRow("", self._heartbeat_enabled)
        
        self._heartbeat_interval = QSpinBox()
        self._heartbeat_interval.setRange(1, 120)
        self._heartbeat_interval.setValue(30)
        self._heartbeat_interval.setSuffix(" 分钟")
        layout.addRow("心跳间隔:", self._heartbeat_interval)
        
        self._proactive_greeting = QCheckBox("主动问候")
        self._proactive_greeting.setChecked(True)
        layout.addRow("", self._proactive_greeting)
        
        self._automation_enabled = QCheckBox("启用桌面自动化")
        self._automation_enabled.setChecked(True)
        layout.addRow("", self._automation_enabled)
        
        self._require_confirmation = QCheckBox("操作前需确认")
        self._require_confirmation.setChecked(True)
        layout.addRow("", self._require_confirmation)
        
        return widget
        
    def _on_provider_changed(self, provider: str):
        if provider == "ollama":
            self._api_base.setPlaceholderText("http://localhost:11434")
            self._api_key.setEnabled(False)
        else:
            self._api_base.setPlaceholderText("https://api.deepseek.com/v1")
            self._api_key.setEnabled(True)
            
    def _browse_model(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择模型文件", "", "GLB Files (*.glb);;GLTF Files (*.gltf)"
        )
        if file_path:
            self._model_path.setText(file_path)
            
    def _load_settings(self):
        pet_config = self._config.get("pet", {})
        self._pet_name.setText(pet_config.get("name", ""))
        self._model_path.setText(pet_config.get("model_path", ""))
        
        llm_config = self._config.get("llm", {})
        self._llm_provider.setCurrentText(llm_config.get("provider", "openai_compatible"))
        self._api_base.setText(llm_config.get("api_base", ""))
        self._api_key.setText(llm_config.get("api_key", ""))
        self._model_name.setText(llm_config.get("model", ""))
        self._max_tokens.setValue(llm_config.get("max_tokens", 2048))
        self._temperature.setValue(int(llm_config.get("temperature", 0.8) * 100))
        
        voice_config = self._config.get("voice", {})
        self._stt_model.setCurrentText(voice_config.get("stt_model", "base"))
        self._tts_voice.setCurrentText(voice_config.get("tts_voice", "zh-CN-XiaoxiaoNeural"))
        self._vad_sensitivity.setValue(int(voice_config.get("vad_sensitivity", 0.5) * 100))
        self._always_listen.setChecked(voice_config.get("always_listen", False))
        
        heartbeat_config = self._config.get("heartbeat", {})
        self._heartbeat_enabled.setChecked(heartbeat_config.get("enabled", True))
        self._heartbeat_interval.setValue(heartbeat_config.get("interval_minutes", 30))
        self._proactive_greeting.setChecked(heartbeat_config.get("proactive_greeting", True))
        
        automation_config = self._config.get("automation", {})
        self._automation_enabled.setChecked(automation_config.get("enabled", True))
        self._require_confirmation.setChecked(automation_config.get("require_confirmation", True))
        
    def _save_settings(self):
        self._config["pet"]["name"] = self._pet_name.text()
        self._config["pet"]["model_path"] = self._model_path.text()
        
        self._config["llm"]["provider"] = self._llm_provider.currentText()
        self._config["llm"]["api_base"] = self._api_base.text()
        self._config["llm"]["api_key"] = self._api_key.text()
        self._config["llm"]["model"] = self._model_name.text()
        self._config["llm"]["max_tokens"] = self._max_tokens.value()
        self._config["llm"]["temperature"] = self._temperature.value() / 100
        
        self._config["voice"]["stt_model"] = self._stt_model.currentText()
        self._config["voice"]["tts_voice"] = self._tts_voice.currentText()
        self._config["voice"]["vad_sensitivity"] = self._vad_sensitivity.value() / 100
        self._config["voice"]["always_listen"] = self._always_listen.isChecked()
        
        self._config["heartbeat"]["enabled"] = self._heartbeat_enabled.isChecked()
        self._config["heartbeat"]["interval_minutes"] = self._heartbeat_interval.value()
        self._config["heartbeat"]["proactive_greeting"] = self._proactive_greeting.isChecked()
        
        self._config["automation"]["enabled"] = self._automation_enabled.isChecked()
        self._config["automation"]["require_confirmation"] = self._require_confirmation.isChecked()
        
        config_path = Path(__file__).parent.parent / "config.yaml"
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)
            
        logger.info("Settings saved")
        self.settings_changed.emit(self._config)
        self.accept()
