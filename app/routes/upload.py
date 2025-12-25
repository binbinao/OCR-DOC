"""
Upload routes blueprint
Handles file upload operations with enhanced validation
"""

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from loguru import logger
from pathlib import Path
import io

from app.utils.file_utils import FileValidator, FileProcessor, ImageProcessor

upload_bp = Blueprint('upload', __name__)


def get_file_processor():
    """Get FileProcessor instance with current app config"""
    return FileProcessor(
        origin_folder=current_app.config['ORIGIN_FOLDER'],
        processed_folder=current_app.config['PROCESSED_FOLDER'],
        temp_folder=current_app.config['TEMP_FOLDER']
    )


def get_file_type(filename: str) -> str:
    """Determine file type based on extension"""
    if '.' not in filename:
        return 'unknown'
    ext = filename.rsplit('.', 1)[1].lower()
    if ext in current_app.config['ALLOWED_IMAGE_EXTENSIONS']:
        return 'image'
    if ext in current_app.config['ALLOWED_DOCUMENT_EXTENSIONS']:
        return 'document'
    return 'unknown'


@upload_bp.route('/image', methods=['POST'])
def upload_image():
    """
    Handle image file upload with comprehensive validation
    
    Accepts: multipart/form-data with 'file' field
    Returns: JSON with upload status and file info
    """
    # Check if file is in request
    if 'file' not in request.files:
        logger.warning("Upload attempt without file field")
        return jsonify({
            'success': False,
            'error': 'No file field in request'
        }), 400
    
    file = request.files['file']
    
    # Check if file is selected
    if file.filename == '':
        logger.warning("Upload attempt with empty filename")
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400
    
    # Validate file extension
    is_valid, error_msg = FileValidator.validate_extension(file.filename, 'image')
    if not is_valid:
        logger.warning(f"Upload attempt with invalid file type: {file.filename}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    
    # Read file into memory for validation
    file_content = file.read()
    file_stream = io.BytesIO(file_content)
    
    # Validate file size
    is_valid, error_msg = FileValidator.validate_file_size(file_stream)
    if not is_valid:
        logger.warning(f"Upload attempt with invalid file size: {file.filename}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    
    # Validate image content (magic bytes and PIL verification)
    is_valid, error_msg = FileValidator.validate_image_content(file_stream)
    if not is_valid:
        logger.warning(f"Upload attempt with invalid image content: {file.filename}")
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    
    try:
        # Archive file
        processor = get_file_processor()
        file_stream.seek(0)
        file_id, archive_path = processor.archive_file(file_stream, file.filename)
        
        # Get image info
        image_info = ImageProcessor.get_image_info(archive_path)
        
        logger.info(f"Image uploaded successfully: {archive_path}")
        
        return jsonify({
            'success': True,
            'message': 'Image uploaded successfully',
            'data': {
                'file_id': file_id,
                'original_name': file.filename,
                'archive_path': str(archive_path.relative_to(Path(current_app.config['OUTPUT_FOLDER']).parent)),
                'file_type': 'image',
                'size': archive_path.stat().st_size,
                'width': image_info.get('width'),
                'height': image_info.get('height'),
                'format': image_info.get('format'),
                'preview_url': f'/files/preview/{file_id}',
                'thumbnail_url': f'/files/thumbnail/{file_id}'
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error uploading image: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Upload failed: {str(e)}'
        }), 500


@upload_bp.route('/document', methods=['POST'])
def upload_document():
    """
    Handle document (PDF) file upload
    
    Accepts: multipart/form-data with 'file' field
    Returns: JSON with upload status and file info
    """
    # Check if file is in request
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No file field in request'
        }), 400
    
    file = request.files['file']
    
    # Check if file is selected
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400
    
    # Validate file extension
    is_valid, error_msg = FileValidator.validate_extension(file.filename, 'document')
    if not is_valid:
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    
    # Read file into memory for validation
    file_content = file.read()
    file_stream = io.BytesIO(file_content)
    
    # Validate file size
    is_valid, error_msg = FileValidator.validate_file_size(file_stream)
    if not is_valid:
        return jsonify({
            'success': False,
            'error': error_msg
        }), 400
    
    try:
        # Archive file
        processor = get_file_processor()
        file_stream.seek(0)
        file_id, archive_path = processor.archive_file(file_stream, file.filename)
        
        logger.info(f"Document uploaded successfully: {archive_path}")
        
        return jsonify({
            'success': True,
            'message': 'Document uploaded successfully',
            'data': {
                'file_id': file_id,
                'original_name': file.filename,
                'archive_path': str(archive_path.relative_to(Path(current_app.config['OUTPUT_FOLDER']).parent)),
                'file_type': 'document',
                'size': archive_path.stat().st_size,
                'preview_url': f'/files/preview/{file_id}'
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Upload failed: {str(e)}'
        }), 500


@upload_bp.route('/url', methods=['POST'])
def upload_from_url():
    """
    Capture screenshot from URL (placeholder for M6)
    
    Accepts: JSON with 'url' field
    Returns: JSON with upload status
    """
    data = request.get_json()
    
    if not data or 'url' not in data:
        return jsonify({
            'success': False,
            'error': 'URL is required'
        }), 400
    
    # TODO: Implement in Milestone 6
    return jsonify({
        'success': False,
        'error': 'URL capture feature coming in Milestone 6'
    }), 501