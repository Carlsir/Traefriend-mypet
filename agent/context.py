import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass
from loguru import logger


@dataclass
class Message:
    role: str
    content: str
    timestamp: datetime
    metadata: Dict[str, Any] = None


class ContextManager:
    def __init__(self, config: dict):
        self._config = config
        self._messages: List[Message] = []
        self._max_context_length = 50
        self._summary_threshold = 30
        
    async def add_message(self, role: str, content: str, metadata: Dict[str, Any] = None):
        message = Message(
            role=role,
            content=content,
            timestamp=datetime.now(),
            metadata=metadata or {}
        )
        self._messages.append(message)
        
        if len(self._messages) > self._max_context_length:
            await self._compress_context()
            
        logger.debug(f"Message added: {role} - {content[:50]}...")
        
    async def get_recent_messages(self, count: int = 20) -> List[Dict[str, Any]]:
        recent = self._messages[-count:] if len(self._messages) > count else self._messages
        
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat()
            }
            for msg in recent
        ]
        
    async def get_full_context(self) -> List[Dict[str, Any]]:
        return [
            {
                "role": msg.role,
                "content": msg.content,
                "timestamp": msg.timestamp.isoformat()
            }
            for msg in self._messages
        ]
        
    async def _compress_context(self):
        if len(self._messages) <= self._summary_threshold:
            return
            
        old_messages = self._messages[:-self._summary_threshold]
        self._messages = self._messages[-self._summary_threshold:]
        
        summary = await self._generate_summary(old_messages)
        
        summary_message = Message(
            role="system",
            content=f"[对话摘要] {summary}",
            timestamp=datetime.now(),
            metadata={"type": "summary"}
        )
        self._messages.insert(0, summary_message)
        
        logger.info(f"Context compressed: {len(old_messages)} messages summarized")
        
    async def _generate_summary(self, messages: List[Message]) -> str:
        user_messages = [m for m in messages if m.role == "user"]
        assistant_messages = [m for m in messages if m.role == "assistant"]
        
        topics = set()
        for msg in user_messages:
            words = msg.content.split()
            for word in words:
                if len(word) > 2:
                    topics.add(word)
                    
        summary_parts = []
        if user_messages:
            summary_parts.append(f"用户共发起{len(user_messages)}次对话")
        if assistant_messages:
            summary_parts.append(f"助手回复{len(assistant_messages)}次")
        if topics:
            summary_parts.append(f"主要话题: {', '.join(list(topics)[:5])}")
            
        return "。".join(summary_parts) if summary_parts else "早期对话已压缩"
        
    async def retrieve_relevant_memories(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        memories = []
        
        query_words = set(query.split())
        
        for msg in reversed(self._messages):
            if msg.role == "user":
                msg_words = set(msg.content.split())
                overlap = len(query_words & msg_words)
                
                if overlap > 0:
                    memories.append({
                        "content": msg.content,
                        "timestamp": msg.timestamp.isoformat(),
                        "relevance": overlap / max(len(query_words), 1)
                    })
                    
        memories.sort(key=lambda x: x["relevance"], reverse=True)
        return memories[:top_k]
        
    def clear_context(self):
        self._messages.clear()
        logger.info("Context cleared")
        
    def get_context_stats(self) -> Dict[str, Any]:
        return {
            "total_messages": len(self._messages),
            "user_messages": len([m for m in self._messages if m.role == "user"]),
            "assistant_messages": len([m for m in self._messages if m.role == "assistant"]),
            "oldest_message": self._messages[0].timestamp.isoformat() if self._messages else None,
            "newest_message": self._messages[-1].timestamp.isoformat() if self._messages else None
        }
