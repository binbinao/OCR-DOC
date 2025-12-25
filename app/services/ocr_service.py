"""
OCR Service Module
Provides text recognition with position extraction using Tencent Cloud OCR API
"""

import base64
import json
import httpx
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from loguru import logger


@dataclass
class TextBlock:
    """Represents a detected text block with position information"""
    text: str
    bbox: Tuple[int, int, int, int]  # (x, y, width, height)
    confidence: float = 1.0
    language: str = "zh"
    
    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class OCRResult:
    """OCR processing result"""
    success: bool
    text_blocks: List[TextBlock]
    full_text: str
    image_width: int
    image_height: int
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'text_blocks': [block.to_dict() for block in self.text_blocks],
            'full_text': self.full_text,
            'image_width': self.image_width,
            'image_height': self.image_height,
            'error': self.error
        }


class BaseOCRService(ABC):
    """Abstract base class for OCR services"""
    
    @abstractmethod
    def recognize(self, image_path: Path) -> OCRResult:
        """
        Perform OCR on an image
        
        Args:
            image_path: Path to the image file
            
        Returns:
            OCRResult with detected text blocks
        """
        pass
    
    @staticmethod
    def encode_image_base64(image_path: Path) -> str:
        """Encode image file to base64 string"""
        with open(image_path, 'rb') as f:
            return base64.b64encode(f.read()).decode('utf-8')
    
    @staticmethod
    def get_image_mime_type(image_path: Path) -> str:
        """Get MIME type based on file extension"""
        ext = image_path.suffix.lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
            '.bmp': 'image/bmp'
        }
        return mime_types.get(ext, 'image/png')


class TencentOCRService(BaseOCRService):
    """
    OCR service using Tencent Cloud GeneralBasicOCR API
    Returns precise pixel coordinates for text positions
    """

    def __init__(
        self,
        secret_id: str,
        secret_key: str,
        region: str = "ap-guangzhou"
    ):
        """
        Initialize Tencent OCR Service
        
        Args:
            secret_id: Tencent Cloud SecretId
            secret_key: Tencent Cloud SecretKey
            region: Tencent Cloud region (default: ap-guangzhou)
        """
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region
        self.timeout = 30.0
        self.endpoint = "ocr.tencentcloudapi.com"
        self.service = "ocr"
        self.version = "2018-11-19"
        self.action = "GeneralBasicOCR"
        
    def recognize(self, image_path: Path) -> OCRResult:
        """
        Perform OCR using Tencent Cloud GeneralBasicOCR API
        
        Args:
            image_path: Path to the image file
            
        Returns:
            OCRResult with detected text blocks and precise coordinates
        """
        if not image_path.exists():
            return OCRResult(
                success=False,
                text_blocks=[],
                full_text="",
                image_width=0,
                image_height=0,
                error=f"Image file not found: {image_path}"
            )
        
        try:
            # Get image dimensions
            from PIL import Image
            with Image.open(image_path) as img:
                image_width, image_height = img.size
            
            # Encode image
            image_base64 = self.encode_image_base64(image_path)
            
            # Make API request
            response = self._call_api(image_base64)
            
            if not response:
                return OCRResult(
                    success=False,
                    text_blocks=[],
                    full_text="",
                    image_width=image_width,
                    image_height=image_height,
                    error="Tencent OCR API call failed"
                )
            
            # Parse response
            return self._parse_response(response, image_width, image_height)
            
        except Exception as e:
            logger.error(f"Tencent OCR recognition failed: {str(e)}")
            return OCRResult(
                success=False,
                text_blocks=[],
                full_text="",
                image_width=0,
                image_height=0,
                error=str(e)
            )
    
    def _generate_signature(self, payload: str, timestamp: int, date: str) -> str:
        """
        Generate Tencent Cloud API v3 signature
        """
        import hmac
        import hashlib
        
        # Step 1: Build canonical request
        http_request_method = "POST"
        canonical_uri = "/"
        canonical_querystring = ""
        
        hashed_payload = hashlib.sha256(payload.encode('utf-8')).hexdigest().lower()
        
        canonical_headers = f"content-type:application/json; charset=utf-8\nhost:{self.endpoint}\nx-tc-action:{self.action.lower()}\n"
        signed_headers = "content-type;host;x-tc-action"
        
        canonical_request = f"{http_request_method}\n{canonical_uri}\n{canonical_querystring}\n{canonical_headers}\n{signed_headers}\n{hashed_payload}"
        
        # Step 2: Build string to sign
        algorithm = "TC3-HMAC-SHA256"
        credential_scope = f"{date}/{self.service}/tc3_request"
        hashed_canonical_request = hashlib.sha256(canonical_request.encode('utf-8')).hexdigest().lower()
        string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical_request}"
        
        # Step 3: Calculate signature
        def hmac_sha256(key, msg):
            return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()
        
        secret_date = hmac_sha256(f"TC3{self.secret_key}".encode('utf-8'), date)
        secret_service = hmac_sha256(secret_date, self.service)
        secret_signing = hmac_sha256(secret_service, "tc3_request")
        signature = hmac.new(secret_signing, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()
        
        # Step 4: Build authorization header
        authorization = f"{algorithm} Credential={self.secret_id}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"
        
        return authorization
    
    def _call_api(self, image_base64: str) -> Optional[dict]:
        """Make API call to Tencent Cloud GeneralBasicOCR"""
        import time
        import datetime
        
        try:
            timestamp = int(time.time())
            date = datetime.datetime.utcfromtimestamp(timestamp).strftime("%Y-%m-%d")
            
            # Build request body
            params = {
                "ImageBase64": image_base64
            }
            payload = json.dumps(params)
            
            # Generate signature
            authorization = self._generate_signature(payload, timestamp, date)
            
            headers = {
                "Authorization": authorization,
                "Content-Type": "application/json; charset=utf-8",
                "Host": self.endpoint,
                "X-TC-Action": self.action,
                "X-TC-Version": self.version,
                "X-TC-Timestamp": str(timestamp),
                "X-TC-Region": self.region
            }
            
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"https://{self.endpoint}/",
                    headers=headers,
                    content=payload
                )
                
                response.raise_for_status()
                result = response.json()
                
                # Check for API errors
                if 'Response' in result:
                    if 'Error' in result['Response']:
                        error_msg = result['Response']['Error'].get('Message', 'Unknown error')
                        logger.error(f"Tencent OCR API error: {error_msg}")
                        return None
                    return result['Response']
                
                return None
                
        except httpx.HTTPStatusError as e:
            logger.error(f"Tencent OCR API HTTP error: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Tencent OCR API call error: {str(e)}")
            return None
    
    def _parse_response(self, response: dict, image_width: int, image_height: int) -> OCRResult:
        """Parse API response to extract text blocks with precise coordinates"""
        
        try:
            text_blocks = []
            full_text_parts = []
            
            text_detections = response.get('TextDetections', [])
            
            for detection in text_detections:
                text = detection.get('DetectedText', '')
                confidence = detection.get('Confidence', 100) / 100.0  # Convert to 0-1 range
                
                # Get precise coordinates from ItemPolygon
                item_polygon = detection.get('ItemPolygon', {})
                x = item_polygon.get('X', 0)
                y = item_polygon.get('Y', 0)
                w = item_polygon.get('Width', 100)
                h = item_polygon.get('Height', 20)
                
                # Validate coordinates
                x = max(0, min(x, image_width - 1))
                y = max(0, min(y, image_height - 1))
                w = max(10, min(w, image_width - x))
                h = max(10, min(h, image_height - y))
                
                text_blocks.append(TextBlock(
                    text=text,
                    bbox=(x, y, w, h),
                    confidence=confidence,
                    language='zh'
                ))
                full_text_parts.append(text)
            
            full_text = ' '.join(full_text_parts)
            
            logger.info(f"Tencent OCR detected {len(text_blocks)} text blocks")
            for block in text_blocks:
                logger.debug(f"  Text: '{block.text}' at bbox={block.bbox}")
            
            return OCRResult(
                success=True,
                text_blocks=text_blocks,
                full_text=full_text,
                image_width=image_width,
                image_height=image_height
            )
            
        except Exception as e:
            logger.error(f"Failed to parse Tencent OCR response: {e}")
            return OCRResult(
                success=False,
                text_blocks=[],
                full_text="",
                image_width=image_width,
                image_height=image_height,
                error=f"Failed to parse OCR response: {str(e)}"
            )


# Keep HunyuanOCRService as alias for backward compatibility
HunyuanOCRService = TencentOCRService


class MockOCRService(BaseOCRService):
    """Mock OCR service for testing without API calls"""
    
    def recognize(self, image_path: Path) -> OCRResult:
        """Return mock OCR result"""
        from PIL import Image
        
        try:
            with Image.open(image_path) as img:
                image_width, image_height = img.size
        except:
            image_width, image_height = 800, 600
        
        # Generate mock text blocks
        mock_blocks = [
            TextBlock(
                text="这是测试文本1",
                bbox=(50, 50, 200, 40),
                confidence=0.95,
                language='zh'
            ),
            TextBlock(
                text="这是测试文本2",
                bbox=(50, 120, 200, 40),
                confidence=0.92,
                language='zh'
            ),
            TextBlock(
                text="这是测试文本3",
                bbox=(50, 190, 200, 40),
                confidence=0.88,
                language='zh'
            )
        ]
        
        return OCRResult(
            success=True,
            text_blocks=mock_blocks,
            full_text="这是测试文本1 这是测试文本2 这是测试文本3",
            image_width=image_width,
            image_height=image_height
        )


def create_ocr_service(config: dict) -> BaseOCRService:
    """
    Factory function to create OCR service based on configuration
    Uses Tencent Cloud OCR as primary provider, Mock as fallback
    
    Args:
        config: Configuration dictionary with OCR settings
        
    Returns:
        Configured OCR service instance
    """
    # Try Tencent OCR (uses same credentials as Hunyuan)
    secret_id = config.get('HUNYUAN_SECRET_ID')
    secret_key = config.get('HUNYUAN_SECRET_KEY')
    
    if secret_id and secret_key:
        logger.info("Using Tencent Cloud OCR service (GeneralBasicOCR)")
        return TencentOCRService(
            secret_id=secret_id,
            secret_key=secret_key,
            region=config.get('HUNYUAN_REGION', 'ap-guangzhou')
        )
    
    # Fallback to mock
    logger.warning("No Tencent Cloud credentials configured, using mock OCR service")
    return MockOCRService()


def get_available_ocr_providers(config: dict) -> List[str]:
    """
    Get list of available OCR providers based on configuration
    
    Args:
        config: Configuration dictionary
        
    Returns:
        List of available provider names
    """
    available = []
    
    if config.get('HUNYUAN_SECRET_ID') and config.get('HUNYUAN_SECRET_KEY'):
        available.append('tencent')
    
    available.append('mock')  # Always available
    
    return available