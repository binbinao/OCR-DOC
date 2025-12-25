"""
PDF Processing Service Module
Handles PDF upload, parsing and conversion to images
"""

import os
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import hashlib
from loguru import logger

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False
    logger.warning("PyMuPDF not available, PDF processing feature disabled")

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    logger.warning("pdf2image not available as fallback")


@dataclass
class PDFPageResult:
    """Result for a single PDF page"""
    page_number: int
    file_path: str
    filename: str
    width: int
    height: int


@dataclass
class PDFProcessResult:
    """Result of PDF processing operation"""
    success: bool
    source_path: str
    total_pages: int
    pages: List[PDFPageResult]
    error: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'success': self.success,
            'source_path': self.source_path,
            'total_pages': self.total_pages,
            'pages': [
                {
                    'page_number': p.page_number,
                    'file_path': p.file_path,
                    'filename': p.filename,
                    'width': p.width,
                    'height': p.height
                }
                for p in self.pages
            ],
            'error': self.error
        }


class PDFProcessingService:
    """
    Service for processing PDF files
    Converts PDF pages to images for OCR processing
    """
    
    def __init__(
        self,
        output_folder: str,
        dpi: int = 200,
        image_format: str = 'png',
        max_pages: Optional[int] = None
    ):
        self.output_folder = Path(output_folder)
        self.dpi = dpi
        self.image_format = image_format.lower()
        self.max_pages = max_pages
        
        # Ensure output folder exists
        self.output_folder.mkdir(parents=True, exist_ok=True)
    
    def _generate_base_name(self, pdf_path: str) -> str:
        """Generate base name for output files"""
        path = Path(pdf_path)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        # Hash for uniqueness
        file_hash = hashlib.md5(str(path.absolute()).encode()).hexdigest()[:6]
        return f"pdf_{path.stem}_{timestamp}_{file_hash}"
    
    def _convert_with_pymupdf(
        self,
        pdf_path: str,
        base_name: str,
        page_range: Optional[Tuple[int, int]] = None
    ) -> List[PDFPageResult]:
        """
        Convert PDF to images using PyMuPDF
        
        Args:
            pdf_path: Path to PDF file
            base_name: Base name for output files
            page_range: Optional (start, end) page range (0-indexed)
            
        Returns:
            List of PDFPageResult for each page
        """
        results = []
        
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        
        # Determine page range
        start_page = page_range[0] if page_range else 0
        end_page = page_range[1] if page_range else total_pages
        
        # Apply max_pages limit
        if self.max_pages:
            end_page = min(end_page, start_page + self.max_pages)
        
        # Convert each page
        for page_num in range(start_page, end_page):
            page = doc[page_num]
            
            # Calculate zoom factor for desired DPI
            # Default PDF resolution is 72 DPI
            zoom = self.dpi / 72
            matrix = fitz.Matrix(zoom, zoom)
            
            # Render page to pixmap
            pixmap = page.get_pixmap(matrix=matrix)
            
            # Generate filename
            filename = f"{base_name}_page{page_num + 1:03d}.{self.image_format}"
            output_path = self.output_folder / filename
            
            # Save image
            pixmap.save(str(output_path))
            
            results.append(PDFPageResult(
                page_number=page_num + 1,
                file_path=str(output_path),
                filename=filename,
                width=pixmap.width,
                height=pixmap.height
            ))
            
            logger.debug(f"Converted PDF page {page_num + 1} to {output_path}")
        
        doc.close()
        return results
    
    def _convert_with_pdf2image(
        self,
        pdf_path: str,
        base_name: str,
        page_range: Optional[Tuple[int, int]] = None
    ) -> List[PDFPageResult]:
        """
        Convert PDF to images using pdf2image (fallback)
        
        Args:
            pdf_path: Path to PDF file
            base_name: Base name for output files
            page_range: Optional (start, end) page range (1-indexed for pdf2image)
            
        Returns:
            List of PDFPageResult for each page
        """
        results = []
        
        # Prepare conversion parameters
        kwargs = {
            'dpi': self.dpi,
            'fmt': self.image_format
        }
        
        if page_range:
            kwargs['first_page'] = page_range[0] + 1  # pdf2image uses 1-indexed
            kwargs['last_page'] = page_range[1]
        
        if self.max_pages:
            if 'last_page' in kwargs:
                kwargs['last_page'] = min(kwargs['last_page'], kwargs.get('first_page', 1) + self.max_pages - 1)
            else:
                kwargs['last_page'] = self.max_pages
        
        # Convert PDF to images
        images = convert_from_path(pdf_path, **kwargs)
        
        # Save each image
        start_page = page_range[0] if page_range else 0
        for idx, image in enumerate(images):
            page_num = start_page + idx + 1
            filename = f"{base_name}_page{page_num:03d}.{self.image_format}"
            output_path = self.output_folder / filename
            
            image.save(str(output_path), self.image_format.upper())
            
            results.append(PDFPageResult(
                page_number=page_num,
                file_path=str(output_path),
                filename=filename,
                width=image.width,
                height=image.height
            ))
            
            logger.debug(f"Converted PDF page {page_num} to {output_path}")
        
        return results
    
    def process_pdf(
        self,
        pdf_path: str,
        page_range: Optional[Tuple[int, int]] = None
    ) -> PDFProcessResult:
        """
        Process PDF file and convert to images
        
        Args:
            pdf_path: Path to PDF file
            page_range: Optional (start, end) page range (0-indexed)
            
        Returns:
            PDFProcessResult with converted page images
        """
        # Validate PDF file
        path = Path(pdf_path)
        if not path.exists():
            return PDFProcessResult(
                success=False,
                source_path=pdf_path,
                total_pages=0,
                pages=[],
                error="PDF file not found"
            )
        
        if path.suffix.lower() != '.pdf':
            return PDFProcessResult(
                success=False,
                source_path=pdf_path,
                total_pages=0,
                pages=[],
                error="File is not a PDF"
            )
        
        # Generate base name for output files
        base_name = self._generate_base_name(pdf_path)
        
        try:
            # Try PyMuPDF first (faster and more reliable)
            if PYMUPDF_AVAILABLE:
                doc = fitz.open(pdf_path)
                total_pages = len(doc)
                doc.close()
                
                pages = self._convert_with_pymupdf(pdf_path, base_name, page_range)
                
            # Fallback to pdf2image
            elif PDF2IMAGE_AVAILABLE:
                # Get total pages (need to convert first page to count)
                images = convert_from_path(pdf_path, dpi=72, last_page=1)
                # Re-open to get page count
                from PyPDF2 import PdfReader
                reader = PdfReader(pdf_path)
                total_pages = len(reader.pages)
                
                pages = self._convert_with_pdf2image(pdf_path, base_name, page_range)
                
            else:
                return PDFProcessResult(
                    success=False,
                    source_path=pdf_path,
                    total_pages=0,
                    pages=[],
                    error="No PDF processing library available. Install PyMuPDF: pip install pymupdf"
                )
            
            logger.info(f"Processed PDF: {pdf_path}, {len(pages)} pages converted")
            
            return PDFProcessResult(
                success=True,
                source_path=pdf_path,
                total_pages=total_pages,
                pages=pages
            )
            
        except Exception as e:
            logger.error(f"PDF processing failed: {str(e)}")
            return PDFProcessResult(
                success=False,
                source_path=pdf_path,
                total_pages=0,
                pages=[],
                error=f"PDF processing failed: {str(e)}"
            )
    
    def get_pdf_info(self, pdf_path: str) -> dict:
        """
        Get PDF file information without converting
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary with PDF metadata
        """
        if not PYMUPDF_AVAILABLE:
            return {'error': 'PyMuPDF not available'}
        
        try:
            doc = fitz.open(pdf_path)
            info = {
                'total_pages': len(doc),
                'metadata': doc.metadata,
                'is_encrypted': doc.is_encrypted,
                'page_sizes': []
            }
            
            # Get size of first few pages
            for i in range(min(5, len(doc))):
                page = doc[i]
                rect = page.rect
                info['page_sizes'].append({
                    'page': i + 1,
                    'width': rect.width,
                    'height': rect.height
                })
            
            doc.close()
            return info
            
        except Exception as e:
            return {'error': str(e)}


def create_pdf_service(config: dict) -> PDFProcessingService:
    """
    Factory function to create PDF processing service
    
    Args:
        config: Application configuration dictionary
        
    Returns:
        Configured PDFProcessingService instance
    """
    return PDFProcessingService(
        output_folder=config.get('ORIGIN_FOLDER', 'output/origin'),
        dpi=config.get('PDF_DPI', 200),
        image_format=config.get('PDF_IMAGE_FORMAT', 'png'),
        max_pages=config.get('PDF_MAX_PAGES')
    )