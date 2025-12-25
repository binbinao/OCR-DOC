"""
Image Renderer Service Module
Handles rendering translated text onto images with proper positioning and styling
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import os
from loguru import logger


@dataclass
class TextRenderConfig:
    """Configuration for text rendering"""
    font_path: Optional[str] = None
    default_font_size: int = 16
    min_font_size: int = 8
    max_font_size: int = 72
    text_color: Tuple[int, int, int] = (0, 0, 0)  # Black
    background_color: Optional[Tuple[int, int, int]] = (255, 255, 255)  # White
    padding: int = 2
    auto_size: bool = True


class FontManager:
    """Manages font loading and caching"""
    
    # Common font paths for different operating systems
    SYSTEM_FONTS = [
        # macOS
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        # Windows
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
    ]
    
    def __init__(self, custom_font_path: Optional[str] = None):
        self.custom_font_path = custom_font_path
        self._font_cache: Dict[int, ImageFont.FreeTypeFont] = {}
        self._available_font: Optional[str] = None
        self._find_available_font()
    
    def _find_available_font(self):
        """Find an available system font"""
        if self.custom_font_path and os.path.exists(self.custom_font_path):
            self._available_font = self.custom_font_path
            logger.info(f"Using custom font: {self.custom_font_path}")
            return
        
        for font_path in self.SYSTEM_FONTS:
            if os.path.exists(font_path):
                self._available_font = font_path
                logger.info(f"Using system font: {font_path}")
                return
        
        logger.warning("No system font found, using default PIL font")
        self._available_font = None
    
    def get_font(self, size: int) -> ImageFont.FreeTypeFont:
        """Get font with specified size (cached)"""
        if size in self._font_cache:
            return self._font_cache[size]
        
        try:
            if self._available_font:
                font = ImageFont.truetype(self._available_font, size)
            else:
                # Use default bitmap font
                font = ImageFont.load_default()
        except Exception as e:
            logger.warning(f"Failed to load font: {e}, using default")
            font = ImageFont.load_default()
        
        self._font_cache[size] = font
        return font


class ImageRenderer:
    """
    Renders translated text onto images
    Handles text positioning, font sizing, and background coverage
    """
    
    def __init__(self, config: Optional[TextRenderConfig] = None):
        self.config = config or TextRenderConfig()
        self.font_manager = FontManager(self.config.font_path)
    
    def calculate_font_size(
        self, 
        text: str, 
        max_width: int, 
        max_height: int,
        draw: ImageDraw.Draw
    ) -> int:
        """
        Calculate optimal font size to fit text within bounding box
        
        Args:
            text: Text to render
            max_width: Maximum width available
            max_height: Maximum height available
            draw: ImageDraw instance for measuring
            
        Returns:
            Optimal font size
        """
        if not self.config.auto_size:
            return self.config.default_font_size
        
        # Binary search for optimal font size
        low = self.config.min_font_size
        high = min(self.config.max_font_size, max_height)
        optimal_size = low
        
        while low <= high:
            mid = (low + high) // 2
            font = self.font_manager.get_font(mid)
            
            # Get text bounding box
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            if text_width <= max_width - 2 * self.config.padding and \
               text_height <= max_height - 2 * self.config.padding:
                optimal_size = mid
                low = mid + 1
            else:
                high = mid - 1
        
        return max(optimal_size, self.config.min_font_size)
    
    def get_background_color(
        self, 
        image: Image.Image, 
        bbox: Tuple[int, int, int, int]
    ) -> Tuple[int, int, int]:
        """
        Sample dominant background color from region around text
        Uses corner sampling and mode detection to find the actual background
        
        Args:
            image: Source image
            bbox: Bounding box (x, y, width, height)
            
        Returns:
            RGB color tuple
        """
        from collections import Counter
        
        x, y, w, h = bbox
        pixels = []
        
        # Expand sampling area slightly outside the bbox to get true background
        margin = 3
        sample_x1 = max(0, x - margin)
        sample_y1 = max(0, y - margin)
        sample_x2 = min(image.width, x + w + margin)
        sample_y2 = min(image.height, y + h + margin)
        
        # Sample corners of the expanded region (most likely to be background)
        corner_positions = [
            (sample_x1, sample_y1),  # Top-left
            (sample_x2 - 1, sample_y1),  # Top-right
            (sample_x1, sample_y2 - 1),  # Bottom-left
            (sample_x2 - 1, sample_y2 - 1),  # Bottom-right
        ]
        
        for px, py in corner_positions:
            if 0 <= px < image.width and 0 <= py < image.height:
                pixel = image.getpixel((px, py))
                if isinstance(pixel, tuple):
                    pixels.append(pixel[:3])  # Take RGB only
                else:
                    pixels.append((pixel, pixel, pixel))
        
        # Also sample along edges outside the text area
        # Top edge (above text)
        if y > 0:
            for px in range(x, min(x + w, image.width), max(1, w // 5)):
                py = max(0, y - 2)
                pixel = image.getpixel((px, py))
                if isinstance(pixel, tuple):
                    pixels.append(pixel[:3])
                else:
                    pixels.append((pixel, pixel, pixel))
        
        # Bottom edge (below text)  
        if y + h < image.height:
            for px in range(x, min(x + w, image.width), max(1, w // 5)):
                py = min(image.height - 1, y + h + 1)
                pixel = image.getpixel((px, py))
                if isinstance(pixel, tuple):
                    pixels.append(pixel[:3])
                else:
                    pixels.append((pixel, pixel, pixel))
        
        if not pixels:
            return self.config.background_color or (255, 255, 255)
        
        # Find the most common color (mode) - this is likely the background
        # Round colors to reduce noise (group similar colors)
        def round_color(c, precision=8):
            return tuple((v // precision) * precision for v in c)
        
        rounded_pixels = [round_color(p) for p in pixels]
        color_counts = Counter(rounded_pixels)
        most_common_rounded = color_counts.most_common(1)[0][0]
        
        # Find the original pixel closest to the most common rounded color
        best_pixel = pixels[0]
        best_diff = float('inf')
        for p in pixels:
            if round_color(p) == most_common_rounded:
                diff = sum(abs(a - b) for a, b in zip(p, most_common_rounded))
                if diff < best_diff:
                    best_diff = diff
                    best_pixel = p
        
        return best_pixel
    
    def get_text_color(
        self, 
        background_color: Tuple[int, int, int]
    ) -> Tuple[int, int, int]:
        """
        Determine text color based on background brightness
        
        Args:
            background_color: RGB background color
            
        Returns:
            RGB text color (black or white)
        """
        # Calculate luminance
        r, g, b = background_color
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        
        # Use black text on light backgrounds, white on dark
        return (0, 0, 0) if luminance > 0.5 else (255, 255, 255)
    
    def render_text_block(
        self,
        image: Image.Image,
        draw: ImageDraw.Draw,
        text: str,
        bbox: Tuple[int, int, int, int],
        use_background_sampling: bool = True
    ) -> None:
        """
        Render a single text block onto the image
        
        Args:
            image: Source image
            draw: ImageDraw instance
            text: Text to render
            bbox: Bounding box (x, y, width, height)
            use_background_sampling: Whether to sample background color
        """
        x, y, w, h = bbox
        
        # Clamp bbox to image boundaries
        img_width, img_height = image.size
        
        # Ensure x, y are within bounds
        x = max(0, min(x, img_width - 1))
        y = max(0, min(y, img_height - 1))
        
        # Ensure width and height don't exceed image bounds
        w = min(w, img_width - x)
        h = min(h, img_height - y)
        
        # Skip if bbox is too small after clamping
        if w < 5 or h < 5:
            logger.warning(f"Skipping text block '{text[:20]}...' - bbox too small after clamping: ({x}, {y}, {w}, {h})")
            return
        
        # Get background color (sample before expanding bbox)
        if use_background_sampling:
            bg_color = self.get_background_color(image, (x, y, w, h))
        else:
            bg_color = self.config.background_color or (255, 255, 255)
        
        # Get appropriate text color
        text_color = self.get_text_color(bg_color)
        
        # Calculate font size based on original height (match original text size)
        # Use height-based sizing to maintain visual consistency
        target_font_size = max(h - 2, self.config.min_font_size)
        target_font_size = min(target_font_size, self.config.max_font_size)
        font = self.font_manager.get_font(target_font_size)
        
        # Measure text dimensions with target font
        text_bbox_measure = draw.textbbox((0, 0), text, font=font)
        text_width = text_bbox_measure[2] - text_bbox_measure[0]
        text_height = text_bbox_measure[3] - text_bbox_measure[1]
        
        # Expand width if translated text is longer
        # Keep the starting x position but extend width as needed
        expanded_w = max(w, text_width + 4)  # Add small padding
        
        # Make sure expanded area doesn't go beyond image boundary
        if x + expanded_w > img_width:
            expanded_w = img_width - x
        
        # Ensure height is sufficient
        expanded_h = max(h, text_height + 2)
        if y + expanded_h > img_height:
            expanded_h = img_height - y
        
        # Draw background rectangle to cover original text and accommodate new text
        draw.rectangle(
            [x, y, x + expanded_w, y + expanded_h],
            fill=bg_color
        )
        
        # Position text: align left, vertically centered
        text_x = x + 1  # Small left padding
        text_y = y + (expanded_h - text_height) // 2
        
        # Draw text
        draw.text(
            (text_x, text_y),
            text,
            font=font,
            fill=text_color
        )
    
    def render_image(
        self,
        source_path: str,
        output_path: str,
        translated_blocks: List[Dict]
    ) -> bool:
        """
        Render all translated text blocks onto an image
        
        Args:
            source_path: Path to source image
            output_path: Path for output image
            translated_blocks: List of translation blocks with text and bbox
            
        Returns:
            True if successful
        """
        try:
            # Load image
            image = Image.open(source_path)
            
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Create drawing context
            draw = ImageDraw.Draw(image)
            
            # Render each text block
            for block in translated_blocks:
                text = block.get('translated_text', '')
                bbox = block.get('bbox', (0, 0, 100, 30))
                
                if not text.strip():
                    continue
                
                # Ensure bbox is tuple of ints
                if isinstance(bbox, list):
                    bbox = tuple(int(v) for v in bbox)
                
                self.render_text_block(image, draw, text, bbox)
                logger.debug(f"Rendered text '{text[:20]}...' at {bbox}")
            
            # Save output image
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)
            
            image.save(output_path, quality=95)
            logger.info(f"Saved rendered image to {output_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to render image: {str(e)}")
            return False


@dataclass
class RenderResult:
    """Result of image rendering operation"""
    success: bool
    source_path: str
    output_path: Optional[str]
    blocks_rendered: int
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'source_path': self.source_path,
            'output_path': self.output_path,
            'blocks_rendered': self.blocks_rendered,
            'error': self.error
        }


class ImageProcessingService:
    """
    High-level service for processing images with OCR and translation
    Orchestrates the full pipeline: OCR -> Translation -> Rendering
    """
    
    def __init__(
        self, 
        origin_folder: str,
        processed_folder: str,
        render_config: Optional[TextRenderConfig] = None
    ):
        self.origin_folder = Path(origin_folder)
        self.processed_folder = Path(processed_folder)
        self.renderer = ImageRenderer(render_config)
        
        # Ensure output directory exists
        self.processed_folder.mkdir(parents=True, exist_ok=True)
    
    def generate_output_filename(self, source_filename: str) -> str:
        """Generate output filename with _translated suffix"""
        path = Path(source_filename)
        return f"{path.stem}_translated{path.suffix}"
    
    def render_translation(
        self,
        source_path: str,
        translated_blocks: List[Dict],
        output_filename: Optional[str] = None
    ) -> RenderResult:
        """
        Render translated text onto image
        
        Args:
            source_path: Path to source image
            translated_blocks: List of translation results
            output_filename: Optional custom output filename
            
        Returns:
            RenderResult with operation status
        """
        source = Path(source_path)
        
        if not source.exists():
            return RenderResult(
                success=False,
                source_path=str(source),
                output_path=None,
                blocks_rendered=0,
                error="Source file not found"
            )
        
        # Generate output path
        if output_filename:
            output_path = self.processed_folder / output_filename
        else:
            output_path = self.processed_folder / self.generate_output_filename(source.name)
        
        # Render image
        success = self.renderer.render_image(
            str(source),
            str(output_path),
            translated_blocks
        )
        
        if success:
            return RenderResult(
                success=True,
                source_path=str(source),
                output_path=str(output_path),
                blocks_rendered=len(translated_blocks)
            )
        else:
            return RenderResult(
                success=False,
                source_path=str(source),
                output_path=None,
                blocks_rendered=0,
                error="Failed to render image"
            )


def create_image_processing_service(config: dict) -> ImageProcessingService:
    """
    Factory function to create image processing service
    
    Args:
        config: Application configuration dictionary
        
    Returns:
        Configured ImageProcessingService instance
    """
    render_config = TextRenderConfig(
        font_path=config.get('RENDER_FONT_PATH'),
        default_font_size=config.get('RENDER_DEFAULT_FONT_SIZE', 16),
        min_font_size=config.get('RENDER_MIN_FONT_SIZE', 8),
        max_font_size=config.get('RENDER_MAX_FONT_SIZE', 72)
    )
    
    return ImageProcessingService(
        origin_folder=config.get('ORIGIN_FOLDER', 'output/origin'),
        processed_folder=config.get('PROCESSED_FOLDER', 'output/processed'),
        render_config=render_config
    )