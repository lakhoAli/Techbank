import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const read=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');
test('required Angular routes and RBAC declarations exist',()=>{
 const routes=read('src/app/app.routes.ts');
 for(const route of ['candidate','recruiter','recruiter/candidates','recruiter/clients','recruiter/vacancies','recruiter/pipeline','admin'])assert.ok(routes.includes(`path:'${route}'`),route);
 assert.match(routes,/roles:\['candidate'\]/);
 assert.match(routes,/roles:\['recruiter','admin'\]/);
 assert.match(routes,/roles:\['admin'\]/);
});
test('authentication sends bearer token only to API paths',()=>{
 const code=read('src/app/core/auth.interceptor.ts');assert.match(code,/request.url.startsWith\('\/api\/'\)/);assert.match(code,/Bearer \$\{token\}/);
});
test('401 handler logs out and redirects',()=>{
 const code=read('src/app/core/api-error.interceptor.ts');assert.match(code,/error.status===401/);assert.match(code,/auth.logout\(\)/);
});
test('candidate and recruiter API contracts are referenced',()=>{
 const c=read('src/app/portals/candidate.component.ts');const r=read('src/app/core/recruitment.service.ts');
 for(const path of ['/api/portal/vacancies','/api/portal/apply','/api/search','/api/tracker'])assert.ok(c.includes(path),path);
 assert.ok(r.includes('/api/recruitment'));const routes=read('src/app/app.routes.ts');for(const path of ['candidates','clients','vacancies','pipeline'])assert.ok(routes.includes(`recruiter/${path}`),path);
});
test('deployment files and reverse proxy exist',()=>{
 for(const file of ['Dockerfile.frontend','nginx.conf','docker-compose.frontend.yml','SECURITY-CHECKLIST.md'])assert.ok(existsSync(new URL('../'+file,import.meta.url)),file);
});
