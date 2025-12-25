"""
File utilities module
Provides file handling, validation, and processing functions
"""

import os
import uuid
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple, List
from PIL import Image
from werkzeug.utils import secure_filename
from loguru import logger


class FileValidator:
    """Validate uploaded files for security and format compliance"""
    
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp', 'gif'}
    ALLOWED_DOCUMENT_EXTENSIONS = {'pdf'}
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    
    # Image magic bytes for validation
    IMAGE_SIGNATURES = {
        b'\x89PNG\r\n\x1a\n': 'png',
        b'\xff\xd8\xff': 'jpg',
        b'GIF87a': 'gif',
        b'GIF89a': 'gif',
        b'RIFF': 'webp',  # WebP starts with RIFF
        b'BM': 'bmp',
    }
    
    @classmethod
    def validate_extension(cls, filename: str, file_type: str = 'image') -> Tuple[bool, str]:
        """
        Validate file extension
        
        Args:
            filename: Name of the file
            file_type: 'image' or 'document'
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if '.' not in filename:
            return False, "File has no extension"
        
        ext = filename.rsplit('.', 1)[1].lower()
        
        if file_type == 'image':
            if ext not in cls.ALLOWED_IMAGE_EXTENSIONS:
                return False, f"Invalid image format. Allowed: {', '.join(cls.ALLOWED_IMAGE_EXTENSIONS)}"
        elif file_type == 'document':
            if ext not in cls.ALLOWED_DOCUMENT_EXTENSIONS:
                return False, f"Invalid document format. Allowed: {', '.join(cls.ALLOWED_DOCUMENT_EXTENSIONS)}"
        
        return True, ""
    
    @classmethod
    def validate_file_size(cls, file_stream, max_size: int = None) -> Tuple[bool, str]:
        """
        Validate file size
        
        Args:
            file_stream: File stream object
            max_size: Maximum allowed size in bytes
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        max_size = max_size or cls.MAX_FILE_SIZE
        
        # Get file size by seeking to end
        file_stream.seek(0, 2)  # Seek to end
        size = file_stream.tell()
        file_stream.seek(0)  # Reset to beginning
        
        if size > max_size:
            return False, f"File too large. Maximum size: {max_size // (1024*1024)}MB"
        
        if size == 0:
            return False, "File is empty"
        
        return True, ""
    
    @classmethod
    def validate_image_content(cls, file_stream) -> Tuple[bool, str]:
        """
        Validate image by checking magic bytes and trying to open with PIL
        
        Args:
            file_stream: File stream object
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Read first bytes for magic number check
        header = file_stream.read(12)
        file_stream.seek(0)
        
        # Check magic bytes
        is_valid_magic = False
        for signature in cls.IMAGE_SIGNATURES:
            if header.startswith(signature):
                is_valid_magic = True
                break
        
        if not is_valid_magic:
            return False, "Invalid image file content"
        
        # Try to open with PIL for additional validation
        try:
            file_stream.seek(0)
            img = Image.open(file_stream)
            img.verify()  # Verify image integrity
            file_stream.seek(0)
        except Exception as e:
            return False, f"Corrupted image file: {str(e)}"
        
        return True, ""


class FileProcessor:
    """Process and manage uploaded files"""
    
    def __init__(self, origin_folder: str, processed_folder: str, temp_folder: str):
        self.origin_folder = Path(origin_folder)
        self.processed_folder = Path(processed_folder)
        self.temp_folder = Path(temp_folder)
        
        # Ensure directories exist
        for folder in [self.origin_folder, self.processed_folder, self.temp_folder]:
            folder.mkdir(parents=True, exist_ok=True)
    
    def generate_file_id(self, filename: str) -> str:
        """Generate unique file ID with timestamp and UUID"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_id = str(uuid.uuid4())[:8]
        return f"{timestamp}_{unique_id}"
    
    def get_safe_filename(self, filename: str) -> str:
        """Get safe filename, preserving extension"""
        name = secure_filename(filename)
        if not name:
            name = "unnamed"
        return name
    
    def archive_file(self, file_stream, original_filename: str) -> Tuple[str, Path]:
        """
        Archive uploaded file to origin folder
        
        Args:
            file_stream: File stream object
            original_filename: Original filename from upload
            
        Returns:
            Tuple of (file_id, archive_path)
        """
        file_id = self.generate_file_id(original_filename)
        
        # Get extension
        ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
        safe_name = self.get_safe_filename(original_filename.rsplit('.', 1)[0] if '.' in original_filename else original_filename)
        
        # Create archive filename
        archive_filename = f"{file_id}_{safe_name}.{ext}" if ext else f"{file_id}_{safe_name}"
        archive_path = self.origin_folder / archive_filename
        
        # Save file
        file_stream.seek(0)
        with open(archive_path, 'wb') as f:
            f.write(file_stream.read())
        
        logger.info(f"File archived: {archive_path}")
        
        return file_id, archive_path
    
    def get_file_by_id(self, file_id: str) -> Optional[Path]:
        """Find file by ID in origin folder"""
        matching_files = list(self.origin_folder.glob(f"{file_id}*"))
        return matching_files[0] if matching_files else None
    
    def get_all_files(self) -> List[dict]:
        """Get all files in origin folder with metadata"""
        files = []
        for file_path in self.origin_folder.iterdir():
            if file_path.is_file() and not file_path.name.startswith('.'):
                stat = file_path.stat()
                files.append({
                    'file_id': '_'.join(file_path.stem.split('_')[:3]),  # Extract timestamp_uuid part
                    'filename': file_path.name,
                    'path': str(file_path),
                    'size': stat.st_size,
                    'created': stat.st_ctime,
                    'modified': stat.st_mtime,
                    'extension': file_path.suffix.lower().lstrip('.')
                })
        
        # Sort by creation time (newest first)
        files.sort(key=lambda x: x['created'], reverse=True)
        return files
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """Calculate MD5 hash of file"""
        hash_md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def delete_file(self, file_id: str) -> bool:
        """Delete file by ID"""
        file_path = self.get_file_by_id(file_id)
        if file_path and file_path.exists():
            file_path.unlink()
            logger.info(f"File deleted: {file_path}")
            return True
        return False


class ImageProcessor:
    """Process images for OCR and translation"""
    
    @staticmethod
    def get_image_info(image_path: Path) -> dict:
        """Get image metadata"""
        try:
            with Image.open(image_path) as img:
                return {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'size_bytes': image_path.stat().st_size
                }
        except Exception as e:
            logger.error(f"Error getting image info: {e}")
            return {}
    
    @staticmethod
    def create_thumbnail(image_path: Path, output_path: Path, max_size: Tuple[int, int] = (300, 300)) -> Optional[Path]:
        """Create thumbnail for preview"""
        try:
            with Image.open(image_path) as img:
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
                # Handle different formats
                if img.mode in ('RGBA', 'LA'):
                    # Convert to RGB for JPEG
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background
                
                img.save(output_path, 'JPEG', quality=85)
                return output_path
        except Exception as e:
            logger.error(f"Error creating thumbnail: {e}")
            return None
    
    @staticmethod
    def convert_to_rgb(image_path: Path, output_path: Path) -> Optional[Path]:
        """Convert image to RGB format for processing"""
        try:
            with Image.open(image_path) as img:
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                img.save(output_path, 'PNG')
                return output_path
        except Exception as e:
            logger.error(f"Error converting image: {e}")
            return None