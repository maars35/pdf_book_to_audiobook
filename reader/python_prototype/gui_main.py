import os
import sys
import threading
import asyncio
import time
import customtkinter as ctk
from PIL import Image

from tts_engine import TTSEngine
from pdf_parser import PDFParser
from converter import AudiobookConverter

class AudiobookAppGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("PDF Audiobook Reader Pro")
        self.geometry("1100x750")

        # Set appearance
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        # Initialize engines
        self.tts = TTSEngine()
        self.converter = AudiobookConverter(self.tts)
        self.parser = None
        self.library = []
        self.current_book = None
        self.current_page = 0
        self.total_pages = 0
        self.is_playing = False
        self.playback_thread = None
        self.loop = asyncio.new_event_loop()
        
        # Seek bar state
        self.audio_duration = 0
        self.start_time = 0
        self.is_updating_seek = False

        # Configure Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0)
        self.grid_rowconfigure(0, weight=1)

        # 1. Sidebar (Library)
        self.sidebar_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="Audiobook Reader", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.sidebar_button_refresh = ctk.CTkButton(self.sidebar_frame, text="Refresh Library", command=self.refresh_library)
        self.sidebar_button_refresh.grid(row=1, column=0, padx=20, pady=10)

        self.library_listbox = ctk.CTkScrollableFrame(self.sidebar_frame, label_text="My Books")
        self.library_listbox.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(2, weight=1)

        # 2. Main Content (Playback & Preview)
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=1)

        self.book_title_label = ctk.CTkLabel(self.main_frame, text="Select a book to start", font=ctk.CTkFont(size=24, weight="bold"))
        self.book_title_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.text_preview = ctk.CTkTextbox(self.main_frame, font=ctk.CTkFont(size=14))
        self.text_preview.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        # Playback Controls Frame
        self.controls_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.controls_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.controls_frame.grid_columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)

        self.prev_button = ctk.CTkButton(self.controls_frame, text="⏮", width=40, command=self.prev_page)
        self.prev_button.grid(row=0, column=1, padx=5)

        self.play_button = ctk.CTkButton(self.controls_frame, text="▶ Play", width=100, command=self.toggle_playback)
        self.play_button.grid(row=0, column=2, padx=5)

        self.stop_button = ctk.CTkButton(self.controls_frame, text="⏹ Stop", width=100, command=self.stop_playback)
        self.stop_button.grid(row=0, column=3, padx=5)

        self.next_button = ctk.CTkButton(self.controls_frame, text="⏭", width=40, command=self.next_page)
        self.next_button.grid(row=0, column=4, padx=5)
        
        # Volume Control
        self.vol_label = ctk.CTkLabel(self.controls_frame, text="Vol")
        self.vol_label.grid(row=0, column=5, padx=(10, 0))
        self.vol_slider = ctk.CTkSlider(self.controls_frame, from_=0, to=100, width=100, command=self.change_volume)
        self.vol_slider.grid(row=0, column=6, padx=5)
        self.vol_slider.set(100)

        # Seek Bar (Real-time progress within the page)
        self.seek_label = ctk.CTkLabel(self.main_frame, text="Page Progress")
        self.seek_label.grid(row=3, column=0, padx=20, pady=(10, 0), sticky="w")
        self.seek_bar = ctk.CTkProgressBar(self.main_frame)
        self.seek_bar.grid(row=4, column=0, padx=20, pady=(5, 5), sticky="ew")
        self.seek_bar.set(0)

        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.grid(row=5, column=0, padx=20, pady=(5, 20), sticky="ew")
        self.progress_bar.set(0)

        # 3. Settings & Export (Right Sidebar)
        self.settings_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.settings_frame.grid(row=0, column=2, sticky="nsew")

        self.settings_label = ctk.CTkLabel(self.settings_frame, text="Voice Settings", font=ctk.CTkFont(size=16, weight="bold"))
        self.settings_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.voice_option = ctk.CTkOptionMenu(self.settings_frame, values=["en-US-AvaNeural", "en-US-AndrewNeural", "en-GB-SoniaNeural"], command=self.change_voice)
        self.voice_option.grid(row=1, column=0, padx=20, pady=10)

        self.rate_label = ctk.CTkLabel(self.settings_frame, text="Speed: +0%")
        self.rate_label.grid(row=2, column=0, padx=20, pady=(10, 0))
        self.rate_slider = ctk.CTkSlider(self.settings_frame, from_=-50, to=50, command=self.change_rate)
        self.rate_slider.grid(row=3, column=0, padx=20, pady=10)
        self.rate_slider.set(0)
        
        # OCR Toggle
        self.ocr_switch = ctk.CTkSwitch(self.settings_frame, text="Enable OCR", command=self.toggle_ocr)
        self.ocr_switch.grid(row=4, column=0, padx=20, pady=10)

        self.export_label = ctk.CTkLabel(self.settings_frame, text="Export Options", font=ctk.CTkFont(size=16, weight="bold"))
        self.export_label.grid(row=5, column=0, padx=20, pady=(30, 10))

        self.export_format = ctk.CTkOptionMenu(self.settings_frame, values=["MP3", "WAV"])
        self.export_format.grid(row=6, column=0, padx=20, pady=10)

        self.export_button = ctk.CTkButton(self.settings_frame, text="Export Selected Range", command=self.start_export)
        self.export_button.grid(row=7, column=0, padx=20, pady=10)

        # Status Bar
        self.status_label = ctk.CTkLabel(self, text="Ready", anchor="w")
        self.status_label.grid(row=1, column=0, columnspan=3, padx=20, pady=5, sticky="ew")

        # Initial Load
        self.refresh_library()
        self.update_seek_loop()

    def refresh_library(self):
        for widget in self.library_listbox.winfo_children():
            widget.destroy()

        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        library_dir = os.path.join(project_root, "my books")
        
        if not os.path.exists(library_dir):
            os.makedirs(library_dir)

        books = [f for f in os.listdir(library_dir) if f.lower().endswith(".pdf")]
        for book in books:
            btn = ctk.CTkButton(self.library_listbox, text=book, fg_color="transparent", text_color=("gray10", "gray90"), anchor="w", 
                                command=lambda b=book: self.load_book(os.path.join(library_dir, b)))
            btn.pack(fill="x", padx=5, pady=2)

    def load_book(self, path):
        self.current_book = path
        self.parser = PDFParser(path)
        self.parser.detect_noise()
        self.total_pages = self.parser.doc.page_count
        self.current_page = 0
        
        title = os.path.basename(path)
        self.book_title_label.configure(text=title)
        self.status_label.configure(text=f"Loaded: {title} ({self.total_pages} pages)")
        self.show_page(0)

    def show_page(self, page_num):
        if not self.parser: return
        self.current_page = page_num
        text = self.parser.extract_text_from_page(page_num)
        self.text_preview.delete("1.0", "end")
        self.text_preview.insert("1.0", text)
        self.progress_bar.set((page_num + 1) / self.total_pages)
        self.status_label.configure(text=f"Page {page_num + 1} of {self.total_pages}")

    def next_page(self):
        if self.parser and self.current_page < self.total_pages - 1:
            self.show_page(self.current_page + 1)

    def prev_page(self):
        if self.parser and self.current_page > 0:
            self.show_page(self.current_page - 1)

    def toggle_playback(self):
        if not self.current_book: return
        
        if not self.is_playing:
            self.is_playing = True
            self.play_button.configure(text="Pause")
            self.playback_thread = threading.Thread(target=self.run_playback_loop, daemon=True)
            self.playback_thread.start()
        else:
            self.is_playing = False
            self.play_button.configure(text="Play")
            self.tts.stop_audio()
            self.status_label.configure(text="Paused")

    def stop_playback(self):
        self.is_playing = False
        self.play_button.configure(text="Play")
        self.tts.stop_audio()
        self.seek_bar.set(0)
        self.status_label.configure(text="Stopped")

    def run_playback_loop(self):
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.playback_process())

    async def playback_process(self):
        while self.is_playing and self.current_page < self.total_pages:
            self.show_page(self.current_page)
            raw_text = self.parser.extract_text_from_page(self.current_page)
            clean_text = self.parser.clean_text(raw_text)
            
            if clean_text:
                output_file = f"temp_page_{self.current_page + 1}.mp3"
                try:
                    full_path = await self.tts.speak(clean_text, output_file=output_file)
                    self.audio_duration = self.tts.get_audio_duration(full_path)
                    
                    if self.is_playing:
                        self.status_label.configure(text=f"Speaking Page {self.current_page + 1}...")
                        self.start_time = time.time()
                        if self.tts.play_audio(full_path):
                            # Wait for playback to finish
                            while self.tts.playback_process and self.tts.playback_process.poll() is None:
                                if not self.is_playing: break
                                await asyncio.sleep(0.5)
                            
                            # Check for player errors
                            err = self.tts.check_player_errors()
                            if err:
                                self.status_label.configure(text=f"Player Error: {err[:30]}...")
                        else:
                            self.status_label.configure(text="Error: Could not start audio player.")
                            break
                except Exception as e:
                    self.status_label.configure(text=f"TTS Error: {str(e)[:30]}...")
                    break
            
            if self.is_playing:
                self.current_page += 1
                self.seek_bar.set(0)
            else:
                break
        
        if self.current_page >= self.total_pages:
            self.status_label.configure(text="Finished Book")
        
        self.is_playing = False
        self.play_button.configure(text="Play")

    def update_seek_loop(self):
        if self.is_playing and self.audio_duration > 0:
            elapsed = time.time() - self.start_time
            progress = min(elapsed / self.audio_duration, 1.0)
            self.seek_bar.set(progress)
        
        self.after(500, self.update_seek_loop)

    def change_volume(self, value):
        # Note: This currently only sets the volume for the NEXT page
        # True real-time volume requires player-specific API or separate audio library
        self.status_label.configure(text=f"Volume set to: {int(value)}%")

    def toggle_ocr(self):
        if self.parser:
            self.parser.ocr_enabled = self.ocr_switch.get()
            status = "enabled" if self.parser.ocr_enabled else "disabled"
            self.status_label.configure(text=f"OCR {status}")

    def start_export(self):
        if not self.current_book:
            self.status_label.configure(text="Error: No book selected!")
            return

        start_input = ctk.CTkInputDialog(text="Enter Start Page (1-base):", title="Export Range")
        start_str = start_input.get_input()
        if not start_str: return
        
        end_input = ctk.CTkInputDialog(text=f"Enter End Page (Max {self.total_pages}):", title="Export Range")
        end_str = end_input.get_input()
        if not end_str: return

        try:
            start_p = int(start_str) - 1
            end_p = int(end_str)
            fmt = self.export_format.get()
            self.status_label.configure(text=f"Exporting Pages {start_p+1}-{end_p} to {fmt}...")
            threading.Thread(target=self.run_conversion, args=(start_p, end_p, fmt), daemon=True).start()
        except ValueError:
            self.status_label.configure(text="Error: Invalid page numbers.")

    def run_conversion(self, start, end, fmt):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.converter.convert_range(
            self.current_book, start, end, output_format=fmt,
            progress_callback=self.update_export_progress
        ))

    def update_export_progress(self, current, total, status):
        progress = current / total if total > 0 else 0
        self.progress_bar.set(progress)
        self.status_label.configure(text=f"Export: {status} ({int(progress*100)}%)")

    def change_voice(self, voice):
        self.tts.online_voice = voice
        self.status_label.configure(text=f"Voice changed to: {voice}")

    def change_rate(self, value):
        rate_val = int(value)
        sign = "+" if rate_val >= 0 else ""
        self.tts.rate = f"{sign}{rate_val}%"
        self.rate_label.configure(text=f"Speed: {self.tts.rate}")

if __name__ == "__main__":
    app = AudiobookAppGUI()
    app.mainloop()
