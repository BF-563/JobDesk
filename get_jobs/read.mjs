import {BrowserSessionRegistry} from './browser/src/runtime/session-registry.js';
import {platformRegistry} from './browser/src/platforms/index.js';
import {createInterface} from 'node:readline';
import {resolve} from 'node:path';
const account=process.argv[2];
if(!['alpha','bravo'].includes(account))throw Error('profile');
const sessions=new BrowserSessionRegistry({profileRoot:resolve('state',account,'chrome'),registry:platformRegistry});
const platformId='boss',initialUrl='https://www.zhipin.com/web/geek/jobs';
let sessionId;
const exec=(action,input)=>sessions.execute({platformId,sessionId,action,input});
async function handle({cmd,keyword,city}){
 if(cmd==='login'){
  ({sessionId}=await sessions.open({platformId,profile:'readonly',initialUrl}));
  const page=sessions.sessions.get(sessionId).page;
  await page.bringToFront();
 }
 const session=sessions.sessions.get(sessionId);
 if(!session)return {status:'closed'};
 const url=new URL(session.page.url());
 if(!url.hostname.endsWith('.zhipin.com')||url.protocol!=='https:')return {status:'check'};
 const ok=(await exec('sessionStatus')).authenticated;
 if(!ok&&cmd==='login'&&url.pathname==='/web/geek/jobs'){
  await session.page.goto('https://www.zhipin.com/web/user/?intent=0',{waitUntil:'domcontentloaded'});
 }
 if(!ok||cmd!=='search')return {status:ok?'ready':'login',path:url.pathname};
 if(!['深圳','广州'].includes(city)||!keyword?.trim()||keyword.length>60)throw Error('input');
 await exec('searchJobs',{search:{keyword,cityCode:city==='深圳'?'101280600':'101280100'}});
 const {jobs}=await exec('collectVisibleJobs',{limit:50});
 return {status:'ready',jobs:jobs.map(j=>({title:j.title,company:j.company,city:j.city,salary:j.salary,jd:j.description||'',scale:j.facts?.companyScale||'',online:j.facts?.recruiterOnline===true}))};
}
for await(const line of createInterface({input:process.stdin})){
 try{console.log(JSON.stringify(await handle(JSON.parse(line))))}
 catch(e){console.log(JSON.stringify({status:'error',reason:e.message.match(/net::[A-Z_]+|AUTHENTICATION_REQUIRED|Timeout|closed/)?.[0]||'browser'}))}
}
await sessions.closeAll();
