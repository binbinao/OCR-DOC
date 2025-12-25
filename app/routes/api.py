"""
API routes blueprint
Handles OCR and translation API endpoints
"""

from flask import Blueprint, request, jsonify, current_app
from loguru import logger
from pathlib import Path

from app.services.ocr_service import get_available_ocr_providers
from app.services.translation_service import get_available_models

api_bp = Blueprint('api', __name__)


@api_bp.route('/models', methods=['GET'])
def get_api_models():
    """
    Get list of configured AI models
    
    Returns: JSON with available models and their status
    """
    ocr_providers = get_available_ocr_providers(current_app.config)
    translation_models = get_available_models(current_app.config)
    
    return jsonify({
        'success': True,
        'data': {
            'ocr_providers': ocr_providers,
            'translation_models': translation_models,
            'primary_ocr': 'hunyuan' if 'hunyuan' in ocr_providers else 'mock',
            'primary_translation': 'deepseek' if any(m['provider'] == 'deepseek' for m in translation_models) else 'mock'
        }
    })


@api_bp.route('/translate', methods=['POST'])
def translate_image():
    """
    Translate Chinese text in image to English
    
    Accepts: JSON with file_id
    Returns: JSON with translation status and result
    """
    data = request.get_json()
    
    if not data or 'file_id' not in data:
        return jsonify({
            'success': False,
            'error': 'file_id is required'
        }), 400
    
    file_id = data['file_id']
    
    # Find the file in origin folder
    origin_folder = Path(current_app.config['ORIGIN_FOLDER'])
    matching_files = list(origin_folder.glob(f"{file_id}*"))
    
    if not matching_files:
        return jsonify({
            'success': False,
            'error': f'File not found: {file_id}'
        }), 404
    
    source_file = matching_files[0]
    
    # TODO: Implement OCR and translation pipeline
    # This will be completed in Milestone 3 and 4
    
    logger.info(f"Translation requested for file: {source_file}")
    
    return jsonify({
        'success': True,
        'message': 'Translation request received',
        'data': {
            'file_id': file_id,
            'status': 'pending',
            'source_file': str(source_file.name)
        }
    })


@api_bp.route('/status/<task_id>', methods=['GET'])
def get_task_status(task_id):
    """
    Get status of a translation task
    
    Returns: JSON with task status and progress
    """
    # TODO: Implement task status tracking
    # This will be completed in later milestones
    
    return jsonify({
        'success': True,
        'data': {
            'task_id': task_id,
            'status': 'pending',
            'progress': 0,
            'message': 'Task status tracking not yet implemented'
        }
    })


@api_bp.route('/files', methods=['GET'])
def list_files():
    """
    List all uploaded files
    
    Returns: JSON with list of files in origin folder
    """
    origin_folder = Path(current_app.config['ORIGIN_FOLDER'])
    
    if not origin_folder.exists():
        return jsonify({
            'success': True,
            'data': {
                'files': [],
                'total': 0
            }
        })
    
    files = []
    for file_path in origin_folder.iterdir():
        if file_path.is_file():
            files.append({
                'file_id': file_path.stem,
                'filename': file_path.name,
                'size': file_path.stat().st_size,
                'created': file_path.stat().st_ctime
            })
    
    # Sort by creation time (newest first)
    files.sort(key=lambda x: x['created'], reverse=True)
    
    return jsonify({
        'success': True,
        'data': {
            'files': files,
            'total': len(files)
        }
    })