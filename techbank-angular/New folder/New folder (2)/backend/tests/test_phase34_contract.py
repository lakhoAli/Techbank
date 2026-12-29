from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_voice_and_recruiter_endpoints():
 s=(ROOT/'backend/app/voice_recruiter.py').read_text()
 for route in ['/voice/question','/voice/transcribe','/voice/turns/{turn_id}/feedback','/voice/sessions/{session_id}/transcript','/recruiter/assessments','/recruiter/assessments/{aid}/review','/recruiter/assessments/{aid}/report','/recruiter/assessments/compare/by-vacancy/{vacancy_id}']:
  assert route in s
 assert 'candidate_id=:u' in s
 assert 'recruiter_id=:r' in s
 assert '5_000_000' in s

def test_angular_components_exist():
 for file in ['voice-interview/voice-interview.component.ts','recruiter-assessments/recruiter-assessments.component.ts']:
  assert (ROOT/'frontend/src/app'/file).is_file()
