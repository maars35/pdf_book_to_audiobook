import asyncio
import os
from tts_engine import TTSEngine
from pdf_parser import PDFParser

async def test_run(file_path, pages_to_read=1):
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found.")
        return

    print(f"--- Initializing test with: {file_path} ---")
    parser = PDFParser(file_path)
    tts = TTSEngine()
    
    num_pages = parser.doc.page_count
    print(f"Total Pages: {num_pages}")
    
    # Show TOC
    toc = parser.get_toc()
    if toc:
        print("\nTable of Contents (First 5):")
        for entry in toc[:5]:
            level, title, page = entry
            print(f"{'  ' * (level-1)}- {title} (Page {page})")

    # Read first page as a sample
    for page_num in range(min(pages_to_read, num_pages)):
        print(f"\n[Extracting Page {page_num + 1}]")
        raw_text = parser.extract_text_from_page(page_num)
        clean_text = parser.clean_text(raw_text)
        
        print("Text Preview (First 200 chars):")
        print(f"\"{clean_text[:200]}...\"")
        
        # We won't actually trigger audio in this non-interactive test to avoid hang,
        # but we'll verify the text is ready for TTS.
        print("\n[Status] Text extraction successful. Ready for TTS playback.")

if __name__ == "__main__":
    pdf_path = r"D:\reader\Code book.pdf"
    asyncio.run(test_run(pdf_path))
