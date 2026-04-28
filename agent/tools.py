import asyncio
from typing import Dict, Any, List, Callable, Optional
from dataclasses import dataclass, field
from loguru import logger
import json


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: Dict[str, Any]
    function: Callable
    requires_confirmation: bool = False


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}
        self._register_builtin_tools()
        
    def _register_builtin_tools(self):
        self.register(
            name="get_time",
            function=self._get_time,
            description="获取当前时间",
            parameters={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
        
        self.register(
            name="get_weather",
            function=self._get_weather,
            description="获取指定城市的天气信息",
            parameters={
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，如'北京'"
                    }
                },
                "required": ["city"]
            }
        )
        
        self.register(
            name="launch_app",
            function=self._launch_app,
            description="启动指定的应用程序",
            parameters={
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "应用名称，如'微信'、'QQ'、'浏览器'"
                    }
                },
                "required": ["app_name"]
            },
            requires_confirmation=True
        )
        
        self.register(
            name="open_url",
            function=self._open_url,
            description="在浏览器中打开指定网址",
            parameters={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要打开的网址"
                    }
                },
                "required": ["url"]
            }
        )
        
        self.register(
            name="search_web",
            function=self._search_web,
            description="在网络上搜索信息",
            parameters={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词"
                    }
                },
                "required": ["query"]
            }
        )
        
        self.register(
            name="set_reminder",
            function=self._set_reminder,
            description="设置提醒",
            parameters={
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "提醒内容"
                    },
                    "time": {
                        "type": "string",
                        "description": "提醒时间，如'14:30'或'明天上午9点'"
                    }
                },
                "required": ["content", "time"]
            }
        )
        
        self.register(
            name="play_music",
            function=self._play_music,
            description="播放音乐",
            parameters={
                "type": "object",
                "properties": {
                    "song_name": {
                        "type": "string",
                        "description": "歌曲名称"
                    },
                    "artist": {
                        "type": "string",
                        "description": "歌手名称（可选）"
                    }
                },
                "required": ["song_name"]
            }
        )
        
        self.register(
            name="control_volume",
            function=self._control_volume,
            description="控制系统音量",
            parameters={
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["up", "down", "mute", "unmute"],
                        "description": "音量操作：up增加, down减少, mute静音, unmute取消静音"
                    }
                },
                "required": ["action"]
            }
        )
        
    def register(self, name: str, function: Callable, description: str,
                 parameters: Dict[str, Any], requires_confirmation: bool = False):
        self._tools[name] = ToolDefinition(
            name=name,
            description=description,
            parameters=parameters,
            function=function,
            requires_confirmation=requires_confirmation
        )
        logger.debug(f"Tool registered: {name}")
        
    def unregister(self, name: str):
        if name in self._tools:
            del self._tools[name]
            logger.debug(f"Tool unregistered: {name}")
            
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.parameters
                }
            }
            for tool in self._tools.values()
        ]
        
    def get_tool(self, name: str) -> Optional[ToolDefinition]:
        return self._tools.get(name)
        
    def requires_confirmation(self, name: str) -> bool:
        tool = self._tools.get(name)
        return tool.requires_confirmation if tool else False
        
    async def execute(self, name: str, arguments: Dict[str, Any]) -> Any:
        tool = self._tools.get(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
            
        if asyncio.iscoroutinefunction(tool.function):
            return await tool.function(**arguments)
        else:
            return tool.function(**arguments)
            
    async def _get_time(self) -> str:
        from datetime import datetime
        now = datetime.now()
        weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        return f"现在是{now.strftime('%Y年%m月%d日')} {weekdays[now.weekday()]} {now.strftime('%H:%M:%S')}"
        
    async def _get_weather(self, city: str) -> str:
        return f"抱歉，天气查询功能需要配置API密钥。({city}的天气信息暂不可用)"
        
    async def _launch_app(self, app_name: str) -> str:
        app_paths = {
            "微信": "C:\\Program Files\\Tencent\\WeChat\\WeChat.exe",
            "QQ": "C:\\Program Files\\Tencent\\QQ\\Bin\\QQScLauncher.exe",
            "浏览器": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            "记事本": "notepad.exe",
            "计算器": "calc.exe",
            "画图": "mspaint.exe"
        }
        
        app_name_lower = app_name.lower()
        for name, path in app_paths.items():
            if app_name_lower in name.lower():
                try:
                    import subprocess
                    subprocess.Popen(path)
                    return f"已启动{name}"
                except Exception as e:
                    return f"启动{name}失败: {str(e)}"
                    
        return f"未找到应用: {app_name}"
        
    async def _open_url(self, url: str) -> str:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
            
        try:
            import webbrowser
            webbrowser.open(url)
            return f"已打开: {url}"
        except Exception as e:
            return f"打开网址失败: {str(e)}"
            
    async def _search_web(self, query: str) -> str:
        import urllib.parse
        encoded_query = urllib.parse.quote(query)
        url = f"https://www.baidu.com/s?wd={encoded_query}"
        
        try:
            import webbrowser
            webbrowser.open(url)
            return f"正在搜索: {query}"
        except Exception as e:
            return f"搜索失败: {str(e)}"
            
    async def _set_reminder(self, content: str, time: str) -> str:
        return f"已设置提醒: {time} - {content}（提醒功能需要心跳系统支持）"
        
    async def _play_music(self, song_name: str, artist: str = None) -> str:
        query = f"{song_name} {artist}" if artist else song_name
        return f"正在搜索: {query}（音乐播放功能需要配置音乐API）"
        
    async def _control_volume(self, action: str) -> str:
        try:
            if sys.platform == "win32":
                import subprocess
                if action == "up":
                    subprocess.run(["powershell", "-c", 
                        "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"])
                    return "音量已增加"
                elif action == "down":
                    subprocess.run(["powershell", "-c", 
                        "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"])
                    return "音量已减少"
                elif action == "mute":
                    subprocess.run(["powershell", "-c", 
                        "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"])
                    return "已静音"
                elif action == "unmute":
                    subprocess.run(["powershell", "-c", 
                        "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"])
                    return "已取消静音"
        except Exception as e:
            return f"音量控制失败: {str(e)}"
            
        return f"音量操作: {action}"
