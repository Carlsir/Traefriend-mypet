import numpy as np
from PyQt6.QtWidgets import QOpenGLWidget
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QSurfaceFormat
from OpenGL.GL import *
from OpenGL.GLU import *
from loguru import logger

from .scene import Scene
from .model_loader import ModelLoader
from .animation import AnimationMixer


class GLWidget(QOpenGLWidget):
    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
        fmt.setAlphaBufferSize(8)
        fmt.setDepthBufferSize(24)
        fmt.setSamples(4)
        self.setFormat(fmt)
        
        self.scene = None
        self.model_loader = None
        self.animation_mixer = None
        self._is_initialized = False
        
        self._render_timer = QTimer(self)
        self._render_timer.timeout.connect(self.update)
        self._render_timer.start(16)
        
    def initializeGL(self):
        logger.info("Initializing OpenGL context...")
        
        glClearColor(0.0, 0.0, 0.0, 0.0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_MULTISAMPLE)
        
        glCullFace(GL_BACK)
        glEnable(GL_CULL_FACE)
        
        self.scene = Scene()
        self.model_loader = ModelLoader()
        self.animation_mixer = AnimationMixer()
        
        model_path = self.config.get("pet", {}).get("model_path", "")
        if model_path:
            self._load_model(model_path)
        else:
            self._create_default_model()
            
        self._is_initialized = True
        logger.info("OpenGL context initialized successfully")
        
    def _load_model(self, model_path: str):
        from pathlib import Path
        full_path = Path(__file__).parent.parent / model_path
        if full_path.exists():
            try:
                model = self.model_loader.load(str(full_path))
                self.scene.add_model(model)
                logger.info(f"Model loaded: {model_path}")
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
                self._create_default_model()
        else:
            logger.warning(f"Model file not found: {full_path}")
            self._create_default_model()
            
    def _create_default_model(self):
        vertices = np.array([
            -0.5, -0.5, 0.0,
             0.5, -0.5, 0.0,
             0.5,  0.5, 0.0,
            -0.5,  0.5, 0.0,
        ], dtype=np.float32)
        
        indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
        
        colors = np.array([
            1.0, 0.5, 0.8, 1.0,
            0.5, 1.0, 0.8, 1.0,
            0.8, 0.5, 1.0, 1.0,
            0.5, 0.8, 1.0, 1.0,
        ], dtype=np.float32)
        
        self.scene.add_default_mesh(vertices, indices, colors)
        logger.info("Default model created")
        
    def resizeGL(self, width: int, height: int):
        glViewport(0, 0, width, height)
        if self.scene:
            self.scene.set_aspect_ratio(width / height if height > 0 else 1.0)
            
    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        if self.scene:
            time = self._render_timer.remainingTime() / 1000.0 if self._render_timer.isActive() else 0.0
            self.scene.render()
            
    def cleanup(self):
        if self.scene:
            self.scene.cleanup()
        self._render_timer.stop()
