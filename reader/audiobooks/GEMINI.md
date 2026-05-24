# Project Memory Anchor: PDF-to-Audiobook (PC Version)

## Project Overview
A high-performance PDF-to-Audiobook system for PC, featuring advanced text extraction and high-quality TTS.

## Current Architecture
- **Universal Prototype (Python):** `python_prototype/`. Features:
  - **Hybrid TTS:** Online Edge-TTS (Neural) + Offline Fallback (pyttsx3).
  - **Sentence Healing:** Logic to reassemble sentences broken by PDF line breaks and fix hyphens.
  - **Library Scanner:** Auto-detects PDFs in `my books/`.
  - **Noise Detection:** Frequency-based heuristic to identify and skip headers/footers.
- **Core Engine (C++):** `core/` and `include/`. Intended for future performance optimization.

## Key Logic (The "Secret Sauce")
- **Sentence Healing:** Strips single newlines but preserves double newlines (paragraphs) to ensure natural TTS prosody.
- **Noise Detection:** Heuristic that identifies repetitive text across pages (headers/footers) to prevent reading page numbers or titles on every page.

## Project Structure
- `my books/`: Input PDFs.
- `audiobooks/`: Output MP3s (descriptive filenames: `Title_page_N.mp3`).
- `config.json`: Stores last read book, page, and user settings.
- `python_prototype/`: Modularized Python source code.

## Roadmap (PC Focused)
1. **GUI Development:** Transition from CLI to a modern desktop interface (e.g., CustomTkinter).
2. **Integrated Player:** Add playback controls (play/pause/skip) directly in the app.
3. **Advanced Extraction:** Refine PDF parsing for complex multi-column layouts.
4. **Voice Customization:** Allow selection of different Edge-TTS voices and speed adjustments.

## Instructions for Resuming
1. Focus on the `python_prototype/` directory.
2. Verified dependencies: `edge-tts`, `pyttsx3`, `pymupdf`, `mpg123` (for playback).
3. Run `python3 python_prototype/main.py` for the current CLI version.
