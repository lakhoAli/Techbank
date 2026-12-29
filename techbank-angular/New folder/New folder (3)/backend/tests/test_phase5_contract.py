from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def test_verification_stages_and_separation():
 s=(ROOT/'backend/app/verification.py').read_text()
 for stage in ['technical','english','remote_readiness','mock_interview']:
  assert stage in s
 for route in ['/cases','/evidence','/recruiter-review','/approve','/reject','/revoke','/my-badge','/verify']:
  assert route in s
 assert "case['recruiter_id']==actor['id']" in s
 assert "Depends(admin)" in s
 assert "any(x['result']!='pass' for x in ev)" in s
 assert 'talent_verification_audit' in s

def test_ui_files():
 for file in ['verification.component.ts','verified-badge.component.ts']:
  assert (ROOT/'frontend/src/app/talent-verification'/file).exists()
