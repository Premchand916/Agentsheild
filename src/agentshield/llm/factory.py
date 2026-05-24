import httpx
import structlog
from typing import Any, List, Optional
from langchain_ollama import ChatOllama
from agentshield.config import settings

logger = structlog.get_logger()

class LLMFactory:
    """
    Factory to initialize chat model wrappers for different providers.
    Uses standard LangChain model interface where possible, or custom HTTP clients.
    """
    @staticmethod
    def get_chat_model(
        provider: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.0
    ) -> Any:
        provider = provider or settings.LLM_PROVIDER
        
        logger.info("Initializing LLM client", provider=provider)
        
        if provider == "ollama":
            model = model_name or settings.OLLAMA_MODEL
            logger.info("Configuring Ollama Chat Model", base_url=settings.OLLAMA_BASE_URL, model=model)
            return ChatOllama(
                base_url=settings.OLLAMA_BASE_URL,
                model=model,
                temperature=temperature
            )
            
        elif provider == "groq":
            class CustomGroqChatModel:
                def __init__(self, api_key: str, model_str: str, temp: float):
                    self.api_key = api_key
                    self.model = model_str
                    self.temp = temp
                    
                async def ainvoke(self, messages: List[Any], **kwargs) -> Any:
                    formatted_msgs = []
                    for msg in messages:
                        if hasattr(msg, "content"):
                            role = "user"
                            if hasattr(msg, "type"):
                                if msg.type == "human":
                                    role = "user"
                                elif msg.type == "ai":
                                    role = "assistant"
                                elif msg.type == "system":
                                    role = "system"
                            formatted_msgs.append({"role": role, "content": msg.content})
                        else:
                            formatted_msgs.append(msg)
                            
                    headers = {
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    }
                    data = {
                        "model": self.model,
                        "messages": formatted_msgs,
                        "temperature": self.temp
                    }
                    async with httpx.AsyncClient() as client:
                        response = await client.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers=headers,
                            json=data,
                            timeout=30.0
                        )
                        response.raise_for_status()
                        res_json = response.json()
                        content = res_json["choices"][0]["message"]["content"]
                        
                        class SimpleAIMessage:
                            def __init__(self, text: str):
                                self.content = text
                        return SimpleAIMessage(content)
                        
            model = model_name or "llama-3.3-70b-versatile"
            api_key = settings.GROQ_API_KEY or ""
            logger.info("Configuring Custom Groq Chat Model", model=model)
            return CustomGroqChatModel(api_key, model, temperature)
            
        elif provider == "gemini":
            class CustomGeminiChatModel:
                def __init__(self, api_key: str, model_str: str, temp: float):
                    self.api_key = api_key
                    self.model = model_str
                    self.temp = temp
                    
                async def ainvoke(self, messages: List[Any], **kwargs) -> Any:
                    formatted_contents = []
                    system_instruction = None
                    for msg in messages:
                        if hasattr(msg, "type") and msg.type == "system":
                            system_instruction = {"parts": [{"text": msg.content}]}
                            continue
                        role = "user"
                        if hasattr(msg, "type") and msg.type == "ai":
                            role = "model"
                        text = msg.content if hasattr(msg, "content") else str(msg)
                        formatted_contents.append({
                            "role": role,
                            "parts": [{"text": text}]
                        })
                        
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
                    data = {
                        "contents": formatted_contents,
                        "generationConfig": {
                            "temperature": self.temp
                        }
                    }
                    if system_instruction:
                        data["systemInstruction"] = system_instruction
                        
                    async with httpx.AsyncClient() as client:
                        response = await client.post(
                            url,
                            headers={"Content-Type": "application/json"},
                            json=data,
                            timeout=30.0
                        )
                        response.raise_for_status()
                        res_json = response.json()
                        content = res_json["candidates"][0]["content"]["parts"][0]["text"]
                        
                        class SimpleAIMessage:
                            def __init__(self, text: str):
                                self.content = text
                        return SimpleAIMessage(content)
            
            model = model_name or "gemini-1.5-flash"
            api_key = settings.GEMINI_API_KEY or ""
            logger.info("Configuring Custom Gemini Chat Model", model=model)
            return CustomGeminiChatModel(api_key, model, temperature)
            
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")
