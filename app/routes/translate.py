"""
Translation routes blueprint
Handles translation requests with multi-LLM support
"""

from flask import Blueprint, request, jsonify, current_app
from pathlib import Path
from loguru import logger

from app.utils.file_utils import FileProcessor
from app.services.translation_service import create_translation_service, get_available_models

translate_bp = Blueprint('translate', __name__)


def get_file_processor():
    """Get FileProcessor instance with current app config"""
    return FileProcessor(
        origin_folder=current_app.config['ORIGIN_FOLDER'],
        processed_folder=current_app.config['PROCESSED_FOLDER'],
        temp_folder=current_app.config['TEMP_FOLDER']
    )


@translate_bp.route('/text', methods=['POST'])
def translate_text():
    """
    Translate a single text string
    
    Accepts: JSON with 'text' field
    Returns: JSON with translated text
    """
    data = request.get_json()
    
    if not data or 'text' not in data:
        return jsonify({
            'success': False,
            'error': 'text field is required'
        }), 400
    
    text = data['text']
    source_lang = data.get('source_lang', 'zh')
    target_lang = data.get('target_lang', 'en')
    
    if not text.strip():
        return jsonify({
            'success': False,
            'error': 'text cannot be empty'
        }), 400
    
    try:
        translation_service = create_translation_service(current_app.config)
        translated = translation_service.translate(text, source_lang, target_lang)
        
        if translated:
            return jsonify({
                'success': True,
                'data': {
                    'original': text,
                    'translated': translated,
                    'source_lang': source_lang,
                    'target_lang': target_lang,
                    'model': translation_service.model_name
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Translation failed'
            }), 500
            
    except Exception as e:
        logger.error(f"Translation error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Translation error: {str(e)}'
        }), 500


@translate_bp.route('/blocks', methods=['POST'])
def translate_blocks():
    """
    Translate multiple text blocks (from OCR result)
    
    Accepts: JSON with 'text_blocks' array containing objects with 'text' and 'bbox'
    Returns: JSON with translated blocks including positions
    """
    data = request.get_json()
    
    if not data or 'text_blocks' not in data:
        return jsonify({
            'success': False,
            'error': 'text_blocks array is required'
        }), 400
    
    text_blocks = data['text_blocks']
    
    if not isinstance(text_blocks, list) or len(text_blocks) == 0:
        return jsonify({
            'success': False,
            'error': 'text_blocks must be a non-empty array'
        }), 400
    
    try:
        translation_service = create_translation_service(current_app.config)
        result = translation_service.translate_blocks(text_blocks)
        
        return jsonify({
            'success': result.success,
            'data': {
                'translated_blocks': [block.to_dict() for block in result.translated_blocks],
                'block_count': len(result.translated_blocks),
                'model_used': result.model_used
            }
        })
        
    except Exception as e:
        logger.error(f"Block translation error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Translation error: {str(e)}'
        }), 500


@translate_bp.route('/image/<file_id>', methods=['POST'])
def translate_image(file_id):
    """
    Translate text in an image (requires OCR result)
    
    Accepts: JSON with 'ocr_result' containing text_blocks from OCR
    Returns: JSON with translation result
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404
    
    data = request.get_json() or {}
    ocr_result = data.get('ocr_result')
    
    if not ocr_result or 'text_blocks' not in ocr_result:
        return jsonify({
            'success': False,
            'error': 'ocr_result with text_blocks is required. Please perform OCR first.'
        }), 400
    
    text_blocks = ocr_result['text_blocks']
    
    if not text_blocks:
        return jsonify({
            'success': False,
            'error': 'No text blocks found in OCR result'
        }), 400
    
    try:
        translation_service = create_translation_service(current_app.config)
        result = translation_service.translate_blocks(text_blocks)
        
        logger.info(f"Translation completed for {file_id}. {len(result.translated_blocks)} blocks translated with {result.model_used}")
        
        return jsonify({
            'success': result.success,
            'data': {
                'file_id': file_id,
                'translated_blocks': [block.to_dict() for block in result.translated_blocks],
                'block_count': len(result.translated_blocks),
                'model_used': result.model_used,
                'image_width': ocr_result.get('image_width', 0),
                'image_height': ocr_result.get('image_height', 0)
            }
        })
        
    except Exception as e:
        logger.error(f"Image translation error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Translation error: {str(e)}'
        }), 500


@translate_bp.route('/models', methods=['GET'])
def list_models():
    """
    List available translation models
    
    Returns: JSON with list of configured translation models
    """
    models = get_available_models(current_app.config)
    
    return jsonify({
        'success': True,
        'data': {
            'models': models,
            'total': len(models),
            'fallback_enabled': len(models) > 1
        }
    })


@translate_bp.route('/status', methods=['GET'])
def translation_status():
    """
    Check translation service status
    
    Returns: JSON with translation service configuration status
    """
    config = current_app.config
    deepseek_configured = bool(config.get('DEEPSEEK_API_KEY'))
    
    return jsonify({
        'success': True,
        'data': {
            'deepseek_configured': deepseek_configured,
            'primary_provider': 'deepseek' if deepseek_configured else 'mock',
            'status': 'ready' if deepseek_configured else 'mock_mode'
        }
    })