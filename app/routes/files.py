"""
File serving routes blueprint
Handles file preview and download
"""

from flask import Blueprint, send_file, abort, current_app, jsonify
from pathlib import Path
from loguru import logger

from app.utils.file_utils import FileProcessor, ImageProcessor

files_bp = Blueprint('files', __name__)


def get_file_processor():
    """Get FileProcessor instance with current app config"""
    return FileProcessor(
        origin_folder=current_app.config['ORIGIN_FOLDER'],
        processed_folder=current_app.config['PROCESSED_FOLDER'],
        temp_folder=current_app.config['TEMP_FOLDER']
    )


@files_bp.route('/preview/<file_id>')
def preview_file(file_id):
    """
    Preview uploaded file (original)
    
    Args:
        file_id: File identifier
        
    Returns:
        File content for display
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        logger.warning(f"File not found for preview: {file_id}")
        abort(404, description="File not found")
    
    # Determine MIME type
    ext = file_path.suffix.lower()
    mime_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
        '.bmp': 'image/bmp',
        '.pdf': 'application/pdf'
    }
    
    mimetype = mime_types.get(ext, 'application/octet-stream')
    
    return send_file(
        file_path,
        mimetype=mimetype,
        as_attachment=False
    )


@files_bp.route('/thumbnail/<file_id>')
def get_thumbnail(file_id):
    """
    Get thumbnail of uploaded image
    
    Args:
        file_id: File identifier
        
    Returns:
        Thumbnail image
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        abort(404, description="File not found")
    
    # Check if it's an image
    image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
    if file_path.suffix.lower() not in image_extensions:
        abort(400, description="File is not an image")
    
    # Generate thumbnail path
    thumbnail_path = Path(current_app.config['TEMP_FOLDER']) / f"thumb_{file_id}.jpg"
    
    # Create thumbnail if not exists
    if not thumbnail_path.exists():
        result = ImageProcessor.create_thumbnail(file_path, thumbnail_path)
        if not result:
            abort(500, description="Failed to create thumbnail")
    
    return send_file(
        thumbnail_path,
        mimetype='image/jpeg',
        as_attachment=False
    )


@files_bp.route('/download/<file_id>')
def download_file(file_id):
    """
    Download uploaded file
    
    Args:
        file_id: File identifier
        
    Returns:
        File as attachment
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        abort(404, description="File not found")
    
    return send_file(
        file_path,
        as_attachment=True,
        download_name=file_path.name
    )


@files_bp.route('/info/<file_id>')
def get_file_info(file_id):
    """
    Get file metadata
    
    Args:
        file_id: File identifier
        
    Returns:
        JSON with file information
    """
    processor = get_file_processor()
    file_path = processor.get_file_by_id(file_id)
    
    if not file_path or not file_path.exists():
        return jsonify({
            'success': False,
            'error': 'File not found'
        }), 404
    
    # Get basic file info
    stat = file_path.stat()
    info = {
        'file_id': file_id,
        'filename': file_path.name,
        'size': stat.st_size,
        'created': stat.st_ctime,
        'extension': file_path.suffix.lower().lstrip('.')
    }
    
    # Add image-specific info if applicable
    image_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp'}
    if file_path.suffix.lower() in image_extensions:
        image_info = ImageProcessor.get_image_info(file_path)
        info.update({
            'width': image_info.get('width'),
            'height': image_info.get('height'),
            'format': image_info.get('format'),
            'mode': image_info.get('mode')
        })
    
    return jsonify({
        'success': True,
        'data': info
    })


@files_bp.route('/result/<file_id>')
def get_result_file(file_id):
    """
    Get processed/translated result file
    
    Args:
        file_id: Original file identifier
        
    Returns:
        Processed result file
    """
    processed_folder = Path(current_app.config['PROCESSED_FOLDER'])
    
    # Look for processed file
    matching_files = list(processed_folder.glob(f"{file_id}*"))
    
    if not matching_files:
        return jsonify({
            'success': False,
            'error': 'Result not found. File may not be processed yet.'
        }), 404
    
    result_path = matching_files[0]
    
    # Determine MIME type
    ext = result_path.suffix.lower()
    mime_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
    }
    
    mimetype = mime_types.get(ext, 'image/png')
    
    return send_file(
        result_path,
        mimetype=mimetype,
        as_attachment=False
    )


@files_bp.route('/delete/<file_id>', methods=['DELETE'])
def delete_file(file_id):
    """
    Delete uploaded file
    
    Args:
        file_id: File identifier
        
    Returns:
        JSON with deletion status
    """
    processor = get_file_processor()
    
    if processor.delete_file(file_id):
        # Also delete thumbnail if exists
        thumbnail_path = Path(current_app.config['TEMP_FOLDER']) / f"thumb_{file_id}.jpg"
        if thumbnail_path.exists():
            thumbnail_path.unlink()
        
        return jsonify({
            'success': True,
            'message': 'File deleted successfully'
        })
    
    return jsonify({
        'success': False,
        'error': 'File not found'
    }), 404