"""
Web Screenshot Service Module
Handles capturing screenshots from URLs
"""

import asyncio
import os
from pathlib import Path
from typing import Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlparse
import hashlib
import aiohttp
from loguru import logger

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    logger.warning("Playwright not available, web screenshot feature disabled")


@dataclass
class ScreenshotResult:
    """Result of screenshot operation"""
    success: bool
    file_path: Optional[str]
    url: str
    filename: Optional[str] = None
    width: int = 0
    height: int = 0
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'file_path': self.file_path,
            'url': self.url,
            'filename': self.filename,
            'width': self.width,
            'height': self.height,
            'error': self.error
        }


class WebScreenshotService:
    """
    Service for capturing screenshots from web URLs
    Uses Playwright for full page rendering
    """
    
    def __init__(
        self,
        output_folder: str,
        viewport_width: int = 1920,
        viewport_height: int = 1080,
        full_page: bool = False,
        timeout: int = 30000
    ):
        self.output_folder = Path(output_folder)
        self.viewport_width = viewport_width
        self.viewport_height = viewport_height
        self.full_page = full_page
        self.timeout = timeout
        
        # Ensure output folder exists
        self.output_folder.mkdir(parents=True, exist_ok=True)
    
    def _generate_filename(self, url: str) -> str:
        """Generate unique filename from URL"""
        # Parse URL to get domain
        parsed = urlparse(url)
        domain = parsed.netloc.replace('.', '_').replace(':', '_')
        
        # Create hash of full URL for uniqueness
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        
        # Generate timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        return f"web_{domain}_{timestamp}_{url_hash}.png"
    
    def _validate_url(self, url: str) -> Tuple[bool, str]:
        """Validate URL format"""
        if not url:
            return False, "URL is required"
        
        # Add protocol if missing
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        try:
            parsed = urlparse(url)
            if not parsed.netloc:
                return False, "Invalid URL format"
            return True, url
        except Exception as e:
            return False, f"URL parsing error: {str(e)}"
    
    async def capture_async(
        self,
        url: str,
        full_page: Optional[bool] = None,
        wait_for: Optional[str] = None,
        delay: int = 0
    ) -> ScreenshotResult:
        """
        Capture screenshot from URL asynchronously
        
        Args:
            url: Target URL
            full_page: Capture full scrollable page (overrides default)
            wait_for: CSS selector to wait for before capture
            delay: Additional delay in ms after page load
            
        Returns:
            ScreenshotResult with file info or error
        """
        if not PLAYWRIGHT_AVAILABLE:
            return ScreenshotResult(
                success=False,
                file_path=None,
                url=url,
                error="Playwright not installed. Run: pip install playwright && playwright install chromium"
            )
        
        # Validate URL
        is_valid, url_or_error = self._validate_url(url)
        if not is_valid:
            return ScreenshotResult(
                success=False,
                file_path=None,
                url=url,
                error=url_or_error
            )
        url = url_or_error
        
        # Generate output filename
        filename = self._generate_filename(url)
        output_path = self.output_folder / filename
        
        try:
            async with async_playwright() as p:
                # Launch browser
                browser = await p.chromium.launch(headless=True)
                
                # Create context with viewport
                context = await browser.new_context(
                    viewport={
                        'width': self.viewport_width,
                        'height': self.viewport_height
                    },
                    device_scale_factor=1
                )
                
                # Create page
                page = await context.new_page()
                
                # Navigate to URL
                await page.goto(url, timeout=self.timeout, wait_until='networkidle')
                
                # Wait for specific element if specified
                if wait_for:
                    try:
                        await page.wait_for_selector(wait_for, timeout=10000)
                    except Exception:
                        logger.warning(f"Selector {wait_for} not found, continuing anyway")
                
                # Additional delay if specified
                if delay > 0:
                    await asyncio.sleep(delay / 1000)
                
                # Take screenshot
                use_full_page = full_page if full_page is not None else self.full_page
                await page.screenshot(
                    path=str(output_path),
                    full_page=use_full_page
                )
                
                # Get page dimensions
                dimensions = await page.evaluate('''() => {
                    return {
                        width: document.documentElement.scrollWidth,
                        height: document.documentElement.scrollHeight
                    }
                }''')
                
                # Close browser
                await browser.close()
                
                logger.info(f"Screenshot captured: {output_path}")
                
                return ScreenshotResult(
                    success=True,
                    file_path=str(output_path),
                    url=url,
                    filename=filename,
                    width=dimensions.get('width', self.viewport_width),
                    height=dimensions.get('height', self.viewport_height)
                )
                
        except Exception as e:
            logger.error(f"Screenshot capture failed: {str(e)}")
            return ScreenshotResult(
                success=False,
                file_path=None,
                url=url,
                error=f"Screenshot failed: {str(e)}"
            )
    
    def capture(
        self,
        url: str,
        full_page: Optional[bool] = None,
        wait_for: Optional[str] = None,
        delay: int = 0
    ) -> ScreenshotResult:
        """
        Capture screenshot from URL (synchronous wrapper)
        
        Args:
            url: Target URL
            full_page: Capture full scrollable page
            wait_for: CSS selector to wait for
            delay: Additional delay in ms
            
        Returns:
            ScreenshotResult
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                self.capture_async(url, full_page, wait_for, delay)
            )
        finally:
            loop.close()


def create_screenshot_service(config: dict) -> WebScreenshotService:
    """
    Factory function to create screenshot service
    
    Args:
        config: Application configuration dictionary
        
    Returns:
        Configured WebScreenshotService instance
    """
    return WebScreenshotService(
        output_folder=config.get('ORIGIN_FOLDER', 'output/origin'),
        viewport_width=config.get('SCREENSHOT_VIEWPORT_WIDTH', 1920),
        viewport_height=config.get('SCREENSHOT_VIEWPORT_HEIGHT', 1080),
        full_page=config.get('SCREENSHOT_FULL_PAGE', False),
        timeout=config.get('SCREENSHOT_TIMEOUT', 30000)
    )