"""
Routes package initialization
"""

from app.routes.main import main_bp
from app.routes.upload import upload_bp
from app.routes.api import api_bp
from app.routes.files import files_bp
from app.routes.ocr import ocr_bp
from app.routes.translate import translate_bp
from app.routes.render import render_bp
from app.routes.screenshot import screenshot_bp
from app.routes.pdf import pdf_bp

__all__ = [
    'main_bp', 'upload_bp', 'api_bp', 'files_bp', 
    'ocr_bp', 'translate_bp', 'render_bp',
    'screenshot_bp', 'pdf_bp'
]