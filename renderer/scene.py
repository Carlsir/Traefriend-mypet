import numpy as np
from OpenGL.GL import *
from OpenGL.GLU import *
from loguru import logger
from typing import Optional, List
from dataclasses import dataclass, field


@dataclass
class Camera:
    position: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 3.0]))
    target: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 0.0]))
    up: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0]))
    fov: float = 45.0
    near: float = 0.1
    far: float = 100.0
    
    def get_view_matrix(self) -> np.ndarray:
        forward = self.target - self.position
        forward = forward / np.linalg.norm(forward)
        
        right = np.cross(forward, self.up)
        right = right / np.linalg.norm(right)
        
        up = np.cross(right, forward)
        
        view = np.eye(4, dtype=np.float32)
        view[0, :3] = right
        view[1, :3] = up
        view[2, :3] = -forward
        view[0, 3] = -np.dot(right, self.position)
        view[1, 3] = -np.dot(up, self.position)
        view[2, 3] = np.dot(forward, self.position)
        
        return view
    
    def get_projection_matrix(self, aspect: float) -> np.ndarray:
        proj = np.zeros((4, 4), dtype=np.float32)
        f = 1.0 / np.tan(np.radians(self.fov / 2.0))
        
        proj[0, 0] = f / aspect
        proj[1, 1] = f
        proj[2, 2] = (self.far + self.near) / (self.near - self.far)
        proj[2, 3] = (2.0 * self.far * self.near) / (self.near - self.far)
        proj[3, 2] = -1.0
        
        return proj


@dataclass
class Light:
    position: np.ndarray = field(default_factory=lambda: np.array([5.0, 5.0, 5.0]))
    color: np.ndarray = field(default_factory=lambda: np.array([1.0, 1.0, 1.0]))
    intensity: float = 1.0
    ambient: float = 0.2


class Mesh:
    def __init__(self):
        self.vao = None
        self.vbo = None
        self.ebo = None
        self.vertex_count = 0
        self.index_count = 0
        self.mode = GL_TRIANGLES
        
    def setup(self, vertices: np.ndarray, indices: np.ndarray = None, 
              colors: np.ndarray = None, normals: np.ndarray = None,
              tex_coords: np.ndarray = None):
        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)
        
        self.vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
        
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)
        glEnableVertexAttribArray(0)
        self.vertex_count = len(vertices) // 3
        
        if colors is not None:
            color_vbo = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, color_vbo)
            glBufferData(GL_ARRAY_BUFFER, colors.nbytes, colors, GL_STATIC_DRAW)
            glVertexAttribPointer(1, 4, GL_FLOAT, GL_FALSE, 0, None)
            glEnableVertexAttribArray(1)
            
        if normals is not None:
            normal_vbo = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, normal_vbo)
            glBufferData(GL_ARRAY_BUFFER, normals.nbytes, normals, GL_STATIC_DRAW)
            glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, 0, None)
            glEnableVertexAttribArray(2)
            
        if indices is not None:
            self.ebo = glGenBuffers(1)
            glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.ebo)
            glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
            self.index_count = len(indices)
            
        glBindVertexArray(0)
        
    def render(self):
        if self.vao is None:
            return
            
        glBindVertexArray(self.vao)
        
        if self.index_count > 0:
            glDrawElements(self.mode, self.index_count, GL_UNSIGNED_INT, None)
        else:
            glDrawArrays(self.mode, 0, self.vertex_count)
            
        glBindVertexArray(0)
        
    def cleanup(self):
        if self.vao is not None:
            glDeleteVertexArrays(1, [self.vao])
        if self.vbo is not None:
            glDeleteBuffers(1, [self.vbo])
        if self.ebo is not None:
            glDeleteBuffers(1, [self.ebo])


class Model:
    def __init__(self, name: str = "model"):
        self.name = name
        self.meshes: List[Mesh] = []
        self.position = np.array([0.0, 0.0, 0.0])
        self.rotation = np.array([0.0, 0.0, 0.0])
        self.scale = np.array([1.0, 1.0, 1.0])
        
    def get_model_matrix(self) -> np.ndarray:
        model = np.eye(4, dtype=np.float32)
        
        model[0, 3] = self.position[0]
        model[1, 3] = self.position[1]
        model[2, 3] = self.position[2]
        
        return model
        
    def render(self):
        for mesh in self.meshes:
            mesh.render()
            
    def cleanup(self):
        for mesh in self.meshes:
            mesh.cleanup()


class Scene:
    def __init__(self):
        self.camera = Camera()
        self.lights: List[Light] = [Light()]
        self.models: List[Model] = []
        self._aspect_ratio = 1.0
        self._default_mesh: Optional[Mesh] = None
        self._shader_program = None
        self._time = 0.0
        
    def set_aspect_ratio(self, ratio: float):
        self._aspect_ratio = ratio
        
    def add_model(self, model: Model):
        self.models.append(model)
        
    def add_default_mesh(self, vertices: np.ndarray, indices: np.ndarray, colors: np.ndarray):
        self._default_mesh = Mesh()
        self._default_mesh.setup(vertices, indices, colors)
        
    def render(self):
        self._setup_default_shader()
        
        if self._shader_program:
            glUseProgram(self._shader_program)
            
            view = self.camera.get_view_matrix()
            proj = self.camera.get_projection_matrix(self._aspect_ratio)
            
            glUniformMatrix4fv(
                glGetUniformLocation(self._shader_program, "view"),
                1, GL_FALSE, view.flatten()
            )
            glUniformMatrix4fv(
                glGetUniformLocation(self._shader_program, "projection"),
                1, GL_FALSE, proj.flatten()
            )
            
            model = np.eye(4, dtype=np.float32)
            glUniformMatrix4fv(
                glGetUniformLocation(self._shader_program, "model"),
                1, GL_FALSE, model.flatten()
            )
            
            if self.lights:
                light = self.lights[0]
                glUniform3fv(
                    glGetUniformLocation(self._shader_program, "lightPos"),
                    1, light.position
                )
                glUniform3fv(
                    glGetUniformLocation(self._shader_program, "lightColor"),
                    1, light.color
                )
                glUniform1f(
                    glGetUniformLocation(self._shader_program, "ambientStrength"),
                    light.ambient
                )
            
        if self._default_mesh:
            self._default_mesh.render()
            
        for model in self.models:
            model.render()
            
        glUseProgram(0)
        
    def _setup_default_shader(self):
        if self._shader_program is not None:
            return
            
        vertex_shader = """
        #version 330 core
        layout (location = 0) in vec3 aPos;
        layout (location = 1) in vec4 aColor;
        layout (location = 2) in vec3 aNormal;
        
        out vec4 vertexColor;
        out vec3 FragPos;
        out vec3 Normal;
        
        uniform mat4 model;
        uniform mat4 view;
        uniform mat4 projection;
        
        void main()
        {
            gl_Position = projection * view * model * vec4(aPos, 1.0);
            vertexColor = aColor;
            FragPos = vec3(model * vec4(aPos, 1.0));
            Normal = mat3(transpose(inverse(model))) * aNormal;
        }
        """
        
        fragment_shader = """
        #version 330 core
        in vec4 vertexColor;
        in vec3 FragPos;
        in vec3 Normal;
        
        out vec4 FragColor;
        
        uniform vec3 lightPos;
        uniform vec3 lightColor;
        uniform float ambientStrength;
        
        void main()
        {
            vec3 ambient = ambientStrength * lightColor;
            
            vec3 norm = normalize(Normal);
            vec3 lightDir = normalize(lightPos - FragPos);
            float diff = max(dot(norm, lightDir), 0.0);
            vec3 diffuse = diff * lightColor;
            
            vec3 result = (ambient + diffuse) * vertexColor.rgb;
            FragColor = vec4(result, vertexColor.a);
        }
        """
        
        vs = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(vs, vertex_shader)
        glCompileShader(vs)
        
        if glGetShaderiv(vs, GL_COMPILE_STATUS) != GL_TRUE:
            logger.error(f"Vertex shader error: {glGetShaderInfoLog(vs).decode()}")
            return
            
        fs = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(fs, fragment_shader)
        glCompileShader(fs)
        
        if glGetShaderiv(fs, GL_COMPILE_STATUS) != GL_TRUE:
            logger.error(f"Fragment shader error: {glGetShaderInfoLog(fs).decode()}")
            glDeleteShader(vs)
            return
            
        self._shader_program = glCreateProgram()
        glAttachShader(self._shader_program, vs)
        glAttachShader(self._shader_program, fs)
        glLinkProgram(self._shader_program)
        
        if glGetProgramiv(self._shader_program, GL_LINK_STATUS) != GL_TRUE:
            logger.error(f"Shader program error: {glGetProgramInfoLog(self._shader_program).decode()}")
            glDeleteShader(vs)
            glDeleteShader(fs)
            self._shader_program = None
            return
            
        glDeleteShader(vs)
        glDeleteShader(fs)
        
        logger.info("Default shader compiled successfully")
        
    def cleanup(self):
        if self._default_mesh:
            self._default_mesh.cleanup()
        for model in self.models:
            model.cleanup()
        if self._shader_program:
            glDeleteProgram(self._shader_program)
