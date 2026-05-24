import pyttsx3
import asyncio
import edge_tts
import socket
import os

import subprocess

class TTSEngine:
    def __init__(self, offline_voice_index=0, online_voice="en-US-AvaNeural"):
        self.offline_engine = pyttsx3.init() if 'pyttsx3' in globals() else None
        self.online_voice = online_voice
        self.is_online = self.check_connectivity()
        self.playback_process = None
        
        # Human-like defaults
        self.rate = "+0%"   # e.g., +10% or -10%
        self.pitch = "+0Hz" # e.g., +5Hz or -5Hz
        self.volume = "+0%"
        
        # Configure offline voices
        if self.offline_engine:
            voices = self.offline_engine.getProperty('voices')
            if voices:
                self.offline_engine.setProperty('voice', voices[offline_voice_index].id)
            self.offline_engine.setProperty('rate', 150) # Moderate speed

    def get_audio_duration(self, file_path):
        """Returns duration of audio file in seconds using ffprobe."""
        try:
            cmd = [
                "ffprobe", "-v", "error", "-show_entries",
                "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", 
                file_path
            ]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            return float(result.stdout.strip())
        except Exception as e:
            print(f"[Error] Could not get duration: {e}")
            return 0

    def play_audio(self, file_path, volume="+0%"):
        """Plays audio using available system players with volume control."""
        if self.playback_process:
            self.playback_process.terminate()
            
        # Volume handling for different players
        # For mpg123, volume is -f (1.0 = 100%) or -g (gain)
        # We'll stick to a simple mapping or just use a general approach
        
        players = [
            ["vlc", "--intf", "dummy", "--play-and-exit", "--gain", "1.0"], # VLC gain is 0-8
            ["ffplay", "-nodisp", "-autoexit", "-volume", "100"], # ffplay 0-100
            ["mpg123", "-q"],
            ["paplay"],
        ]
        
        # Note: True volume control during playback usually requires a player-specific API
        # Here we just set initial volume. 
        
        for cmd in players:
            try:
                self.playback_process = subprocess.Popen(cmd + [file_path], 
                                                        stdout=subprocess.DEVNULL, 
                                                        stderr=subprocess.PIPE,
                                                        text=True)
                return True
            except FileNotFoundError:
                continue
        
        print("[Error] No system player found.")
        return False

    def check_player_errors(self):
        """Checks if the current player process has reported any errors."""
        if self.playback_process and self.playback_process.poll() is not None:
            _, stderr = self.playback_process.communicate()
            if stderr:
                print(f"[Player Error] {stderr.strip()}")
                return stderr
        return None

    def stop_audio(self):
        if self.playback_process:
            self.playback_process.terminate()
            self.playback_process = None

    def merge_audio_files(self, file_list, output_file):
        """Merges multiple MP3 files into one using ffmpeg."""
        if not file_list:
            return None
        
        if len(file_list) == 1:
            # Just rename/move if there's only one
            if os.path.exists(output_file):
                os.remove(output_file)
            os.rename(file_list[0], output_file)
            return output_file

        # Create a temporary file for ffmpeg concat
        concat_list_path = "concat_list.txt"
        with open(concat_list_path, "w") as f:
            for file_path in file_list:
                # ffmpeg requires absolute paths or escaped relative ones
                abs_path = os.path.abspath(file_path)
                f.write(f"file '{abs_path}'\n")

        try:
            print(f"[Merging] Combining {len(file_list)} pages into {output_file}...")
            cmd = [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", 
                "-i", concat_list_path, "-c", "copy", output_file
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            
            # Clean up temporary page files
            for file_path in file_list:
                try:
                    os.remove(file_path)
                except:
                    pass
            os.remove(concat_list_path)
            
            print(f"[Success] Merged file created: {output_file}")
            return output_file
        except subprocess.CalledProcessError as e:
            print(f"[Error] Failed to merge audio: {e}")
            return None
        except Exception as e:
            print(f"[Error] An unexpected error occurred during merge: {e}")
            return None

    def check_connectivity(self, host="8.8.8.8", port=53, timeout=3):
        """Checks if the system has internet access."""
        try:
            socket.setdefaulttimeout(timeout)
            socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
            return True
        except socket.error:
            return False

    def _humanize_ssml(self, text):
        """
        Wraps text in SSML with extra pauses and prosody adjustments 
        for a more natural 'storyteller' feel.
        """
        # Escape special characters for SSML
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        
        # Add subtle pauses after sentences and paragraphs
        # <break time='500ms'/> adds a half-second pause
        text = text.replace(". ", ". <break time='400ms'/> ")
        text = text.replace("! ", "! <break time='400ms'/> ")
        text = text.replace("? ", "? <break time='400ms'/> ")
        text = text.replace("\n\n", "\n\n<break time='800ms'/>")
        
        ssml = f"""
        <speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>
            <voice name='{self.online_voice}'>
                <prosody rate='{self.rate}' pitch='{self.pitch}' volume='{self.volume}'>
                    {text}
                </prosody>
            </voice>
        </speak>
        """
        return ssml.strip()

    async def speak_online(self, text, output_file=None):
        """Uses Edge TTS for high-quality online speech, saved to the audiobooks folder."""
        # Get project root
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        output_dir = os.path.join(project_root, "audiobooks")
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        if output_file is None:
            output_file = os.path.join(output_dir, "temp_audio.mp3")
        else:
            # Check if output_file is already a path or just a name
            if not os.path.dirname(output_file):
                output_file = os.path.join(output_dir, output_file)
            
        ssml = self._humanize_ssml(text)
        
        # Refined approach: Use direct parameters for stability.
        # We can still apply 'humanization' to the text (like pauses) before passing it.
        # Note: If edge-tts supports SSML directly in your version, we could use that,
        # but standard params are safer across versions.
        
        communicate = edge_tts.Communicate(
            text, 
            self.online_voice, 
            rate=self.rate, 
            pitch=self.pitch, 
            volume=self.volume
        )
        
        await communicate.save(output_file)
        print(f"[Online TTS] Audio saved to {output_file} (Voice: {self.online_voice})")
        return output_file

    def speak_offline(self, text):
        """Uses pyttsx3 for offline speech."""
        print("[Offline TTS] Speaking...")
        self.offline_engine.say(text)
        self.offline_engine.runAndWait()

    async def speak(self, text, output_file=None):
        """Balanced approach: tries online first, then falls back to offline."""
        self.is_online = self.check_connectivity()
        
        if self.is_online:
            try:
                return await self.speak_online(text, output_file)
            except Exception as e:
                print(f"Online TTS failed: {e}. Falling back to offline...")
                self.speak_offline(text)
                return output_file # Return the path anyway for playback
        else:
            self.speak_offline(text)
            return output_file # Return the path anyway for playback

if __name__ == "__main__":
    # Test the engine
    engine = TTSEngine()
    test_text = "Welcome to your personalized audiobook reader. This is a test of the balanced TTS system."
    asyncio.run(engine.speak(test_text))
