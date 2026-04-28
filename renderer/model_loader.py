import numpy as np
from pathlib import Path
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass
from loguru import logger

try:
    from pygltflib import GLTF2
    HAS_PYGLTFLIB = True
except ImportError:
    HAS_PYGLTFLIB = False

from OpenGL.GL import *

from .scene import Model, Mesh


@dataclass
class PrimitiveData:
    vertices: np.ndarray
    indices: np.ndarray = None
    normals: np.ndarray = None
    tex_coords: np.ndarray = None
    colors: np.ndarray = None
    material_index: int = -1


@dataclass
class AnimationData:
    name: str
    channels: List[dict]
    samplers: List[dict]


class ModelLoader:
    def __init__(self):
        self._loaded_models: Dict[str, Model] = {}
        
    def load(self, file_path: str) -> Model:
        path = Path(file_path)
        
        if file_path in self._loaded_models:
            return self._loaded_models[file_path]
            
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {file_path}")
            
        suffix = path.suffix.lower()
        
        if suffix in ['.glb', '.gltf']:
            model = self._load_gltf(file_path)
        else:
            raise ValueError(f"Unsupported model format: {suffix}")
            
        self._loaded_models[file_path] = model
        return model
        
    def _load_gltf(self, file_path: str) -> Model:
        if not HAS_PYGLTFLIB:
            logger.warning("pygltflib not installed, creating placeholder model")
            return self._create_placeholder_model()
            
        try:
            gltf = GLTF2().load(file_path)
            model = Model(name=Path(file_path).stem)
            
            binary_data = self._get_binary_data(gltf, file_path)
            
            for mesh_idx, gltf_mesh in enumerate(gltf.meshes):
                for prim_idx, primitive in enumerate(gltf_mesh.primitives):
                    prim_data = self._extract_primitive(gltf, primitive, binary_data)
                    if prim_data:
                        mesh = self._create_mesh(prim_data)
                        model.meshes.append(mesh)
                        
            logger.info(f"Loaded GLTF model: {file_path} with {len(model.meshes)} meshes")
            return model
            
        except Exception as e:
            logger.error(f"Failed to load GLTF: {e}")
            return self._create_placeholder_model()
            
    def _get_binary_data(self, gltf, file_path: str) -> bytes:
        if gltf.binary_blob is not None:
            return gltf.binary_blob
            
        if gltf.buffers and len(gltf.buffers) > 0:
            buffer = gltf.buffers[0]
            if buffer.uri:
                if buffer.uri.startswith('data:'):
                    import base64
                    data = buffer.uri.split(',')[1]
                    return base64.b64decode(data)
                else:
                    buffer_path = Path(file_path).parent / buffer.uri
                    if buffer_path.exists():
                        return buffer_path.read_bytes()
                        
        return b''
        
    def _extract_primitive(self, gltf, primitive, binary_data: bytes) -> Optional[PrimitiveData]:
        prim_data = PrimitiveData(
            vertices=np.array([], dtype=np.float32)
        )
        
        attributes = primitive.attributes
        
        if hasattr(attributes, 'POSITION') and attributes.POSITION is not None:
            accessor = gltf.accessors[attributes.POSITION]
            buffer_view = gltf.buffer_views[accessor.bufferView]
            
            offset = (buffer_view.byteOffset or 0) + (accessor.byteOffset or 0)
            count = accessor.count
            component_type = accessor.componentType
            type_str = accessor.type
            
            if type_str == 'VEC3':
                stride = buffer_view.byteStride if buffer_view.byteStride else 12
                vertices = []
                for i in range(count):
                    start = offset + i * stride
                    x = np.frombuffer(binary_data[start:start+4], dtype=np.float32)[0]
                    y = np.frombuffer(binary_data[start+4:start+8], dtype=np.float32)[0]
                    z = np.frombuffer(binary_data[start+8:start+12], dtype=np.float32)[0]
                    vertices.extend([x, y, z])
                prim_data.vertices = np.array(vertices, dtype=np.float32)
                
        if hasattr(attributes, 'NORMAL') and attributes.NORMAL is not None:
            accessor = gltf.accessors[attributes.NORMAL]
            buffer_view = gltf.buffer_views[accessor.bufferView]
            offset = (buffer_view.byteOffset or 0) + (accessor.byteOffset or 0)
            count = accessor.count
            stride = buffer_view.byteStride if buffer_view.byteStride else 12
            
            normals = []
            for i in range(count):
                start = offset + i * stride
                x = np.frombuffer(binary_data[start:start+4], dtype=np.float32)[0]
                y = np.frombuffer(binary_data[start+4:start+8], dtype=np.float32)[0]
                z = np.frombuffer(binary_data[start+8:start+12], dtype=np.float32)[0]
                normals.extend([x, y, z])
            prim_data.normals = np.array(normals, dtype=np.float32)
            
        if hasattr(attributes, 'TEXCOORD_0') and attributes.TEXCOORD_0 is not None:
            accessor = gltf.accessors[attributes.TEXCOORD_0]
            buffer_view = gltf.buffer_views[accessor.bufferView]
            offset = (buffer_view.byteOffset or 0) + (accessor.byteOffset or 0)
            count = accessor.count
            stride = buffer_view.byteStride if buffer_view.byteStride else 8
            
            tex_coords = []
            for i in range(count):
                start = offset + i * stride
                u = np.frombuffer(binary_data[start:start+4], dtype=np.float32)[0]
                v = np.frombuffer(binary_data[start+4:start+8], dtype=np.float32)[0]
                tex_coords.extend([u, v])
            prim_data.tex_coords = np.array(tex_coords, dtype=np.float32)
            
        if hasattr(attributes, 'COLOR_0') and attributes.COLOR_0 is not None:
            accessor = gltf.accessors[attributes.COLOR_0]
            buffer_view = gltf.buffer_views[accessor.bufferView]
            offset = (buffer_view.byteOffset or 0) + (accessor.byteOffset or 0)
            count = accessor.count
            type_str = accessor.type
            
            if type_str == 'VEC3':
                stride = buffer_view.byteStride if buffer_view.byteStride else 12
                colors = []
                for i in range(count):
                    start = offset + i * stride
                    r = np.frombuffer(binary_data[start:start+4], dtype=np.float32)[0]
                    g = np.frombuffer(binary_data[start+4:start+8], dtype=np.float32)[0]
                    b = np.frombuffer(binary_data[start+8:start+12], dtype=np.float32)[0]
                    colors.extend([r, g, b, 1.0])
                prim_data.colors = np.array(colors, dtype=np.float32)
            elif type_str == 'VEC4':
                stride = buffer_view.byteStride if buffer_view.byteStride else 16
                colors = []
                for i in range(count):
                    start = offset + i * stride
                    r = np.frombuffer(binary_data[start:start+4], dtype=np.float32)[0]
                    g = np.frombuffer(binary_data[start+4:start+8], dtype=np.float32)[0]
                    b = np.frombuffer(binary_data[start+8:start+12], dtype=np.float32)[0]
                    a = np.frombuffer(binary_data[start+12:start+16], dtype=np.float32)[0]
                    colors.extend([r, g, b, a])
                prim_data.colors = np.array(colors, dtype=np.float32)
                
        if primitive.indices is not None:
            accessor = gltf.accessors[primitive.indices]
            buffer_view = gltf.buffer_views[accessor.bufferView]
            offset = (buffer_view.byteOffset or 0) + (accessor.byteOffset or 0)
            count = accessor.count
            component_type = accessor.componentType
            
            if component_type == 5123:
                dtype = np.uint16
                bytes_per_index = 2
            elif component_type == 5125:
                dtype = np.uint32
                bytes_per_index = 4
            else:
                dtype = np.uint8
                bytes_per_index = 1
                
            indices_data = binary_data[offset:offset + count * bytes_per_index]
            prim_data.indices = np.frombuffer(indices_data, dtype=dtype).astype(np.uint32)
            
        if prim_data.colors is None and len(prim_data.vertices) > 0:
            vertex_count = len(prim_data.vertices) // 3
            prim_data.colors = np.tile([0.8, 0.6, 0.9, 1.0], vertex_count).astype(np.float32)
            
        return prim_data
        
    def _create_mesh(self, prim_data: PrimitiveData) -> Mesh:
        mesh = Mesh()
        mesh.setup(
            vertices=prim_data.vertices,
            indices=prim_data.indices,
            colors=prim_data.colors,
            normals=prim_data.normals,
            tex_coords=prim_data.tex_coords
        )
        return mesh
        
    def _create_placeholder_model(self) -> Model:
        model = Model(name="placeholder")
        
        segments = 32
        rings = 16
        radius = 0.5
        
        vertices = []
        normals = []
        
        for ring in range(rings + 1):
            phi = np.pi * ring / rings
            for seg in range(segments + 1):
                theta = 2.0 * np.pi * seg / segments
                
                x = radius * np.sin(phi) * np.cos(theta)
                y = radius * np.cos(phi)
                z = radius * np.sin(phi) * np.sin(theta)
                
                vertices.extend([x, y, z])
                normals.extend([x/radius, y/radius, z/radius])
                
        indices = []
        for ring in range(rings):
            for seg in range(segments):
                first = ring * (segments + 1) + seg
                second = first + segments + 1
                
                indices.extend([first, second, first + 1])
                indices.extend([second, second + 1, first + 1])
                
        vertex_count = len(vertices) // 3
        colors = np.tile([1.0, 0.7, 0.9, 1.0], vertex_count).astype(np.float32)
        
        mesh = Mesh()
        mesh.setup(
            vertices=np.array(vertices, dtype=np.float32),
            indices=np.array(indices, dtype=np.uint32),
            normals=np.array(normals, dtype=np.float32),
            colors=colors
        )
        
        model.meshes.append(mesh)
        return model
