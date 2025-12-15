"""Document preprocessing service for handling various file formats."""
import io
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
import PyPDF2
from docx import Document

from config.logging_config import DebugLogger


@dataclass
class PreprocessResult:
    success: bool
    content: Optional[str] = None
    error_message: Optional[str] = None
    file_type: Optional[str] = None
    file_size_kb: float = 0.0


class DocumentPreprocessor:
    MAX_FILE_SIZE_KB = 10240
    ALLOWED_TYPES = {".pdf", ".docx", ".doc", ".txt"}
    
    def __init__(self):
        self.logger = DebugLogger("DocumentPreprocessor")
    
    def process_file(self, file_content: bytes, filename: str) -> PreprocessResult:
        try:
            file_ext = Path(filename).suffix.lower()
            file_size_kb = len(file_content) / 1024
            
            if not self._validate_file(file_ext, file_size_kb):
                return PreprocessResult(
                    success=False,
                    error_message=f"Invalid file: {filename}. Allowed types: {', '.join(self.ALLOWED_TYPES)}, Max size: {self.MAX_FILE_SIZE_KB}KB",
                    file_type=file_ext,
                    file_size_kb=file_size_kb
                )
            
            if file_ext == ".pdf":
                return self._process_pdf(file_content, file_size_kb)
            elif file_ext in [".docx", ".doc"]:
                return self._process_docx(file_content, file_size_kb)
            elif file_ext == ".txt":
                return self._process_txt(file_content, file_size_kb)
            else:
                return PreprocessResult(
                    success=False,
                    error_message=f"Unsupported file type: {file_ext}",
                    file_type=file_ext,
                    file_size_kb=file_size_kb
                )
        except Exception as e:
            self.logger.error(f"Preprocessing error: {str(e)}")
            return PreprocessResult(
                success=False,
                error_message=f"Processing failed: {str(e)}"
            )
    
    def process_text(self, text: str) -> PreprocessResult:
        try:
            if not text or not text.strip():
                return PreprocessResult(
                    success=False,
                    error_message="Text content is empty"
                )
            
            cleaned = self._clean_text(text)
            return PreprocessResult(
                success=True,
                content=cleaned,
                file_type="text",
                file_size_kb=len(cleaned.encode()) / 1024
            )
        except Exception as e:
            self.logger.error(f"Text processing error: {str(e)}")
            return PreprocessResult(
                success=False,
                error_message=f"Text processing failed: {str(e)}"
            )
    
    def _validate_file(self, file_ext: str, file_size_kb: float) -> bool:
        if file_ext not in self.ALLOWED_TYPES:
            return False
        if file_size_kb > self.MAX_FILE_SIZE_KB:
            return False
        return True
    
    def _process_pdf(self, file_content: bytes, file_size_kb: float) -> PreprocessResult:
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
            
            cleaned = self._clean_text(text)
            return PreprocessResult(
                success=True,
                content=cleaned,
                file_type="pdf",
                file_size_kb=file_size_kb
            )
        except Exception as e:
            self.logger.error(f"PDF extraction error: {str(e)}")
            return PreprocessResult(
                success=False,
                error_message=f"Failed to extract PDF: {str(e)}",
                file_type="pdf",
                file_size_kb=file_size_kb
            )
    
    def _process_docx(self, file_content: bytes, file_size_kb: float) -> PreprocessResult:
        try:
            doc = Document(io.BytesIO(file_content))
            text = "\n".join([para.text for para in doc.paragraphs])
            
            cleaned = self._clean_text(text)
            return PreprocessResult(
                success=True,
                content=cleaned,
                file_type="docx",
                file_size_kb=file_size_kb
            )
        except Exception as e:
            self.logger.error(f"DOCX extraction error: {str(e)}")
            return PreprocessResult(
                success=False,
                error_message=f"Failed to extract DOCX: {str(e)}",
                file_type="docx",
                file_size_kb=file_size_kb
            )
    
    def _process_txt(self, file_content: bytes, file_size_kb: float) -> PreprocessResult:
        try:
            text = file_content.decode("utf-8", errors="replace")
            cleaned = self._clean_text(text)
            return PreprocessResult(
                success=True,
                content=cleaned,
                file_type="txt",
                file_size_kb=file_size_kb
            )
        except Exception as e:
            self.logger.error(f"TXT processing error: {str(e)}")
            return PreprocessResult(
                success=False,
                error_message=f"Failed to process TXT: {str(e)}",
                file_type="txt",
                file_size_kb=file_size_kb
            )
    
    def _clean_text(self, text: str) -> str:
        lines = text.split("\n")
        cleaned_lines = [line.strip() for line in lines if line.strip()]
        return "\n".join(cleaned_lines)
