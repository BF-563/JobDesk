import { createRequire } from 'node:module';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { once } from 'node:events';
import { DatabaseSync } from 'node:sqlite';
import assert from 'node:assert/strict';
const {chromium}=createRequire(new URL('../get_jobs/browser/package.json',import.meta.url))('patchright');
const {users,base,url,evidence,pin}=JSON.parse(readFileSync(0,'utf8'));
assert.match(url,/^https?:\/\/127\.0\.0\.1:\d+$/);
const browser=await chromium.launch({channel:'chrome',headless:true,args:[
  '--disable-background-networking','--disable-component-update','--disable-sync',
  ...(pin?['--ignore-certificate-errors-spki-list='+pin]:[]),
  '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'
]});
const errors=[];
async function pageFor(options,origin) {
  const context=await browser.newContext(options);
  await context.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
  const page=await context.newPage();
  page.setDefaultTimeout(6000);
  page.on('pageerror',e=>errors.push(e.message));
  return page;
}
const save=(page,name)=>evidence?page.screenshot({path:join(evidence,name+'.png')}):null;
const css=async(page)=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
async function mobile(user,index,width) {
  const page=await pageFor({viewport:{width,height:844},hasTouch:true,isMobile:true,locale:'zh-CN'},url);
  await page.goto(url);
  assert.equal(await page.evaluate(()=>location.protocol),pin?'https:':'http:');
  await css(page);
  await page.locator('#account').fill(user.name);
  await page.locator('#key').fill(user.access);
  await page.locator('#auth button').tap();
  await page.locator('#deliveryRecent article').first().waitFor();
  await page.locator('#deliveryRefresh').tap();
  await page.waitForFunction(()=>!document.querySelector('#deliveryRefresh').disabled);
  await css(page);
  const text=await page.locator('#deliveryRecent').innerText();
  assert.equal(await page.locator('#deliveryRecent article').count(),2);
  assert.ok(text.includes(index?'等待回复':'已回复')&&!text.includes(index?'已回复':'等待回复'));
  assert.ok(text.includes(index?'蓝海':'青山')&&!text.includes(index?'青山':'蓝海'));
  assert.equal(await page.locator('#start').count(),0);
  assert.equal(await page.locator('#deliveryDays i').count(),7);
  if(width===390) await save(page,user.name);
  await page.locator('#logout').tap();
  await page.locator('#auth').waitFor();
  assert.equal(await page.locator('#deliveryRecent').innerText({timeout:1500}).catch(()=>''),'');
  await page.context().close();
}
try {
  for(const width of [360,390,430]) for(const [i,u] of users.entries()) await mobile(u,i,width);
  assert.deepEqual(errors,[]);
  console.log('PASS 05  Chrome 触屏模拟 360 / 390 / 430 × 844，双账号登录、刷新、回复、退出和横向溢出检查');
} finally { await browser.close(); }
