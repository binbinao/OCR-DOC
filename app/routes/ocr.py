"""
OCR routes blueprint
Handles OCR recognition requests
"""

from flask import Blueprint, request, jsonify, current_app
from pathlib import Path
from loguru import logger

from app.utils.file_utils import FileProcessor
from app.services.ocr_service import create_ocr_service, get_available_ocr_providers

ocr_bp = Blueprint('ocr', __name__)


def get_file_processor():
    """Get FileProcessor instance with current app config"""
    return FileProcessor(
        origin_folder=current_app.config['ORIGIN_FOLDER'],
        processed_folder=current_app.config['PROCESSED_FOLDER'],
        temp_folder=current_app.config['TEMP_FOLDER']
    )


@ocr_bp.route('/recognize/<file_id>', methods=['POST'])
def recognize_text(file_id):
    """
    Perform OCR on an uploaded image
    
    Args:
        file_id: File identifier
        
    Returns:
        JSON with OCR results including text blocks and positions
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404
    
    # Check if it's an image
    image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
    if file_path.suffix.lower() not in image_extensions:
        return jsonify({
            'success': False,
            'error': 'File is not an image. OCR only supports image files.'
        }), 400
    
    try:
        # Create OCR service
        ocr_service = create_ocr_service(current_app.config)
        
        # Perform OCR
        logger.info(f"Starting OCR for file: {file_path}")
        result = ocr_service.recognize(file_path)
        
        if result.success:
            logger.info(f"OCR completed successfully. Found {len(result.text_blocks)} text blocks")
            return jsonify({
                'success': True,
                'data': {
                    'file_id': file_id,
                    'text_blocks': [block.to_dict() for block in result.text_blocks],
                    'full_text': result.full_text,
                    'image_width': result.image_width,
                    'image_height': result.image_height,
                    'block_count': len(result.text_blocks)
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': result.error or 'OCR recognition failed'
            }), 500
            
    except Exception as e:
        logger.error(f"OCR error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'OCR processing failed: {str(e)}'
        }), 500


@ocr_bp.route('/status', methods=['GET'])
def ocr_status():
    """
    Check OCR service status and configuration
    
    Returns:
        JSON with OCR service status including available providers
    """
    # Get available providers
    available_providers = get_available_ocr_providers(current_app.config)
    
    # Check provider status
    hunyuan_configured = bool(
        current_app.config.get('HUNYUAN_SECRET_ID') and 
        current_app.config.get('HUNYUAN_SECRET_KEY')
    )
    
    return jsonify({
        'success': True,
        'data': {
            'provider': 'hunyuan',
            'available_providers': available_providers,
            'providers_status': {
                'hunyuan': {
                    'configured': hunyuan_configured,
                    'model': current_app.config.get('HUNYUAN_OCR_MODEL', 'hunyuan-vision'),
                    'region': current_app.config.get('HUNYUAN_REGION', 'ap-guangzhou')
                }
            },
            'status': 'ready' if hunyuan_configured else 'mock_mode'
        }
    })


@ocr_bp.route('/providers', methods=['GET'])
def list_providers():
    """
    List all available OCR providers
    
    Returns:
        JSON with list of available OCR providers
    """
    available = get_available_ocr_providers(current_app.config)
    
    providers_info = []
    
    if 'hunyuan' in available:
        providers_info.append({
            'name': 'hunyuan',
            'display_name': 'Tencent Hunyuan Vision',
            'model': current_app.config.get('HUNYUAN_OCR_MODEL', 'hunyuan-vision'),
            'description': 'Tencent Hunyuan multimodal model for OCR'
        })
    
    providers_info.append({
        'name': 'mock',
        'display_name': 'Mock Service',
        'model': 'mock',
        'description': 'Mock OCR service for testing'
    })
    
    return jsonify({
        'success': True,
        'data': {
            'providers': providers_info,
            'total': len(providers_info)
        }
    })


@ocr_bp.route('/batch', methods=['POST'])
def batch_recognize():
    """
    Perform OCR on multiple files
    
    Accepts: JSON with 'file_ids' array
    Returns: JSON with OCR results for each file
    """
    data = request.get_json()
    
    if not data or 'file_ids' not in data:
        return jsonify({
            'success': False,
            'error': 'file_ids array is required'
        }), 400
    
    file_ids = data['file_ids']
    
    if not isinstance(file_ids, list) or len(file_ids) == 0:
        return jsonify({
            'success': False,
            'error': 'file_ids must be a non-empty array'
        }), 400
    
    processor = get_file_processor()
    ocr_service = create_ocr_service(current_app.config)
    
    results = []
    for file_id in file_ids:
        file_path = processor.get_file_by_id(file_id)
        
        if not file_path or not file_path.exists():
            results.append({
                'file_id': file_id,
                'success': False,
                'error': 'File not found'
            })
            continue
        
        # Check if it's an image
        image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
        if file_path.suffix.lower() not in image_extensions:
            results.append({
                'file_id': file_id,
                'success': False,
                'error': 'File is not an image'
            })
            continue
        
        try:
            result = ocr_service.recognize(file_path)
            results.append({
                'file_id': file_id,
                'success': result.success,
                'data': result.to_dict() if result.success else None,
                'error': result.error
            })
        except Exception as e:
            results.append({
                'file_id': file_id,
                'success': False,
                'error': str(e)
            })
    
    return jsonify({
        'success': True,
        'data': {
            'total': len(file_ids),
            'processed': len(results),
            'results': results
        }
    })