#!/usr/bin/env python3
"""
OCR Translation Application Entry Point
Run this file to start the Flask development server
"""

from app import create_app
from app.config import Config

app = create_app()

if __name__ == '__main__':
    print(f"""
    ╔══════════════════════════════════════════════════════════╗
    ║         OCR Translation Service Starting...              ║
    ║                                                          ║
    ║   • Frontend:  http://{Config.HOST}:{Config.PORT}                      ║
    ║   • Health:    http://{Config.HOST}:{Config.PORT}/health               ║
    ║   • API Docs:  http://{Config.HOST}:{Config.PORT}/api                  ║
    ║                                                          ║
    ║   Press Ctrl+C to stop the server                        ║
    ╚══════════════════════════════════════════════════════════╝
    """)
    
    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG
    )