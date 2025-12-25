"""
Services package initialization
"""

from app.services.ocr_service import (
    BaseOCRService,
    HunyuanOCRService,
    MockOCRService,
    TextBlock,
    OCRResult,
    create_ocr_service,
    get_available_ocr_providers
)

from app.services.translation_service import (
    BaseTranslationService,
    DeepSeekTranslationService,
    MockTranslationService,
    TranslatedBlock,
    TranslationResult,
    create_translation_service,
    get_available_models
)

from app.services.image_renderer import (
    TextRenderConfig,
    FontManager,
    ImageRenderer,
    RenderResult,
    ImageProcessingService,
    create_image_processing_service
)

from app.services.screenshot_service import (
    ScreenshotResult,
    WebScreenshotService,
    create_screenshot_service
)

from app.services.pdf_service import (
    PDFPageResult,
    PDFProcessResult,
    PDFProcessingService,
    create_pdf_service
)

__all__ = [
    # OCR (Hunyuan)
    'BaseOCRService',
    'HunyuanOCRService',
    'MockOCRService',
    'TextBlock',
    'OCRResult',
    'create_ocr_service',
    'get_available_ocr_providers',
    # Translation (DeepSeek)
    'BaseTranslationService',
    'DeepSeekTranslationService',
    'MockTranslationService',
    'TranslatedBlock',
    'TranslationResult',
    'create_translation_service',
    'get_available_models',
    # Image Rendering
    'TextRenderConfig',
    'FontManager',
    'ImageRenderer',
    'RenderResult',
    'ImageProcessingService',
    'create_image_processing_service',
    # Screenshot
    'ScreenshotResult',
    'WebScreenshotService',
    'create_screenshot_service',
    # PDF
    'PDFPageResult',
    'PDFProcessResult',
    'PDFProcessingService',
    'create_pdf_service'
]