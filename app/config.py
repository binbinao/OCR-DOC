"""
OCR Translation Project Configuration
Centralized configuration management with environment variable support
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = BASE_DIR / os.getenv('UPLOAD_FOLDER', 'uploads')
OUTPUT_FOLDER = BASE_DIR / os.getenv('OUTPUT_FOLDER', 'output')
ORIGIN_FOLDER = OUTPUT_FOLDER / 'origin'
PROCESSED_FOLDER = OUTPUT_FOLDER / 'processed'
TEMP_FOLDER = OUTPUT_FOLDER / 'temp'


class Config:
    """Base configuration class"""
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'
    
    # Server settings
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    
    # File upload settings
    UPLOAD_FOLDER = str(UPLOAD_FOLDER)
    OUTPUT_FOLDER = str(OUTPUT_FOLDER)
    ORIGIN_FOLDER = str(ORIGIN_FOLDER)
    PROCESSED_FOLDER = str(PROCESSED_FOLDER)
    TEMP_FOLDER = str(TEMP_FOLDER)
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 52428800))  # 50MB
    
    # Allowed file extensions
    ALLOWED_IMAGE_EXTENSIONS = set(
        os.getenv('ALLOWED_IMAGE_EXTENSIONS', 'png,jpg,jpeg,webp,bmp,gif').split(',')
    )
    ALLOWED_DOCUMENT_EXTENSIONS = set(
        os.getenv('ALLOWED_DOCUMENT_EXTENSIONS', 'pdf').split(',')
    )
    
    # Quality settings
    OUTPUT_IMAGE_QUALITY = int(os.getenv('OUTPUT_IMAGE_QUALITY', 95))
    DEFAULT_FONT_FAMILY = os.getenv('DEFAULT_FONT_FAMILY', 'Arial')
    DEFAULT_FONT_SIZE = int(os.getenv('DEFAULT_FONT_SIZE', 16))
    
    # Render Configuration
    RENDER_FONT_PATH = os.getenv('RENDER_FONT_PATH', None)  # Custom font path
    RENDER_DEFAULT_FONT_SIZE = int(os.getenv('RENDER_DEFAULT_FONT_SIZE', 16))
    RENDER_MIN_FONT_SIZE = int(os.getenv('RENDER_MIN_FONT_SIZE', 8))
    RENDER_MAX_FONT_SIZE = int(os.getenv('RENDER_MAX_FONT_SIZE', 72))
    
    # Screenshot Configuration
    SCREENSHOT_VIEWPORT_WIDTH = int(os.getenv('SCREENSHOT_VIEWPORT_WIDTH', 1920))
    SCREENSHOT_VIEWPORT_HEIGHT = int(os.getenv('SCREENSHOT_VIEWPORT_HEIGHT', 1080))
    SCREENSHOT_FULL_PAGE = os.getenv('SCREENSHOT_FULL_PAGE', 'false').lower() == 'true'
    SCREENSHOT_TIMEOUT = int(os.getenv('SCREENSHOT_TIMEOUT', 30000))  # ms
    
    # PDF Configuration
    PDF_DPI = int(os.getenv('PDF_DPI', 200))
    PDF_IMAGE_FORMAT = os.getenv('PDF_IMAGE_FORMAT', 'png')
    PDF_MAX_PAGES = int(os.getenv('PDF_MAX_PAGES', 0)) or None  # 0 = unlimited
    
    # Hunyuan OCR Configuration (Primary OCR)
    HUNYUAN_SECRET_ID = os.getenv('HUNYUAN_SECRET_ID', '')
    HUNYUAN_SECRET_KEY = os.getenv('HUNYUAN_SECRET_KEY', '')
    HUNYUAN_REGION = os.getenv('HUNYUAN_REGION', 'ap-guangzhou')
    HUNYUAN_OCR_MODEL = os.getenv('HUNYUAN_OCR_MODEL', 'hunyuan-vision')
    HUNYUAN_TRANSLATION_MODEL = os.getenv('HUNYUAN_TRANSLATION_MODEL', 'hunyuan-lite')
    
    # DeepSeek Translation Configuration (Primary Translation)
    DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', '')
    DEEPSEEK_BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
    DEEPSEEK_TRANSLATION_MODEL = os.getenv('DEEPSEEK_TRANSLATION_MODEL', 'deepseek-chat')


def ensure_directories():
    """Create required directories if they don't exist"""
    directories = [
        UPLOAD_FOLDER,
        OUTPUT_FOLDER,
        ORIGIN_FOLDER,
        PROCESSED_FOLDER,
        TEMP_FOLDER,
    ]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)


# Initialize directories on module load
ensure_directories()