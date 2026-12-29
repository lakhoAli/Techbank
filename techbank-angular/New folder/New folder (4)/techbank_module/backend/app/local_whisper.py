"""Local faster-whisper speech recognition. Model loads lazily once per worker."""
import os,tempfile
from functools import lru_cache
from pathlib import Path
from faster_whisper import WhisperModel

@lru_cache(maxsize=1)
def model():
    return WhisperModel(
        os.getenv('WHISPER_MODEL','small'),
        device=os.getenv('WHISPER_DEVICE','cpu'),
        compute_type=os.getenv('WHISPER_COMPUTE_TYPE','int8'),
        cpu_threads=int(os.getenv('WHISPER_CPU_THREADS','4')))

def transcribe_bytes(audio:bytes,suffix:str='.webm'):
    """Decode using PyAV, transcribe and always remove temporary audio."""
    path=None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix,delete=False) as tmp:
            tmp.write(audio);path=tmp.name
        segments,info=model().transcribe(path,language='en',beam_size=5,vad_filter=True)
        # segments is a lazy generator: force iteration while temp file exists.
        text=' '.join(segment.text.strip() for segment in segments).strip()
        return {'text':text,'language':info.language,'duration_seconds':round(info.duration,2)}
    finally:
        if path:Path(path).unlink(missing_ok=True)
