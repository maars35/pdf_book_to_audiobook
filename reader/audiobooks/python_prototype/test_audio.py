import os
import sys
import asyncio

# Add local libs to path
script_dir = os.path.dirname(os.path.abspath(__file__))
libs_path = os.path.join(script_dir, "libs")
if libs_path not in sys.path:
    sys.path.insert(0, libs_path)

from tts_engine import TTSEngine

async def test_playback():
    engine = TTSEngine()
    test_text = "This is a diagnostic test of the audio playback system. If you hear this, the pipeline is working correctly."
    print(f"[Test] Generating audio for: '{test_text}'")
    
    # Try online TTS
    output_file = await engine.speak(test_text, output_file="test_diagnostic.mp3")
    print(f"[Test] Audio saved to: {output_file}")
    
    if os.path.exists(output_file):
        print("[Test] Attempting playback...")
        success = engine.play_audio(output_file)
        if success:
            print("[Test] Playback process started. Waiting 5 seconds...")
            await asyncio.sleep(5)
            engine.stop_audio()
            print("[Test] Playback stopped.")
        else:
            print("[Test] Failed to start playback.")
    else:
        print("[Test] Audio file was not created.")

if __name__ == "__main__":
    try:
        asyncio.run(test_playback())
    except Exception as e:
        print(f"[Error] Diagnostic failed: {e}")
        import traceback
        traceback.print_exc()
