import asyncio
import os
import json
from tts_engine import TTSEngine
from pdf_parser import PDFParser

class AudiobookApp():
    def __init__(self, config_file="config.json"):
        self.config_file = config_file
        self.tts = TTSEngine()
        self.settings = self.load_settings()
        self.parser = None
        self.library = []

    def scan_library(self):
        """Scans for PDF files in the 'my books' folder."""
        # Get the directory where main.py is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Project root is one level up from python_prototype folder
        project_root = os.path.dirname(script_dir)
        
        # Target the 'my books' folder specifically
        library_dir = os.path.join(project_root, "my books")
        
        # Ensure the directory exists
        if not os.path.exists(library_dir):
            os.makedirs(library_dir)
            
        print(f"[Debug] Scanning for books in: {library_dir}")
        
        self.library = []
        try:
            for root, dirs, files in os.walk(library_dir):
                for file in files:
                    if file.lower().endswith(".pdf"):
                        full_path = os.path.join(root, file)
                        self.library.append(full_path)
        except Exception as e:
            print(f"[Error] Could not scan directory: {e}")
            
        return self.library

    def load_settings(self):
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                settings = json.load(f)
                # Apply stored TTS settings if they exist
                if "voice_settings" in settings:
                    vs = settings["voice_settings"]
                    self.tts.online_voice = vs.get("voice", self.tts.online_voice)
                    self.tts.rate = vs.get("rate", self.tts.rate)
                    self.tts.pitch = vs.get("pitch", self.tts.pitch)
                return settings
        return {"last_file": None, "last_page": 0, "auto_play": True, "voice_settings": {}}

    def save_settings(self):
        self.settings["voice_settings"] = {
            "voice": self.tts.online_voice,
            "rate": self.tts.rate,
            "pitch": self.tts.pitch
        }
        with open(self.config_file, 'w') as f:
            json.dump(self.settings, f, indent=4)

    def get_page_range(self, file_path):
        """Helper to get start and end pages from user."""
        temp_parser = PDFParser(file_path)
        total_pages = temp_parser.doc.page_count
        print(f"This PDF has {total_pages} pages.")
        
        try:
            start_input = input(f"Enter start page (1-{total_pages}, default 1): ")
            start_page = int(start_input) - 1 if start_input else 0
            
            end_input = input(f"Enter end page ({start_page + 1}-{total_pages}, default {total_pages}): ")
            end_page = int(end_input) if end_input else total_pages
        except ValueError:
            print("Invalid input. Using default range.")
            start_page = 0
            end_page = total_pages
            
        return start_page, end_page

    async def start_reading(self, file_path, start_page=0, end_page=None):
        if not os.path.exists(file_path):
            print(f"Error: File {file_path} not found.")
            return

        self.parser = PDFParser(file_path)
        self.parser.detect_noise() # Run advanced cleaning heuristic
        self.settings["last_file"] = file_path
        num_pages = self.parser.doc.page_count
        
        if end_page is None or end_page > num_pages:
            end_page = num_pages

        print(f"--- Reading: {os.path.basename(file_path)} ---")
        print(f"Reading Range: Page {start_page + 1} to {end_page}")
        
        book_title = os.path.splitext(os.path.basename(file_path))[0]
        page_files = []
        
        for page_num in range(start_page, end_page):
            self.settings["last_page"] = page_num
            self.save_settings()
            
            print(f"\n[Page {page_num + 1}/{num_pages}]")
            raw_text = self.parser.extract_text_from_page(page_num)
            clean_text = self.parser.clean_text(raw_text)
            
            if clean_text:
                # Generate descriptive filename
                safe_title = "".join([c for c in book_title if c.isalnum() or c in (' ', '_')]).rstrip()
                output_filename = f"{safe_title}_temp_page_{page_num + 1}.mp3"
                full_output_path = await self.tts.speak(clean_text, output_file=output_filename)
                page_files.append(full_output_path)
                
                # Auto-play if enabled
                if self.settings.get("auto_play", True):
                    print(f"Playing: {output_filename}")
                    self.tts.play_audio(full_output_path)
            else:
                print("Skipping empty page.")

        # MERGE ALL PAGES INTO ONE FILE
        if page_files:
            # Use dynamic name: Title_pStart-End.mp3
            final_filename = f"{safe_title}_p{start_page + 1}-{end_page}.mp3"
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            final_path = os.path.join(project_root, "audiobooks", final_filename)
            
            merged_file = self.tts.merge_audio_files(page_files, final_path)
            if merged_file:
                print(f"\n[Final Audiobook] Created: {final_filename}")

    async def prompt_playback_control(self):
        """Allows user to stop playback mid-process."""
        cmd = input("Type 'stop' to stop playback, or press Enter to continue: ").strip().lower()
        if cmd == 'stop':
            self.tts.stop_audio()
            print("Playback stopped.")

    def show_toc(self):
        if self.parser:
            toc = self.parser.get_toc()
            if toc:
                print("\nTable of Contents:")
                for entry in toc:
                    level, title, page = entry
                    print(f"{'  ' * (level-1)}- {title} (Page {page})")
            else:
                print("No Table of Contents found.")

async def main():
    app = AudiobookApp()
    
    while True:
        print("\n" + "="*40)
        print("   PDF AUDIOBOOK READER PROTOTYPE")
        print("="*40)
        
        # 1. Automatic Book Detection
        print("\n[Detected Books in Library]")
        app.scan_library()
        if app.library:
            for i, book in enumerate(app.library):
                print(f"{i+1}. {os.path.basename(book)}")
        else:
            print("No books found. Place PDFs in the folder to see them here.")

        print("\n[Options]")
        print("L. Load a PDF by manual path")
        print("R. Resume last book")
        print("S. Settings (Voice, Speed, Pitch)")
        print("X. Exit")
        
        choice = input("\nSelect a book number or an option: ").strip().upper()
        
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(app.library):
                file_path = app.library[idx]
                start_page, end_page = app.get_page_range(file_path)
                await app.start_reading(file_path, start_page, end_page)
            else:
                print("Invalid book number.")
        elif choice == "L":
            file_path = input("Enter the full path to the PDF: ").strip('"')
            if not os.path.exists(file_path):
                print("File not found.")
                continue
            start_page, end_page = app.get_page_range(file_path)
            await app.start_reading(file_path, start_page, end_page)
        elif choice == "R":
            last_file = app.settings.get("last_file")
            last_page = app.settings.get("last_page", 0)
            if last_file:
                await app.start_reading(last_file, last_page)
            else:
                print("No recent file found.")
        elif choice == "S":
            print("\n--- Voice Settings ---")
            print(f"Current Voice: {app.tts.online_voice}")
            print(f"Current Rate: {app.tts.rate}")
            print(f"Current Pitch: {app.tts.pitch}")
            
            print("\n[Human-Like Presets]")
            print("1. Storyteller (Slow & Deep)")
            print("2. Relaxed (Natural Pace)")
            print("3. Speed Reader (Fast)")
            print("4. Manual Entry")
            
            preset = input("Select a preset or press Enter to skip: ")
            if preset == "1":
                app.tts.rate = "-10%"
                app.tts.pitch = "-5Hz"
                print("Preset applied: Storyteller")
            elif preset == "2":
                app.tts.rate = "+0%"
                app.tts.pitch = "+0Hz"
                print("Preset applied: Relaxed")
            elif preset == "3":
                app.tts.rate = "+20%"
                app.tts.pitch = "+0Hz"
                print("Preset applied: Speed Reader")
            elif preset == "4":
                new_voice = input("Enter voice name (e.g. en-US-AvaNeural) [Enter to skip]: ")
                if new_voice: app.tts.online_voice = new_voice
                
                new_rate = input("Enter rate (e.g. +10%, -20%) [Enter to skip]: ")
                if new_rate: app.tts.rate = new_rate

                new_pitch = input("Enter pitch (e.g. +5Hz, -10Hz) [Enter to skip]: ")
                if new_pitch: app.tts.pitch = new_pitch
            
            print("Settings updated!")
        elif choice == "X":
            print("Goodbye!")
            break
        else:
            print("Invalid selection.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nPlayback stopped.")
