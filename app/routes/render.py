"""
Render routes blueprint
Handles image rendering with translated text
"""

from flask import Blueprint, request, jsonify, current_app, send_file
from pathlib import Path
from loguru import logger

from app.utils.file_utils import FileProcessor
from app.services.image_renderer import create_image_processing_service

render_bp = Blueprint('render', __name__)


def get_file_processor():
    """Get FileProcessor instance with current app config"""
    return FileProcessor(
        origin_folder=current_app.config['ORIGIN_FOLDER'],
        processed_folder=current_app.config['PROCESSED_FOLDER'],
        temp_folder=current_app.config['TEMP_FOLDER']
    )


@render_bp.route('/image/<file_id>', methods=['POST'])
def render_image(file_id):
    """
    Render translated text onto an image
    
    Accepts: JSON with 'translated_blocks' array containing translation results
    Returns: JSON with render result and output file path
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        return jsonify({
            'success': False,
            'error': 'Source file not found'
        }), 404
    
    data = request.get_json() or {}
    translated_blocks = data.get('translated_blocks')
    
    if not translated_blocks:
        return jsonify({
            'success': False,
            'error': 'translated_blocks array is required'
        }), 400
    
    if not isinstance(translated_blocks, list) or len(translated_blocks) == 0:
        return jsonify({
            'success': False,
            'error': 'translated_blocks must be a non-empty array'
        }), 400
    
    try:
        # Create image processing service
        image_service = create_image_processing_service(current_app.config)
        
        # Render translation onto image
        result = image_service.render_translation(
            str(file_path),
            translated_blocks
        )
        
        if result.success:
            logger.info(f"Rendered {result.blocks_rendered} blocks for {file_id}")
            
            # Get relative path for download URL
            output_filename = Path(result.output_path).name
            
            return jsonify({
                'success': True,
                'data': {
                    'file_id': file_id,
                    'source_path': result.source_path,
                    'output_path': result.output_path,
                    'output_filename': output_filename,
                    'blocks_rendered': result.blocks_rendered,
                    'download_url': f'/render/download/{output_filename}'
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': result.error or 'Render failed'
            }), 500
            
    except Exception as e:
        logger.error(f"Render error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Render error: {str(e)}'
        }), 500


@render_bp.route('/download/<filename>', methods=['GET'])
def download_rendered(filename):
    """
    Download a rendered image
    
    Args:
        filename: Name of the rendered file
        
    Returns: The rendered image file
    """
    processed_folder = Path(current_app.config['PROCESSED_FOLDER'])
    file_path = processed_folder / filename
    
    if not file_path.exists():
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404
    
    # Security check: ensure path is within processed folder
    try:
        file_path.resolve().relative_to(processed_folder.resolve())
    except ValueError:
        return jsonify({
            'success': False,
            'error': 'Invalid file path'
        }), 403
    
    return send_file(
        file_path,
        as_attachment=True,
        download_name=filename
    )


@render_bp.route('/preview/<filename>', methods=['GET'])
def preview_rendered(filename):
    """
    Preview a rendered image
    
    Args:
        filename: Name of the rendered file
        
    Returns: The rendered image for display
    """
    processed_folder = Path(current_app.config['PROCESSED_FOLDER'])
    file_path = processed_folder / filename
    
    if not file_path.exists():
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404
    
    # Security check
    try:
        file_path.resolve().relative_to(processed_folder.resolve())
    except ValueError:
        return jsonify({
            'success': False,
            'error': 'Invalid file path'
        }), 403
    
    return send_file(file_path)


@render_bp.route('/list', methods=['GET'])
def list_rendered():
    """
    List all rendered images
    
    Returns: JSON with list of rendered files
    """
    processed_folder = Path(current_app.config['PROCESSED_FOLDER'])
    
    if not processed_folder.exists():
        return jsonify({
            'success': True,
            'data': {
                'files': [],
                'total': 0
            }
        })
    
    files = []
    for file_path in processed_folder.iterdir():
        if file_path.is_file() and not file_path.name.startswith('.'):
            stat = file_path.stat()
            files.append({
                'filename': file_path.name,
                'size': stat.st_size,
                'modified': stat.st_mtime,
                'download_url': f'/render/download/{file_path.name}',
                'preview_url': f'/render/preview/{file_path.name}'
            })
    
    # Sort by modification time, newest first
    files.sort(key=lambda x: x['modified'], reverse=True)
    
    return jsonify({
        'success': True,
        'data': {
            'files': files,
            'total': len(files)
        }
    })