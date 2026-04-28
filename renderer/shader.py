from pathlib import Path
from typing import Dict, Optional
from OpenGL.GL import *
from loguru import logger


class Shader:
    def __init__(self, name: str):
        self.name = name
        self.program = None
        self._uniforms: Dict[str, int] = {}
        
    def load_from_files(self, vertex_path: str, fragment_path: str):
        v_path = Path(vertex_path)
        f_path = Path(fragment_path)
        
        if not v_path.exists() or not f_path.exists():
            logger.warning(f"Shader files not found: {vertex_path}, {fragment_path}")
            return False
            
        vertex_source = v_path.read_text(encoding='utf-8')
        fragment_source = f_path.read_text(encoding='utf-8')
        
        return self.compile(vertex_source, fragment_source)
        
    def compile(self, vertex_source: str, fragment_source: str) -> bool:
        vertex_shader = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(vertex_shader, vertex_source)
        glCompileShader(vertex_shader)
        
        if glGetShaderiv(vertex_shader, GL_COMPILE_STATUS) != GL_TRUE:
            error = glGetShaderInfoLog(vertex_shader).decode()
            logger.error(f"Vertex shader compilation error ({self.name}): {error}")
            glDeleteShader(vertex_shader)
            return False
            
        fragment_shader = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(fragment_shader, fragment_source)
        glCompileShader(fragment_shader)
        
        if glGetShaderiv(fragment_shader, GL_COMPILE_STATUS) != GL_TRUE:
            error = glGetShaderInfoLog(fragment_shader).decode()
            logger.error(f"Fragment shader compilation error ({self.name}): {error}")
            glDeleteShader(vertex_shader)
            glDeleteShader(fragment_shader)
            return False
            
        self.program = glCreateProgram()
        glAttachShader(self.program, vertex_shader)
        glAttachShader(self.program, fragment_shader)
        glLinkProgram(self.program)
        
        if glGetProgramiv(self.program, GL_LINK_STATUS) != GL_TRUE:
            error = glGetProgramInfoLog(self.program).decode()
            logger.error(f"Shader program linking error ({self.name}): {error}")
            glDeleteShader(vertex_shader)
            glDeleteShader(fragment_shader)
            glDeleteProgram(self.program)
            self.program = None
            return False
            
        glDeleteShader(vertex_shader)
        glDeleteShader(fragment_shader)
        
        logger.info(f"Shader compiled successfully: {self.name}")
        return True
        
    def use(self):
        if self.program:
            glUseProgram(self.program)
            
    def unuse(self):
        glUseProgram(0)
        
    def get_uniform_location(self, name: str) -> int:
        if name not in self._uniforms:
            self._uniforms[name] = glGetUniformLocation(self.program, name)
        return self._uniforms[name]
        
    def set_uniform_matrix4(self, name: str, matrix):
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniformMatrix4fv(loc, 1, GL_FALSE, matrix)
            
    def set_uniform_vec3(self, name: str, value):
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform3fv(loc, 1, value)
            
    def set_uniform_vec4(self, name: str, value):
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform4fv(loc, 1, value)
            
    def set_uniform_float(self, name: str, value: float):
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform1f(loc, value)
            
    def set_uniform_int(self, name: str, value: int):
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform1i(loc, value)
            
    def cleanup(self):
        if self.program:
            glDeleteProgram(self.program)
            self.program = None


class ShaderManager:
    TOON_VERTEX = """
#version 330 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec4 aColor;
layout (location = 2) in vec3 aNormal;

out vec4 vertexColor;
out vec3 FragPos;
out vec3 Normal;
out vec2 UV;

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
uniform float time;

void main()
{
    gl_Position = projection * view * model * vec4(aPos, 1.0);
    vertexColor = aColor;
    FragPos = vec3(model * vec4(aPos, 1.0));
    Normal = mat3(transpose(inverse(model))) * aNormal;
    UV = aPos.xz;
}
"""
    
    TOON_FRAGMENT = """
#version 330 core
in vec4 vertexColor;
in vec3 FragPos;
in vec3 Normal;
in vec2 UV;

out vec4 FragColor;

uniform vec3 lightPos;
uniform vec3 viewPos;
uniform vec3 lightColor;
uniform float ambientStrength;
uniform float outlineThickness;
uniform vec3 outlineColor;

void main()
{
    vec3 norm = normalize(Normal);
    vec3 lightDir = normalize(lightPos - FragPos);
    
    float NdotL = dot(norm, lightDir);
    float intensity = smoothstep(0.0, 0.01, NdotL);
    
    float toonLevels[4] = float[4](0.8, 0.6, 0.4, 0.2);
    float toonColors[4] = float[4](1.0, 0.8, 0.6, 0.4);
    
    float toonIntensity = 0.4;
    for (int i = 0; i < 4; i++) {
        if (intensity > toonLevels[i]) {
            toonIntensity = toonColors[i];
            break;
        }
    }
    
    vec3 ambient = ambientStrength * lightColor;
    vec3 diffuse = toonIntensity * lightColor;
    
    vec3 viewDir = normalize(viewPos - FragPos);
    vec3 halfDir = normalize(lightDir + viewDir);
    float spec = pow(max(dot(norm, halfDir), 0.0), 32.0);
    vec3 specular = 0.3 * spec * lightColor;
    
    vec3 rim = vec3(0.0);
    float rimDot = 1.0 - max(dot(viewDir, norm), 0.0);
    rim = vec3(0.3, 0.4, 0.5) * pow(rimDot, 3.0);
    
    vec3 result = (ambient + diffuse + specular + rim) * vertexColor.rgb;
    FragColor = vec4(result, vertexColor.a);
}
"""
    
    PBR_VERTEX = """
#version 330 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec4 aColor;
layout (location = 2) in vec3 aNormal;
layout (location = 3) in vec2 aTexCoord;

out vec4 vertexColor;
out vec3 WorldPos;
out vec3 Normal;
out vec2 TexCoord;

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;

void main()
{
    gl_Position = projection * view * model * vec4(aPos, 1.0);
    vertexColor = aColor;
    WorldPos = vec3(model * vec4(aPos, 1.0));
    Normal = mat3(transpose(inverse(model))) * aNormal;
    TexCoord = aTexCoord;
}
"""
    
    PBR_FRAGMENT = """
#version 330 core
in vec4 vertexColor;
in vec3 WorldPos;
in vec3 Normal;
in vec2 TexCoord;

out vec4 FragColor;

uniform vec3 lightPos;
uniform vec3 viewPos;
uniform vec3 lightColor;
uniform float metallic;
uniform float roughness;
uniform float ao;

const float PI = 3.14159265359;

float DistributionGGX(vec3 N, vec3 H, float roughness)
{
    float a = roughness * roughness;
    float a2 = a * a;
    float NdotH = max(dot(N, H), 0.0);
    float NdotH2 = NdotH * NdotH;
    
    float num = a2;
    float denom = (NdotH2 * (a2 - 1.0) + 1.0);
    denom = PI * denom * denom;
    
    return num / denom;
}

float GeometrySchlickGGX(float NdotV, float roughness)
{
    float r = (roughness + 1.0);
    float k = (r * r) / 8.0;
    
    float num = NdotV;
    float denom = NdotV * (1.0 - k) + k;
    
    return num / denom;
}

float GeometrySmith(vec3 N, vec3 V, vec3 L, float roughness)
{
    float NdotV = max(dot(N, V), 0.0);
    float NdotL = max(dot(N, L), 0.0);
    float ggx2 = GeometrySchlickGGX(NdotV, roughness);
    float ggx1 = GeometrySchlickGGX(NdotL, roughness);
    
    return ggx1 * ggx2;
}

vec3 fresnelSchlick(float cosTheta, vec3 F0)
{
    return F0 + (1.0 - F0) * pow(clamp(1.0 - cosTheta, 0.0, 1.0), 5.0);
}

void main()
{
    vec3 N = normalize(Normal);
    vec3 V = normalize(viewPos - WorldPos);
    vec3 L = normalize(lightPos - WorldPos);
    vec3 H = normalize(V + L);
    
    vec3 albedo = vertexColor.rgb;
    vec3 F0 = vec3(0.04);
    F0 = mix(F0, albedo, metallic);
    
    float NDF = DistributionGGX(N, H, roughness);
    float G = GeometrySmith(N, V, L, roughness);
    vec3 F = fresnelSchlick(max(dot(H, V), 0.0), F0);
    
    vec3 kS = F;
    vec3 kD = vec3(1.0) - kS;
    kD *= 1.0 - metallic;
    
    vec3 numerator = NDF * G * F;
    float denominator = 4.0 * max(dot(N, V), 0.0) * max(dot(N, L), 0.0) + 0.0001;
    vec3 specular = numerator / denominator;
    
    float NdotL = max(dot(N, L), 0.0);
    vec3 Lo = (kD * albedo / PI + specular) * lightColor * NdotL;
    
    vec3 ambient = vec3(0.03) * albedo * ao;
    vec3 color = ambient + Lo;
    
    color = color / (color + vec3(1.0));
    color = pow(color, vec3(1.0/2.2));
    
    FragColor = vec4(color, vertexColor.a);
}
"""
    
    def __init__(self):
        self._shaders: Dict[str, Shader] = {}
        self._current_shader: Optional[str] = None
        
    def initialize(self):
        self._create_builtin_shaders()
        
    def _create_builtin_shaders(self):
        toon_shader = Shader("toon")
        if toon_shader.compile(self.TOON_VERTEX, self.TOON_FRAGMENT):
            self._shaders["toon"] = toon_shader
            
        pbr_shader = Shader("pbr")
        if pbr_shader.compile(self.PBR_VERTEX, self.PBR_FRAGMENT):
            self._shaders["pbr"] = pbr_shader
            
        logger.info(f"Shader manager initialized with {len(self._shaders)} shaders")
        
    def get_shader(self, name: str) -> Optional[Shader]:
        return self._shaders.get(name)
        
    def use_shader(self, name: str) -> bool:
        shader = self._shaders.get(name)
        if shader:
            shader.use()
            self._current_shader = name
            return True
        return False
        
    def cleanup(self):
        for shader in self._shaders.values():
            shader.cleanup()
        self._shaders.clear()
