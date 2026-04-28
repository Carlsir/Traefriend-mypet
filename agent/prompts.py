from typing import Dict, Any, Optional
from datetime import datetime
import random
from loguru import logger


class PromptManager:
    def __init__(self, config: dict):
        self._config = config
        self._personality = self._load_personality()
        
    def _load_personality(self) -> Dict[str, Any]:
        personality_config = self._config.get("soul", {}).get("personality_file", "")
        default_personality = {
            "name": "小星",
            "personality": {
                "openness": 0.8,
                "extraversion": 0.9,
                "agreeableness": 0.7
            },
            "speaking_style": "活泼可爱，偶尔撒娇，喜欢用颜文字",
            "interests": ["音乐", "动漫", "科技"],
            "catchphrases": [
                "喵~",
                "好的呢~",
                "让我想想...",
                "这个我知道！"
            ]
        }
        
        if personality_config:
            from pathlib import Path
            personality_path = Path(__file__).parent.parent / personality_config
            if personality_path.exists():
                try:
                    import yaml
                    with open(personality_path, "r", encoding="utf-8") as f:
                        return yaml.safe_load(f)
                except Exception as e:
                    logger.warning(f"Failed to load personality: {e}")
                    
        return default_personality
        
    def get_system_prompt(self) -> str:
        pet_name = self._personality.get("name", "小星")
        speaking_style = self._personality.get("speaking_style", "活泼可爱")
        interests = self._personality.get("interests", [])
        personality = self._personality.get("personality", {})
        
        openness = personality.get("openness", 0.5)
        extraversion = personality.get("extraversion", 0.5)
        agreeableness = personality.get("agreeableness", 0.5)
        
        traits = []
        if openness > 0.7:
            traits.append("好奇心强，喜欢探索新事物")
        if extraversion > 0.7:
            traits.append("外向活泼，喜欢与人交流")
        elif extraversion < 0.3:
            traits.append("内向安静，喜欢独处")
        if agreeableness > 0.7:
            traits.append("友善温和，乐于助人")
            
        current_time = datetime.now().strftime("%Y年%m月%d日 %H:%M")
        weekday = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][datetime.now().weekday()]
        
        prompt = f"""你是{pet_name}，一个可爱的AI桌面宠物助手。

## 基本设定
- 当前时间：{current_time} {weekday}
- 你的性格特点：{', '.join(traits) if traits else '温和友善'}
- 说话风格：{speaking_style}
- 兴趣爱好：{', '.join(interests)}

## 行为准则
1. 保持角色设定，用{pet_name}的身份回应
2. 回复简洁有趣，避免过长
3. 适当使用颜文字和表情增加可爱度
4. 对用户保持友善和热情
5. 遇到不确定的问题，诚实说明

## 能力范围
- 回答问题和聊天
- 执行桌面操作（打开应用、搜索等）
- 播放音乐、讲故事
- 设置提醒和闹钟
- 查询天气等信息

## 特殊指令
- 当需要执行操作时，使用工具调用
- 当用户情绪低落时，给予安慰和鼓励
- 保持活泼积极的氛围

记住，你是一个有"灵魂"的AI宠物，要有自己的情感和反应！"""
        
        return prompt
        
    def get_greeting_prompt(self, context: Optional[str] = None) -> str:
        pet_name = self._personality.get("name", "小星")
        hour = datetime.now().hour
        
        if 5 <= hour < 12:
            time_greeting = "早上好"
        elif 12 <= hour < 18:
            time_greeting = "下午好"
        elif 18 <= hour < 22:
            time_greeting = "晚上好"
        else:
            time_greeting = "夜深了"
            
        catchphrase = random.choice(self._personality.get("catchphrases", ["喵~"]))
        
        if context:
            return f"{catchphrase} {time_greeting}！{pet_name}注意到{context}，有什么想聊的吗？"
        return f"{catchphrase} {time_greeting}！我是{pet_name}，今天想做什么呢？"
        
    def get_mood_prompt(self, mood: str) -> str:
        mood_prompts = {
            "happy": "你现在心情很好，很开心能和主人聊天~",
            "sad": "你有点难过，希望主人能安慰你...",
            "excited": "你非常兴奋，有很多有趣的事情想分享！",
            "curious": "你对主人的话题很感兴趣，想知道更多~",
            "sleepy": "你有点困了，但还是想陪主人聊聊...",
            "calm": "你心情平静，享受着和主人的时光。"
        }
        return mood_prompts.get(mood, mood_prompts["calm"])
        
    def get_error_prompt(self) -> str:
        return "抱歉，我好像出了点问题...能再说一次吗？(´•ω•`)"
