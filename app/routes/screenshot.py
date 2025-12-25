"""
Web Screenshot routes blueprint
Handles web page screenshot capture
"""

from flask import Blueprint, request, jsonify, current_app
from loguru import logger

from app.services.screenshot_service import create_screenshot_service

screenshot_bp = Blueprint('screenshot', __name__)


@screenshot_bp.route('/capture', methods=['POST'])
def capture_screenshot():
    """
    Capture screenshot from URL
    
    Accepts: JSON with 'url' and optional parameters
    Returns: JSON with screenshot result
    """
    data = request.get_json() or {}
    url = data.get('url')
    
    if not url:
        return jsonify({
            'success': False,
            'error': 'URL is required'
        }), 400
    
    # Get optional parameters
    full_page = data.get('full_page', False)
    wait_for = data.get('wait_for')  # CSS selector
    delay = data.get('delay', 0)  # ms
    
    try:
        # Create screenshot service
        service = create_screenshot_service(current_app.config)
        
        # Capture screenshot
        result = service.capture(
            url=url,
            full_page=full_page,
            wait_for=wait_for,
            delay=delay
        )
        
        if result.success:
            logger.info(f"Screenshot captured for {url}")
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
        logger.error(f"Screenshot error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Screenshot error: {str(e)}'
        }), 500


@screenshot_bp.route('/status', methods=['GET'])
def screenshot_status():
    """
    Check screenshot service availability
    
    Returns: JSON with service status
    """
    try:
        from playwright.async_api import async_playwright
        playwright_available = True
    except ImportError:
        playwright_available = False
    
    return jsonify({
        'success': True,
        'data': {
            'playwright_available': playwright_available,
            'message': 'Screenshot service ready' if playwright_available 
                      else 'Playwright not installed. Run: pip install playwright && playwright install chromium'
        }
    })