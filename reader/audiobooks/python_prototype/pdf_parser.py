import fitz # PyMuPDF
import re
import os
import pytesseract
from PIL import Image
import io

class PDFParser:
    def __init__(self, file_path):
        self.file_path = file_path
        self.doc = fitz.open(file_path)
        self.metadata = self.doc.metadata
        self.common_patterns = [
            r"Page \d+ of \d+",
            r"^\d+$", # Just a page number
            r"^Chapter \d+$", # Chapter headings (might want to keep these but clean them)
        ]
        self.ocr_enabled = False

    def get_toc(self):
        """Returns the Table of Contents."""
        return self.doc.get_toc()

    def extract_text_from_page(self, page_num):
        """Extracts text from a specific page, handling multi-column layouts and OCR if needed."""
        page = self.doc.load_page(page_num)
        
        # 1. Try standard text extraction first
        # "blocks" helps maintain reading order in multi-column PDFs
        blocks = page.get_text("blocks")
        
        # Sort blocks by vertical then horizontal position to handle columns
        # Improved heuristic: group by vertical position with some tolerance
        blocks.sort(key=lambda b: (b[1], b[0]))
        
        text_blocks = [block[4] for block in blocks if block[4].strip()]
        text = "\n".join(text_blocks)

        # 2. If text is very short/empty and OCR is enabled, try OCR
        if self.ocr_enabled and len(text.strip()) < 50:
            print(f"[OCR] Low text count ({len(text.strip())}), attempting OCR on page {page_num+1}...")
            text = self.perform_ocr(page)
            
        return text

    def perform_ocr(self, page):
        """Performs OCR on a page using Tesseract."""
        try:
            # Render page to image (higher DPI for better OCR)
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # Use Tesseract
            ocr_text = pytesseract.image_to_string(img)
            return ocr_text
        except Exception as e:
            print(f"[OCR Error] {e}")
            return ""

    def clean_text(self, text):
        """
        Applies advanced cleaning and 'Sentence Healing' to reassemble 
        sentences broken by PDF line breaks.
        """
        if not text: return ""
        
        # 1. Basic Cleaning (Patterns)
        cleaned = text
        for pattern in self.common_patterns:
            cleaned = re.sub(pattern, "", cleaned, flags=re.MULTILINE)
        
        # 2. Remove detected headers/footers
        if hasattr(self, 'detected_headers_footers'):
            for noise in self.detected_headers_footers:
                cleaned = cleaned.replace(noise, "")

        # 3. SENTENCE HEALING: 
        # Identify single newlines (usually line breaks) vs double newlines (paragraphs).
        
        # Step A: Normalize all line endings to \n
        cleaned = cleaned.replace('\r\n', '\n')
        
        # Step B: Temporarily mark paragraph breaks
        cleaned = re.sub(r'\n\s*\n', '[[PARAGRAPH]]', cleaned)
        
        # Step C: Replace remaining single newlines with a space
        cleaned = cleaned.replace('\n', ' ')
        
        # Step D: Fix hyphenated words broken across lines
        cleaned = re.sub(r'(\w+)-\s+(\w+)', r'\1\2', cleaned)
        
        # Step E: Restore paragraph breaks
        cleaned = cleaned.replace('[[PARAGRAPH]]', '\n\n')
        
        # 4. Final Polish
        cleaned = re.sub(r' +', ' ', cleaned) # Collapse multiple spaces
        return cleaned.strip()

    def detect_noise(self, sample_pages=50):
        """
        Heuristic to detect repetitive headers/footers by comparing 
        the first and last blocks of multiple pages.
        """
        header_candidates = {}
        footer_candidates = {}
        total_samples = min(sample_pages, self.doc.page_count)
        
        for i in range(total_samples):
            page = self.doc.load_page(i)
            blocks = page.get_text("blocks")
            if not blocks: continue
            
            # Sort blocks to find top (header) and bottom (footer)
            blocks.sort(key=lambda b: b[1])
            
            # Use top 2 blocks and bottom 2 blocks
            for b in blocks[:2]:
                text = b[4].strip()
                if len(text) > 3:
                    header_candidates[text] = header_candidates.get(text, 0) + 1
            for b in blocks[-2:]:
                text = b[4].strip()
                if len(text) > 3:
                    footer_candidates[text] = footer_candidates.get(text, 0) + 1
            
        # Threshold: 60% of sample pages
        threshold = total_samples * 0.6
        self.detected_headers_footers = [
            text for text, count in header_candidates.items() if count >= threshold
        ] + [
            text for text, count in footer_candidates.items() if count >= threshold
        ]
        
        if self.detected_headers_footers:
            print(f"[Advanced Cleaning] Detected {len(self.detected_headers_footers)} noise patterns.")

    def __del__(self):
        if hasattr(self, 'doc'):
            self.doc.close()

if __name__ == "__main__":
    print("PDF Parser with OCR support initialized.")
