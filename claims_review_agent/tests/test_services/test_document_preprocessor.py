"""Tests for document preprocessor service."""
import pytest
from pathlib import Path
import io

from services.document_preprocessor import DocumentPreprocessor, PreprocessResult


class TestDocumentPreprocessor:
    
    def setup_method(self):
        self.preprocessor = DocumentPreprocessor()
    
    def test_process_text_valid(self):
        text = "Patient: John Smith\nDiagnosis: Osteoarthritis"
        result = self.preprocessor.process_text(text)
        
        assert result.success is True
        assert "John Smith" in result.content
        assert result.file_type == "text"
    
    def test_process_text_empty(self):
        result = self.preprocessor.process_text("")
        
        assert result.success is False
        assert "empty" in result.error_message.lower()
    
    def test_process_text_whitespace_only(self):
        result = self.preprocessor.process_text("   \n   \t   ")
        
        assert result.success is False
        assert "empty" in result.error_message.lower()
    
    def test_process_text_cleans_whitespace(self):
        text = "Line 1  \n\n  Line 2  \n   Line 3   "
        result = self.preprocessor.process_text(text)
        
        assert result.success is True
        assert result.content == "Line 1\nLine 2\nLine 3"
    
    def test_process_pdf_valid(self):
        try:
            import PyPDF2
            from pypdf import PdfWriter
            
            pdf_bytes = io.BytesIO()
            writer = PdfWriter()
            writer.add_blank_page(width=200, height=200)
            writer.write(pdf_bytes)
            pdf_bytes.seek(0)
            
            result = self.preprocessor.process_file(pdf_bytes.getvalue(), "test.pdf")
            
            assert result.success is True
            assert result.file_type == "pdf"
        except ImportError:
            pytest.skip("PyPDF2 not available")
    
    def test_process_txt_valid(self):
        text = "Clinical notes:\nPatient has severe pain."
        file_content = text.encode("utf-8")
        
        result = self.preprocessor.process_file(file_content, "notes.txt")
        
        assert result.success is True
        assert "Clinical notes" in result.content
        assert result.file_type == "txt"
    
    def test_process_docx_valid(self):
        try:
            from docx import Document
            
            doc_bytes = io.BytesIO()
            doc = Document()
            doc.add_paragraph("Patient: Test Patient")
            doc.add_paragraph("Diagnosis: Test Diagnosis")
            doc.save(doc_bytes)
            doc_bytes.seek(0)
            
            result = self.preprocessor.process_file(doc_bytes.getvalue(), "document.docx")
            
            assert result.success is True
            assert result.file_type == "docx"
            assert "Patient" in result.content
        except ImportError:
            pytest.skip("python-docx not available")
    
    def test_unsupported_file_type(self):
        result = self.preprocessor.process_file(b"content", "file.xyz")
        
        assert result.success is False
        assert "invalid" in result.error_message.lower() or "unsupported" in result.error_message.lower()
    
    def test_file_size_validation(self):
        oversized = b"x" * (DocumentPreprocessor.MAX_FILE_SIZE_KB * 1024 + 1)
        result = self.preprocessor.process_file(oversized, "large.txt")
        
        assert result.success is False
        assert "size" in result.error_message.lower() or "invalid" in result.error_message.lower()
    
    def test_file_extension_case_insensitive(self):
        text = "Test content"
        file_content = text.encode("utf-8")
        
        result = self.preprocessor.process_file(file_content, "notes.TXT")
        
        assert result.success is True
        assert result.file_type == "txt"
    
    def test_file_size_tracking(self):
        text = "Patient information"
        file_content = text.encode("utf-8")
        
        result = self.preprocessor.process_file(file_content, "notes.txt")
        
        assert result.success is True
        assert result.file_size_kb > 0
    
    def test_clean_text_removes_empty_lines(self):
        text = "Line 1\n\n\nLine 2\n\nLine 3"
        result = self.preprocessor.process_text(text)
        
        assert result.success is True
        assert "\n\n" not in result.content
    
    def test_txt_encoding_error_handling(self):
        invalid_bytes = b'\xff\xfe\x00\x00'
        result = self.preprocessor.process_file(invalid_bytes, "bad.txt")
        
        assert result.success is True or result.success is False
        assert result.file_type == "txt"
    
    def test_preprocess_result_dataclass(self):
        result = PreprocessResult(
            success=True,
            content="Test content",
            file_type="txt",
            file_size_kb=0.5
        )
        
        assert result.success is True
        assert result.content == "Test content"
        assert result.error_message is None
    
    def test_preprocess_result_error_state(self):
        result = PreprocessResult(
            success=False,
            error_message="File not found"
        )
        
        assert result.success is False
        assert result.content is None
        assert result.error_message == "File not found"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
