import asyncio
from typing import AsyncIterator, Optional, Dict, Any, List, Callable
from dataclasses import dataclass, field
from enum import Enum
from loguru import logger

from ..llm.base import LLMProvider
from .prompts import PromptManager
from .tools import ToolRegistry
from .context import ContextManager


class AgentState(Enum):
    IDLE = "idle"
    THINKING = "thinking"
    EXECUTING = "executing"
    SPEAKING = "speaking"
    ERROR = "error"


@dataclass
class AgentResponse:
    content: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    should_speak: bool = True
    mood: Optional[str] = None


class Agent:
    def __init__(self, llm_provider: LLMProvider, config: dict):
        self._llm = llm_provider
        self._config = config
        self._state = AgentState.IDLE
        
        self._prompt_manager = PromptManager(config)
        self._tool_registry = ToolRegistry()
        self._context_manager = ContextManager(config)
        
        self._on_state_change: Optional[Callable] = None
        self._on_response: Optional[Callable] = None
        self._interrupt_flag = False
        
    def set_state_callback(self, callback: Callable):
        self._on_state_change = callback
        
    def set_response_callback(self, callback: Callable):
        self._on_response = callback
        
    def register_tool(self, name: str, func: Callable, description: str, 
                      parameters: Dict[str, Any]):
        self._tool_registry.register(name, func, description, parameters)
        
    async def process_input(self, user_input: str, is_voice: bool = False) -> AgentResponse:
        self._set_state(AgentState.THINKING)
        self._interrupt_flag = False
        
        try:
            await self._context_manager.add_message("user", user_input)
            
            messages = await self._build_messages()
            tools = self._tool_registry.get_tool_definitions()
            
            response = AgentResponse(content="", tool_calls=[])
            accumulated_content = ""
            
            async for chunk in self._llm.chat(messages, tools=tools, stream=True):
                if self._interrupt_flag:
                    logger.info("Agent processing interrupted")
                    break
                    
                if chunk.get("type") == "content":
                    accumulated_content += chunk.get("text", "")
                    if self._on_response:
                        await self._on_response(chunk.get("text", ""), is_partial=True)
                        
                elif chunk.get("type") == "tool_call":
                    response.tool_calls.append(chunk.get("tool_call", {}))
                    
            response.content = accumulated_content
            
            if response.tool_calls and not self._interrupt_flag:
                self._set_state(AgentState.EXECUTING)
                tool_results = await self._execute_tools(response.tool_calls)
                
                messages.append({
                    "role": "assistant",
                    "content": accumulated_content,
                    "tool_calls": response.tool_calls
                })
                
                for result in tool_results:
                    messages.append({
                        "role": "tool",
                        "content": result["content"],
                        "tool_call_id": result["tool_call_id"]
                    })
                    
                self._set_state(AgentState.THINKING)
                final_content = ""
                
                async for chunk in self._llm.chat(messages, tools=tools, stream=True):
                    if self._interrupt_flag:
                        break
                    if chunk.get("type") == "content":
                        final_content += chunk.get("text", "")
                        if self._on_response:
                            await self._on_response(chunk.get("text", ""), is_partial=True)
                            
                response.content = final_content
                
            await self._context_manager.add_message("assistant", response.content)
            
            response.mood = self._detect_mood(response.content)
            
            self._set_state(AgentState.IDLE)
            return response
            
        except Exception as e:
            logger.error(f"Agent error: {e}")
            self._set_state(AgentState.ERROR)
            return AgentResponse(content=f"抱歉，出现了一些问题：{str(e)}", should_speak=True)
            
    async def _build_messages(self) -> List[Dict[str, Any]]:
        system_prompt = self._prompt_manager.get_system_prompt()
        
        conversation_history = await self._context_manager.get_recent_messages(20)
        
        relevant_memories = await self._context_manager.retrieve_relevant_memories(
            conversation_history[-1]["content"] if conversation_history else ""
        )
        
        messages = [{"role": "system", "content": system_prompt}]
        
        if relevant_memories:
            memory_context = "相关记忆：\n" + "\n".join(
                f"- {m['content']}" for m in relevant_memories[:5]
            )
            messages.append({"role": "system", "content": memory_context})
            
        messages.extend(conversation_history)
        
        return messages
        
    async def _execute_tools(self, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        results = []
        
        for tool_call in tool_calls:
            tool_name = tool_call.get("function", {}).get("name", "")
            arguments = tool_call.get("function", {}).get("arguments", {})
            tool_call_id = tool_call.get("id", "")
            
            try:
                result = await self._tool_registry.execute(tool_name, arguments)
                results.append({
                    "tool_call_id": tool_call_id,
                    "content": str(result)
                })
                logger.info(f"Tool executed: {tool_name} -> {result}")
            except Exception as e:
                error_msg = f"工具执行错误: {str(e)}"
                results.append({
                    "tool_call_id": tool_call_id,
                    "content": error_msg
                })
                logger.error(f"Tool execution error: {tool_name} - {e}")
                
        return results
        
    def _detect_mood(self, text: str) -> str:
        text_lower = text.lower()
        
        happy_keywords = ["开心", "高兴", "快乐", "太好了", "哈哈", "😊", "😄"]
        sad_keywords = ["难过", "伤心", "抱歉", "对不起", "😢", "😭"]
        excited_keywords = ["太棒", "太厉害", "哇", "惊喜", "🤩"]
        curious_keywords = ["为什么", "怎么", "什么", "？", "呢"]
        
        for kw in happy_keywords:
            if kw in text_lower:
                return "happy"
        for kw in sad_keywords:
            if kw in text_lower:
                return "sad"
        for kw in excited_keywords:
            if kw in text_lower:
                return "excited"
        for kw in curious_keywords:
            if kw in text_lower:
                return "curious"
                
        return "calm"
        
    def _set_state(self, state: AgentState):
        self._state = state
        if self._on_state_change:
            self._on_state_change(state)
            
    def get_state(self) -> AgentState:
        return self._state
        
    def interrupt(self):
        self._interrupt_flag = True
        self._set_state(AgentState.IDLE)
        
    async def generate_greeting(self) -> str:
        from datetime import datetime
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            greeting = "早上好"
        elif 12 <= hour < 18:
            greeting = "下午好"
        else:
            greeting = "晚上好"
            
        pet_name = self._config.get("pet", {}).get("name", "小星")
        return f"{greeting}！我是{pet_name}，有什么可以帮你的吗？"
