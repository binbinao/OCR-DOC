"""
Main routes blueprint
Handles the main page and static content
"""

from flask import Blueprint, render_template, jsonify

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')


@main_bp.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'OCR Translation Service',
        'version': '1.0.0'
    })