"""
PDF Processing routes blueprint
Handles PDF upload and conversion
"""

from flask import Blueprint, request, jsonify, current_app, send_file
from pathlib import Path
from werkzeug.utils import secure_filename
from loguru import logger
import os

from app.services.pdf_service import create_pdf_service

pdf_bp = Blueprint('pdf', __name__)

ALLOWED_EXTENSIONS = {'pdf'}


def allowed_file(filename: str) -> bool:
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@pdf_bp.route('/upload', methods=['POST'])
def upload_pdf():
    """
    Upload and process PDF file
    
    Accepts: multipart/form-data with 'file' field
    Returns: JSON with converted page images
    """
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No file provided'
        }), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': 'Invalid file type. Only PDF files are allowed'
        }), 400
    
    # Get optional parameters
    start_page = request.form.get('start_page', type=int)
    end_page = request.form.get('end_page', type=int)
    
    page_range = None
    if start_page is not None and end_page is not None:
        page_range = (start_page - 1, end_page)  # Convert to 0-indexed
    
    try:
        # Save uploaded file to temp folder
        filename = secure_filename(file.filename)
        temp_folder = Path(current_app.config['TEMP_FOLDER'])
        temp_folder.mkdir(parents=True, exist_ok=True)
        
        temp_path = temp_folder / filename
        file.save(str(temp_path))
        
        logger.info(f"PDF uploaded: {filename}")
        
        # Create PDF service and process
        service = create_pdf_service(current_app.config)
        result = service.process_pdf(str(temp_path), page_range)
        
        # Clean up temp file
        try:
            os.remove(temp_path)
        except Exception:
            pass
        
        if result.success:
            logger.info(f"PDF processed: {result.total_pages} pages, {len(result.pages)} converted")
            return jsonify({
                'success': True,
                'data': result.to_dict()
            })
        else:
            return jsonify({
                'success': False,
                'error': result.error
            }), 500
            
    except Exception as e:
        logger.error(f"PDF upload error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'PDF processing error: {str(e)}'
        }), 500


@pdf_bp.route('/info', methods=['POST'])
def get_pdf_info():
    """
    Get PDF file information without converting
    
    Accepts: multipart/form-data with 'file' field
    Returns: JSON with PDF metadata
    """
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No file provided'
        }), 400
    
    file = request.files['file']
    
    if not allowed_file(file.filename):
        return jsonify({
            'success': False,
            'error': 'Invalid file type'
        }), 400
    
    try:
        # Save to temp
        filename = secure_filename(file.filename)
        temp_folder = Path(current_app.config['TEMP_FOLDER'])
        temp_folder.mkdir(parents=True, exist_ok=True)
        
        temp_path = temp_folder / filename
        file.save(str(temp_path))
        
        # Get info
        service = create_pdf_service(current_app.config)
        info = service.get_pdf_info(str(temp_path))
        
        # Clean up
        try:
            os.remove(temp_path)
        except Exception:
            pass
        
        if 'error' in info:
            return jsonify({
                'success': False,
                'error': info['error']
            }), 500
        
        return jsonify({
            'success': True,
            'data': info
        })
        
    except Exception as e:
        logger.error(f"PDF info error: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@pdf_bp.route('/status', methods=['GET'])
def pdf_status():
    """
    Check PDF service availability
    
    Returns: JSON with service status
    """
    try:
        import fitz
        pymupdf_available = True
    except ImportError:
        pymupdf_available = False
    
    try:
        from pdf2image import convert_from_path
        pdf2image_available = True
    except ImportError:
        pdf2image_available = False
    
    available = pymupdf_available or pdf2image_available
    
    return jsonify({
        'success': True,
        'data': {
            'available': available,
            'pymupdf_available': pymupdf_available,
            'pdf2image_available': pdf2image_available,
            'message': 'PDF service ready' if available 
                      else 'No PDF library available. Install PyMuPDF: pip install pymupdf'
        }
    })