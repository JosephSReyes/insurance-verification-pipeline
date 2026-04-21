"""Image file handler with OCR using pytesseract."""

from pathlib import Path

from PIL import Image, ImageEnhance
import pytesseract

from .base import BaseHandler


class ImageHandler(BaseHandler):
    """
    Handler for image files using OCR.

    Extracts text from images using pytesseract (Tesseract OCR).
    Supports PNG, JPG, JPEG, TIFF, BMP formats.

    Note: Requires Tesseract OCR to be installed on the system.
    Windows: https://github.com/UB-Mannheim/tesseract/wiki
    """

    SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.tiff', '.bmp'}

    def __init__(self, language: str = 'eng', preprocess: bool = True):
        """
        Initialize image handler.

        Args:
            language: Tesseract language code (default: 'eng' for English)
            preprocess: Whether to apply preprocessing (grayscale, contrast)
        """
        self.language = language
        self.preprocess = preprocess

        # Optional: Set tesseract path if not in system PATH
        # Uncomment and adjust path if needed:
        # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

    def process(self, file_path: Path) -> str:
        """
        Process image file and extract text via OCR.

        Args:
            file_path: Path to image file

        Returns:
            Extracted text from OCR

        Raises:
            Exception: If OCR fails or image cannot be opened
        """
        self.validate_file(file_path)

        image = Image.open(file_path)
        try:
            # Apply preprocessing if enabled
            if self.preprocess:
                image = self._preprocess_image(image)

            # Perform OCR
            text = pytesseract.image_to_string(image, lang=self.language)

            return text.strip()
        finally:
            image.close()

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image to improve OCR accuracy.

        Applies:
        - Grayscale conversion
        - Contrast enhancement

        Args:
            image: PIL Image object

        Returns:
            Preprocessed image
        """
        # Convert to grayscale
        if image.mode != 'L':
            image = image.convert('L')

        # Enhance contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(2.0)

        return image
