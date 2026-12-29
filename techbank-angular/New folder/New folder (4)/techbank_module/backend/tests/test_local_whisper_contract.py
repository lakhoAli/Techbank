from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_local_transcription_wired():
 source=(ROOT/'backend/app/voice_recruiter.py').read_text()
 assert 'run_in_threadpool(transcribe_bytes' in source
 assert 'transcription_slots' in source
 assert 'STT_ENDPOINT' not in source
 assert 'mock_voice_turns' in source
 assert 'communication_feedback' in source

def test_local_service_cleanup_and_cache():
 source=(ROOT/'backend/app/local_whisper.py').read_text()
 assert '@lru_cache(maxsize=1)' in source
 assert 'unlink(missing_ok=True)' in source
 assert 'vad_filter=True' in source
