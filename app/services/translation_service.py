"""
Translation Service Module
Provides translation capabilities using DeepSeek and Hunyuan APIs
"""

import httpx
import json
import hashlib
import hmac
from datetime import datetime, timezone
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from loguru import logger


@dataclass
class TranslatedBlock:
    """Represents a translated text block"""
    original_text: str
    translated_text: str
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    source_language: str = "zh"
    target_language: str = "en"
    
    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class TranslationResult:
    """Translation processing result"""
    success: bool
    translated_blocks: List[TranslatedBlock]
    model_used: str
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'translated_blocks': [block.to_dict() for block in self.translated_blocks],
            'model_used': self.model_used,
            'error': self.error
        }


class BaseTranslationService(ABC):
    """Abstract base class for translation services"""
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the model name for this service"""
        pass
    
    @abstractmethod
    def translate(self, text: str, source_lang: str = "zh", target_lang: str = "en") -> Optional[str]:
        """
        Translate text from source to target language
        
        Args:
            text: Text to translate
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            Translated text or None if failed
        """
        pass
    
    def translate_blocks(self, text_blocks: List[Dict]) -> TranslationResult:
        """
        Translate multiple text blocks
        
        Args:
            text_blocks: List of text block dictionaries with 'text' and 'bbox'
            
        Returns:
            TranslationResult with all translated blocks
        """
        translated_blocks = []
        
        for block in text_blocks:
            original_text = block.get('text', '')
            bbox = block.get('bbox', (0, 0, 100, 30))
            
            if not original_text.strip():
                continue
            
            translated = self.translate(original_text)
            
            if translated:
                translated_blocks.append(TranslatedBlock(
                    original_text=original_text,
                    translated_text=translated,
                    bbox=tuple(bbox) if isinstance(bbox, list) else bbox,
                    source_language='zh',
                    target_language='en'
                ))
            else:
                # Keep original if translation fails
                translated_blocks.append(TranslatedBlock(
                    original_text=original_text,
                    translated_text=original_text,
                    bbox=tuple(bbox) if isinstance(bbox, list) else bbox,
                    source_language='zh',
                    target_language='zh'
                ))
        
        return TranslationResult(
            success=len(translated_blocks) > 0,
            translated_blocks=translated_blocks,
            model_used=self.model_name
        )


class DeepSeekTranslationService(BaseTranslationService):
    """Translation service using DeepSeek API"""
    
    TRANSLATION_PROMPT = """You are a professional translator. Translate the following Chinese text to English.
Keep the translation natural, accurate, and preserve the original meaning.
Only return the translated text, nothing else.

Chinese text to translate:
{text}"""

    def __init__(self, api_key: str, base_url: str = "https://api.deepseek.com", model: str = "deepseek-chat"):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = 30.0
    
    @property
    def model_name(self) -> str:
        return f"deepseek/{self.model}"
    
    def translate(self, text: str, source_lang: str = "zh", target_lang: str = "en") -> Optional[str]:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "user", "content": self.TRANSLATION_PROMPT.format(text=text)}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1024
                    }
                )
                
                response.raise_for_status()
                result = response.json()
                
                if 'choices' in result and len(result['choices']) > 0:
                    return result['choices'][0]['message']['content'].strip()
                
                return None
                
        except Exception as e:
            logger.error(f"DeepSeek translation error: {str(e)}")
            return None


class HunyuanTranslationService(BaseTranslationService):
    """Translation service using Tencent Hunyuan API"""
    
    TRANSLATION_PROMPT = """You are a professional translator. Translate the following Chinese text to English.
Keep the translation natural, accurate, and preserve the original meaning.
Only return the translated text, nothing else.

Chinese text to translate:
{text}"""

    def __init__(self, secret_id: str, secret_key: str, region: str = "ap-guangzhou", model: str = "hunyuan-lite"):
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region
        self.model = model
        self.service = "hunyuan"
        self.host = "hunyuan.tencentcloudapi.com"
        self.endpoint = f"https://{self.host}"
        self.timeout = 60.0
    
    @property
    def model_name(self) -> str:
        return f"hunyuan/{self.model}"
    
    def _sign(self, key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()
    
    def _get_authorization(self, timestamp: int, payload: str) -> str:
        """Generate Tencent Cloud API v3 signature"""
        date = datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")
        
        # CanonicalRequest
        http_request_method = "POST"
        canonical_uri = "/"
        canonical_querystring = ""
        ct = "application/json; charset=utf-8"
        canonical_headers = f"content-type:{ct}\nhost:{self.host}\nx-tc-action:chatcompletions\n"
        signed_headers = "content-type;host;x-tc-action"
        hashed_request_payload = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        canonical_request = (f"{http_request_method}\n{canonical_uri}\n{canonical_querystring}\n"
                            f"{canonical_headers}\n{signed_headers}\n{hashed_request_payload}")
        
        # StringToSign
        algorithm = "TC3-HMAC-SHA256"
        credential_scope = f"{date}/{self.service}/tc3_request"
        hashed_canonical_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical_request}"
        
        # Signature
        secret_date = self._sign(("TC3" + self.secret_key).encode("utf-8"), date)
        secret_service = self._sign(secret_date, self.service)
        secret_signing = self._sign(secret_service, "tc3_request")
        signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        
        # Authorization
        authorization = (f"{algorithm} Credential={self.secret_id}/{credential_scope}, "
                        f"SignedHeaders={signed_headers}, Signature={signature}")
        
        return authorization
    
    def translate(self, text: str, source_lang: str = "zh", target_lang: str = "en") -> Optional[str]:
        try:
            timestamp = int(datetime.now(timezone.utc).timestamp())
            
            payload = json.dumps({
                "Model": self.model,
                "Messages": [
                    {"Role": "user", "Content": self.TRANSLATION_PROMPT.format(text=text)}
                ],
                "Temperature": 0.3,
                "TopP": 0.8
            })
            
            authorization = self._get_authorization(timestamp, payload)
            
            headers = {
                "Authorization": authorization,
                "Content-Type": "application/json; charset=utf-8",
                "Host": self.host,
                "X-TC-Action": "ChatCompletions",
                "X-TC-Timestamp": str(timestamp),
                "X-TC-Version": "2023-09-01",
                "X-TC-Region": self.region
            }
            
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(self.endpoint, headers=headers, content=payload)
                response.raise_for_status()
                result = response.json()
                
                if "Response" in result:
                    resp = result["Response"]
                    if "Error" in resp:
                        logger.error(f"Hunyuan API error: {resp['Error']}")
                        return None
                    if "Choices" in resp and len(resp["Choices"]) > 0:
                        return resp["Choices"][0]["Message"]["Content"].strip()
                
                return None
                
        except Exception as e:
            logger.error(f"Hunyuan translation error: {str(e)}")
            return None


class MockTranslationService(BaseTranslationService):
    """Mock translation service for testing"""
    
    @property
    def model_name(self) -> str:
        return "mock/test"
    
    def translate(self, text: str, source_lang: str = "zh", target_lang: str = "en") -> Optional[str]:
        # Simple mock: return text with "[Translated]" prefix
        return f"[Translated] {text}"


def create_translation_service(config: dict, provider: str = None) -> BaseTranslationService:
    """
    Factory function to create translation service based on configuration
    Supports Hunyuan (default) and DeepSeek, with Mock as fallback
    
    Args:
        config: Configuration dictionary
        provider: Optional provider name ('deepseek', 'hunyuan'), auto-select if None
        
    Returns:
        Configured translation service
    """
    # If provider specified, use that provider
    if provider == 'hunyuan':
        hunyuan_id = config.get('HUNYUAN_SECRET_ID')
        hunyuan_key = config.get('HUNYUAN_SECRET_KEY')
        if hunyuan_id and hunyuan_key:
            logger.info("Using Hunyuan translation service")
            return HunyuanTranslationService(
                secret_id=hunyuan_id,
                secret_key=hunyuan_key,
                region=config.get('HUNYUAN_REGION', 'ap-guangzhou'),
                model=config.get('HUNYUAN_TRANSLATION_MODEL', 'hunyuan-turbo')
            )
    
    if provider == 'deepseek':
        deepseek_key = config.get('DEEPSEEK_API_KEY')
        if deepseek_key:
            logger.info("Using DeepSeek translation service")
            return DeepSeekTranslationService(
                api_key=deepseek_key,
                base_url=config.get('DEEPSEEK_BASE_URL', 'https://api.deepseek.com'),
                model=config.get('DEEPSEEK_TRANSLATION_MODEL', 'deepseek-chat')
            )
    
    # Default: Try Hunyuan first (primary translation service)
    if provider is None:
        hunyuan_id = config.get('HUNYUAN_SECRET_ID')
        hunyuan_key = config.get('HUNYUAN_SECRET_KEY')
        if hunyuan_id and hunyuan_key:
            logger.info("Using Hunyuan translation service (default)")
            return HunyuanTranslationService(
                secret_id=hunyuan_id,
                secret_key=hunyuan_key,
                region=config.get('HUNYUAN_REGION', 'ap-guangzhou'),
                model=config.get('HUNYUAN_TRANSLATION_MODEL', 'hunyuan-turbo')
            )
        
        # Fallback to DeepSeek if Hunyuan unavailable
        deepseek_key = config.get('DEEPSEEK_API_KEY')
        if deepseek_key:
            logger.info("Using DeepSeek translation service (fallback)")
            return DeepSeekTranslationService(
                api_key=deepseek_key,
                base_url=config.get('DEEPSEEK_BASE_URL', 'https://api.deepseek.com'),
                model=config.get('DEEPSEEK_TRANSLATION_MODEL', 'deepseek-chat')
            )
    
    # Fallback to mock
    logger.warning("No translation API configured, using mock translation service")
    return MockTranslationService()


def get_available_models(config: dict) -> List[Dict]:
    """
    Get list of available translation models based on configuration
    
    Args:
        config: Configuration dictionary
        
    Returns:
        List of available model information
    """
    models = []
    
    # Hunyuan first (default/primary)
    if config.get('HUNYUAN_SECRET_ID') and config.get('HUNYUAN_SECRET_KEY'):
        models.append({
            'provider': 'hunyuan',
            'model': config.get('HUNYUAN_TRANSLATION_MODEL', 'hunyuan-turbo'),
            'name': 'Tencent Hunyuan',
            'status': 'available',
            'default': True
        })
    
    # DeepSeek as secondary option
    if config.get('DEEPSEEK_API_KEY'):
        models.append({
            'provider': 'deepseek',
            'model': config.get('DEEPSEEK_TRANSLATION_MODEL', 'deepseek-chat'),
            'name': 'DeepSeek Chat',
            'status': 'available',
            'default': False
        })
    
    if not models:
        models.append({
            'provider': 'mock',
            'model': 'test',
            'name': 'Mock Service (Testing)',
            'status': 'mock_mode',
            'default': True
        })
    
    return models