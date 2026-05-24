import os
import asyncio
import subprocess
from tts_engine import TTSEngine
from pdf_parser import PDFParser

class AudiobookConverter:
    def __init__(self, tts_engine=None):
        self.tts = tts_engine or TTSEngine()
        self.is_running = False
        self._stop_requested = False

    async def convert_range(self, pdf_path, start_page, end_page, output_format="MP3", progress_callback=None):
        """
        Converts a range of pages into a single MP3 or WAV file.
        :param pdf_path: Path to the PDF.
        :param start_page: 0-indexed start page.
        :param end_page: 0-indexed end page (exclusive).
        :param output_format: "MP3" or "WAV".
        :param progress_callback: Function taking (current_page, total_pages, status_text).
        """
        self.is_running = True
        self._stop_requested = False
        
        parser = PDFParser(pdf_path)
        book_title = os.path.splitext(os.path.basename(pdf_path))[0]
        safe_title = "".join([c for c in book_title if c.isalnum() or c in (' ', '_')]).rstrip()
        
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        temp_dir = os.path.join(project_root, "audiobooks", "temp_conversion")
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

        total_to_process = end_page - start_page
        page_files = []

        try:
            for i, page_num in enumerate(range(start_page, end_page)):
                if self._stop_requested:
                    if progress_callback: progress_callback(i, total_to_process, "Cancelled")
                    break
                
                if progress_callback:
                    progress_callback(i, total_to_process, f"Processing Page {page_num + 1}...")

                raw_text = parser.extract_text_from_page(page_num)
                clean_text = parser.clean_text(raw_text)
                
                if clean_text:
                    temp_name = f"{safe_title}_p{page_num + 1}.mp3"
                    temp_path = os.path.join(temp_dir, temp_name)
                    # Speak to temporary MP3
                    await self.tts.speak(clean_text, output_file=temp_path)
                    page_files.append(temp_path)
                else:
                    print(f"[Converter] Skipping empty page {page_num + 1}")

            if page_files and not self._stop_requested:
                if progress_callback: progress_callback(total_to_process, total_to_process, "Merging files...")
                
                final_ext = output_format.lower()
                final_name = f"{safe_title}_p{start_page + 1}-{end_page}.{final_ext}"
                final_path = os.path.join(project_root, "audiobooks", final_name)

                if output_format == "WAV":
                    # For WAV, we merge as MP3 first (to use the concat logic) then convert to WAV
                    # Or we can convert each page to WAV then concat. Concatting MP3 is easier.
                    temp_merged_mp3 = os.path.join(temp_dir, "temp_merged.mp3")
                    self.tts.merge_audio_files(page_files, temp_merged_mp3)
                    self._convert_mp3_to_wav(temp_merged_mp3, final_path)
                    os.remove(temp_merged_mp3)
                else:
                    self.tts.merge_audio_files(page_files, final_path)

                if progress_callback: progress_callback(total_to_process, total_to_process, f"Complete: {final_name}")
                return final_path

        finally:
            self.is_running = False
            # Cleanup temp_dir if possible, though merge_audio_files might have already done it
            # To be safe, we'll keep it for now or rely on tts.merge_audio_files cleanup.
            pass

    def stop(self):
        self._stop_requested = True

    def _convert_mp3_to_wav(self, mp3_path, wav_path):
        """Converts MP3 to WAV using ffmpeg."""
        try:
            cmd = ["ffmpeg", "-y", "-i", mp3_path, wav_path]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return wav_path
        except Exception as e:
            print(f"[Converter] Error converting to WAV: {e}")
            return None

if __name__ == "__main__":
    # Quick test logic could go here
    pass
