# PDF Audiobook Reader Pro

A versatile PDF-to-Audiobook system featuring high-quality AI speech, advanced text extraction, and a modern desktop interface.

## 🌟 Features
- **Modern GUI:** Built with CustomTkinter for a sleek, dark-themed experience.
- **Advanced CLI:** For power users who prefer the terminal.
- **Hybrid TTS:**
  - **Online:** High-quality neural voices via Microsoft Edge TTS.
  - **Offline:** Automatic fallback to system voices (pyttsx3) when offline.
- **Sentence Healing:** Intelligently reassembles sentences broken by PDF line breaks and fixes hyphens.
- **Noise Detection:** Heuristic-based removal of headers, footers, and page numbers.
- **Export Options:** Convert entire chapters or page ranges to MP3 or WAV files.
- **Library Management:** Auto-scans the `my books/` folder for your PDF collection.

## 🛠️ Requirements
- **Python 3.8+**
- **System Dependencies:**
  - `ffmpeg`: Required for merging audio files and exporting to WAV.
  - Audio Player: `vlc`, `ffplay`, or `mpg123` (for real-time playback).

## 🚀 Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/reader.git
   cd reader
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## 📖 Usage
### GUI Version (Recommended)
```bash
python python_prototype/gui_main.py
```
### CLI Version
```bash
python python_prototype/main.py
```

## 📂 Project Structure
- `python_prototype/`: Core application logic.
- `my books/`: Place your PDF files here.
- `audiobooks/`: Output folder for generated MP3/WAV files.
- `config.json`: Stores user preferences and reading progress.

## 🔧 Troubleshooting
- **No Sound:** Ensure you have one of the supported media players installed (`vlc`, `ffplay`, or `mpg123`).
- **FFmpeg Error:** Make sure `ffmpeg` is in your system's PATH.

---
*Note: This project is the Python-based version of the PDF Audiobook system, optimized for desktop usage.*
