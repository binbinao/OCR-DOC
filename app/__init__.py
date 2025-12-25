"""
OCR Translation Application
Flask-based web application for Chinese to English image translation
"""

from flask import Flask
from flask_cors import CORS
from loguru import logger
import sys

from app.config import Config, ensure_directories


def create_app(config_class=Config):
    """Application factory pattern"""
    
    # Create Flask app
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Enable CORS
    CORS(app)
    
    # Configure logging
    configure_logging(app)
    
    # Ensure required directories exist
    ensure_directories()
    
    # Register blueprints
    register_blueprints(app)
    
    # Register error handlers
    register_error_handlers(app)
    
    logger.info("OCR Translation Application initialized successfully")
    
    return app


def configure_logging(app):
    """Configure application logging with loguru"""
    
    # Remove default logger
    logger.remove()
    
    # Add console logger
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="DEBUG" if app.config['DEBUG'] else "INFO"
    )
    
    # Add file logger
    logger.add(
        "logs/app.log",
        rotation="10 MB",
        retention="30 days",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG"
    )


def register_blueprints(app):
    """Register Flask blueprints"""
    
    from app.routes.main import main_bp
    from app.routes.upload import upload_bp
    from app.routes.api import api_bp
    from app.routes.files import files_bp
    from app.routes.ocr import ocr_bp
    from app.routes.translate import translate_bp
    from app.routes.render import render_bp
    from app.routes.screenshot import screenshot_bp
    from app.routes.pdf import pdf_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(upload_bp, url_prefix='/upload')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(files_bp, url_prefix='/files')
    app.register_blueprint(ocr_bp, url_prefix='/ocr')
    app.register_blueprint(translate_bp, url_prefix='/translate')
    app.register_blueprint(render_bp, url_prefix='/render')
    app.register_blueprint(screenshot_bp, url_prefix='/screenshot')
    app.register_blueprint(pdf_bp, url_prefix='/pdf')


def register_error_handlers(app):
    """Register error handlers"""
    
    @app.errorhandler(400)
    def bad_request(error):
        return {'error': 'Bad Request', 'message': str(error)}, 400
    
    @app.errorhandler(404)
    def not_found(error):
        return {'error': 'Not Found', 'message': 'Resource not found'}, 404
    
    @app.errorhandler(413)
    def file_too_large(error):
        return {'error': 'File Too Large', 'message': 'The uploaded file exceeds the maximum size limit'}, 413
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return {'error': 'Internal Server Error', 'message': 'An unexpected error occurred'}, 500