import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from loguru import logger


class AnimationState(Enum):
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"


@dataclass
class AnimationChannel:
    target_node: str
    target_path: str
    keyframe_times: np.ndarray
    keyframe_values: np.ndarray
    interpolation: str = "LINEAR"


@dataclass
class AnimationClip:
    name: str
    duration: float
    channels: List[AnimationChannel] = field(default_factory=list)
    loop: bool = True
    speed: float = 1.0


@dataclass
class AnimationStateInstance:
    clip: AnimationClip
    current_time: float = 0.0
    state: AnimationState = AnimationState.STOPPED
    weight: float = 1.0
    loop_count: int = 0


class AnimationMixer:
    def __init__(self):
        self._clips: Dict[str, AnimationClip] = {}
        self._active_animations: Dict[str, AnimationStateInstance] = {}
        self._blend_duration: float = 0.3
        self._default_pose: Dict[str, np.ndarray] = {}
        
    def add_clip(self, clip: AnimationClip):
        self._clips[clip.name] = clip
        logger.debug(f"Animation clip added: {clip.name}")
        
    def create_clip_from_gltf(self, name: str, channels_data: List[dict], 
                               duration: float) -> AnimationClip:
        clip = AnimationClip(name=name, duration=duration)
        
        for ch_data in channels_data:
            channel = AnimationChannel(
                target_node=ch_data.get("target_node", ""),
                target_path=ch_data.get("target_path", ""),
                keyframe_times=np.array(ch_data.get("times", []), dtype=np.float32),
                keyframe_values=np.array(ch_data.get("values", []), dtype=np.float32),
                interpolation=ch_data.get("interpolation", "LINEAR")
            )
            clip.channels.append(channel)
            
        self.add_clip(clip)
        return clip
        
    def play(self, clip_name: str, loop: bool = True, speed: float = 1.0,
             blend: bool = True):
        if clip_name not in self._clips:
            logger.warning(f"Animation clip not found: {clip_name}")
            return
            
        clip = self._clips[clip_name]
        
        if blend and self._active_animations:
            for name, anim in list(self._active_animations.items()):
                if anim.state == AnimationState.PLAYING:
                    anim.weight = 0.0
                    
        state = AnimationStateInstance(
            clip=clip,
            state=AnimationState.PLAYING,
            loop=loop,
            weight=1.0
        )
        state.clip.loop = loop
        state.clip.speed = speed
        
        self._active_animations[clip_name] = state
        logger.debug(f"Playing animation: {clip_name}")
        
    def stop(self, clip_name: str = None):
        if clip_name:
            if clip_name in self._active_animations:
                self._active_animations[clip_name].state = AnimationState.STOPPED
                del self._active_animations[clip_name]
        else:
            self._active_animations.clear()
            
    def pause(self, clip_name: str):
        if clip_name in self._active_animations:
            self._active_animations[clip_name].state = AnimationState.PAUSED
            
    def resume(self, clip_name: str):
        if clip_name in self._active_animations:
            self._active_animations[clip_name].state = AnimationState.PLAYING
            
    def update(self, delta_time: float) -> Dict[str, Dict[str, np.ndarray]]:
        result: Dict[str, Dict[str, np.ndarray]] = {}
        
        to_remove = []
        
        for clip_name, anim_state in self._active_animations.items():
            if anim_state.state != AnimationState.PLAYING:
                continue
                
            anim_state.current_time += delta_time * anim_state.clip.speed
            
            if anim_state.current_time >= anim_state.clip.duration:
                if anim_state.clip.loop:
                    anim_state.current_time %= anim_state.clip.duration
                    anim_state.loop_count += 1
                else:
                    anim_state.current_time = anim_state.clip.duration
                    anim_state.state = AnimationState.STOPPED
                    to_remove.append(clip_name)
                    
            for channel in anim_state.clip.channels:
                node_name = channel.target_node
                path = channel.target_path
                
                if node_name not in result:
                    result[node_name] = {}
                    
                value = self._interpolate_channel(channel, anim_state.current_time)
                result[node_name][path] = value
                
        for clip_name in to_remove:
            del self._active_animations[clip_name]
            
        return result
        
    def _interpolate_channel(self, channel: AnimationChannel, time: float) -> np.ndarray:
        times = channel.keyframe_times
        values = channel.keyframe_values
        
        if len(times) == 0:
            return np.zeros(3)
            
        if len(times) == 1:
            return values[0] if len(values.shape) > 1 else values
            
        idx = np.searchsorted(times, time)
        
        if idx == 0:
            return values[0] if len(values.shape) > 1 else values
        if idx >= len(times):
            return values[-1] if len(values.shape) > 1 else values
            
        t0, t1 = times[idx - 1], times[idx]
        v0 = values[idx - 1] if len(values.shape) > 1 else values
        v1 = values[idx] if len(values.shape) > 1 else values
        
        alpha = (time - t0) / (t1 - t0) if t1 != t0 else 0.0
        
        if channel.interpolation == "STEP":
            return v0
        else:
            if len(v0.shape) == 0:
                return v0 * (1 - alpha) + v1 * alpha
            return v0 * (1 - alpha) + v1 * alpha
            
    def get_active_clips(self) -> List[str]:
        return [name for name, anim in self._active_animations.items() 
                if anim.state == AnimationState.PLAYING]
                
    def is_playing(self, clip_name: str = None) -> bool:
        if clip_name:
            return (clip_name in self._active_animations and 
                    self._active_animations[clip_name].state == AnimationState.PLAYING)
        return len(self.get_active_clips()) > 0


class AnimationBuilder:
    @staticmethod
    def create_idle_animation() -> AnimationClip:
        clip = AnimationClip(name="idle", duration=2.0, loop=True)
        
        times = np.array([0.0, 1.0, 2.0], dtype=np.float32)
        
        y_values = np.array([
            [0.0, 0.0, 0.0],
            [0.0, 0.02, 0.0],
            [0.0, 0.0, 0.0]
        ], dtype=np.float32)
        
        channel = AnimationChannel(
            target_node="root",
            target_path="translation",
            keyframe_times=times,
            keyframe_values=y_values,
            interpolation="LINEAR"
        )
        clip.channels.append(channel)
        
        return clip
        
    @staticmethod
    def create_bounce_animation() -> AnimationClip:
        clip = AnimationClip(name="bounce", duration=0.5, loop=False)
        
        times = np.array([0.0, 0.15, 0.3, 0.5], dtype=np.float32)
        
        y_values = np.array([
            [0.0, 0.0, 0.0],
            [0.0, 0.15, 0.0],
            [0.0, 0.0, 0.0],
            [0.0, 0.05, 0.0]
        ], dtype=np.float32)
        
        channel = AnimationChannel(
            target_node="root",
            target_path="translation",
            keyframe_times=times,
            keyframe_values=y_values,
            interpolation="LINEAR"
        )
        clip.channels.append(channel)
        
        return clip
        
    @staticmethod
    def create_wave_animation() -> AnimationClip:
        clip = AnimationClip(name="wave", duration=1.5, loop=False)
        
        times = np.array([0.0, 0.3, 0.6, 0.9, 1.2, 1.5], dtype=np.float32)
        
        rot_values = np.array([
            [0.0, 0.0, 0.0, 1.0],
            [0.0, 0.0, 0.3, 0.95],
            [0.0, 0.0, -0.3, 0.95],
            [0.0, 0.0, 0.3, 0.95],
            [0.0, 0.0, -0.3, 0.95],
            [0.0, 0.0, 0.0, 1.0]
        ], dtype=np.float32)
        
        channel = AnimationChannel(
            target_node="hand_R",
            target_path="rotation",
            keyframe_times=times,
            keyframe_values=rot_values,
            interpolation="LINEAR"
        )
        clip.channels.append(channel)
        
        return clip
