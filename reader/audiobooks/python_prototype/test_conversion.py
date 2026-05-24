import os
import sys
import asyncio

# Add local libs to path
script_dir = os.path.dirname(os.path.abspath(__file__))
libs_path = os.path.join(script_dir, "libs")
if libs_path not in sys.path:
    sys.path.insert(0, libs_path)

from converter import AudiobookConverter

async def test_conversion():
    converter = AudiobookConverter()
    pdf_path = "/media/abdullah/SSD/reader/my books/Code book.pdf"
    
    print("[Test] Starting conversion of page 12 to WAV...")
    # Convert page 12 (11 to 12)
    output_path = await converter.convert_range(pdf_path, 11, 12, output_format="WAV")
    
    if output_path and os.path.exists(output_path):
        print(f"[Test] Success! WAV file created: {output_path}")
        # Check file size
        size = os.path.getsize(output_path)
        print(f"[Test] File size: {size} bytes")
    else:
        print("[Test] Conversion failed.")

if __name__ == "__main__":
    try:
        asyncio.run(test_conversion())
    except Exception as e:
        print(f"[Error] Conversion diagnostic failed: {e}")
