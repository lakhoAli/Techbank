// Read-only API checks against a running FastAPI instance. No user data is changed.
const base=process.env.API_BASE_URL||'http://127.0.0.1:8000';
const token=process.env.TEST_CANDIDATE_TOKEN||'';
const recruiter=process.env.TEST_RECRUITER_TOKEN||'';
const admin=process.env.TEST_ADMIN_TOKEN||'';
let failures=0;
async function check(name,path,credential,expected){
 try{const response=await fetch(base+path,{headers:credential?{Authorization:`Bearer ${credential}`}:{}});
 const pass=expected.includes(response.status);console.log(`${pass?'PASS':'FAIL'} ${name}: ${response.status} (expected ${expected.join('/')})`);if(!pass)failures++;
 }catch(e){console.error(`FAIL ${name}: ${e.message}`);failures++}
}
await check('status','/api/status','',[200]);
await check('public vacancies','/api/portal/vacancies','',[200]);
await check('recruitment without token','/api/recruitment/candidates','',[401,403]);
await check('admin without token','/api/admin/users','',[401,403]);
if(token){await check('candidate profile','/api/auth/me',token,[200]);await check('candidate blocked from admin','/api/admin/users',token,[403]);await check('candidate blocked from recruiter','/api/recruitment/candidates',token,[403])}
if(recruiter){await check('recruiter overview','/api/recruitment/overview',recruiter,[200]);await check('recruiter blocked from admin','/api/admin/users',recruiter,[403])}
if(admin){await check('admin users','/api/admin/users',admin,[200]);await check('admin recruiter overview','/api/recruitment/overview',admin,[200])}
if(!token||!recruiter||!admin)console.log('SKIP: set TEST_CANDIDATE_TOKEN, TEST_RECRUITER_TOKEN and TEST_ADMIN_TOKEN for full RBAC coverage.');
process.exitCode=failures?1:0;
