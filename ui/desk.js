const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const esc=x=>String(x??'').replace(/[<>&"']/g,c=>'&#'+c.charCodeAt(0)+';')
const paths={
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5',
 clock:'M3 11a9 9 0 1 1 2 7M3 5v6h6M12 7v5l3 2',
 file:'M6 2h8l5 5v15H5V2h1M14 2v6h5M9 12h6M9 16h5',
 cloud:'M7 18h11a4.5 4.5 0 1 0-.6-9 6.5 6.5 0 0 0-12.5 1A4 4 0 0 0 7 18Z',
 sliders:'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0M17 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
 swap:'M4 8h16l-4-4M20 16H4l4 4',
 brief:'M4 7h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V9q0-2 2-2ZM8 7V4q0-1 1-1h6q1 0 1 1v3M2 12q10 5 20 0M12 13v3',
 send:'M21 3 3 10l8 3 3 8 7-18ZM11 13 21 3',
 chat:'M21 11a9 8 0 0 1-9 8 10 8 0 0 1-4-.8L3 21l1-5a9 8 0 1 1 17-5ZM8 10h8M8 13h5',
 edit:'M5 16 17 4a2 2 0 1 1 3 3L8 19l-5 2 2-5ZM14 7l3 3',
 refresh:'M20 11a8 8 0 1 0-2 7M20 5v6h-6',
 x:'M6 6l12 12M6 18 18 6', check:'M4 12l5 5L20 6',
 cpu:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
 server:'M3 4h18v6H3zM3 14h18v6H3zM7 7h1m-1 10h1',
 qa:'M12 2l8 3v7c0 5-4 8-8 10-4-2-8-5-8-10V5l8-3ZM8 12l3 3 5-6',
 lab:'M9 3h6m-5 0v7l-6 9q-1 2 2 2h12q3 0 2-2l-6-9V3M7 14h10',
 pause:'M8 5v14m8-14v14',go:'M6 4v16l14-8Z',out:'M7 17 18 6M8 6h10v10'
}
const i=(key,size=18)=>'<svg width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[key]+'"/></svg>'
const roleIcon=r=>i(r==='运维'?'server':r==='测试'?'qa':'cpu',20)
const by=(id,fn)=>{if($('#'+id))$('#'+id).onclick=fn}
const btn=(id,icon,label,cls='')=>'<button id="'+id+'" class="'+cls+'">'+(icon?i(icon):'')+label+'</button>'
const modal=$('#modal'),loading=$('#loading')
let s,page='work',picked=new Set(),messages={},timer,seq=0,pending=null,live=null,auth='未检查',liveForm={keyword:'运维工程师',city:'深圳',pay:10,size:100,exclude:'外包，培训',online:false}
const nav=[['work','grid','投递工作台'],['history','clock','投递记录'],['files','file','简历管理'],['live','search','BOSS 检索'],['cloud','cloud','测试云端']]
$('#nav').innerHTML=nav.map(([id,k,t],n)=>(n===0?'<small>模拟投递</small>':n===3?'<small>连接服务</small>':'')+'<button data-page="'+id+'">'+i(k,19)+t+'</button>').join('')
$('#testing').innerHTML=i('lab')+'测试设置'
// Original parametric rose, sampled locally. Rendering is paused when hidden.
const pts=Array.from({length:361},(_,n)=>{let t=n*Math.PI/180,r=15+6*Math.cos(5*t);return [r*Math.cos(t),r*Math.sin(t)].join(',')}).join(' ')
$('#loading svg').innerHTML='<polyline fill="none" stroke="currentColor" stroke-width="2" opacity=".2" points="'+pts+'"/><polyline fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-dasharray="76 200" points="'+pts+'"/>'
function notify(text){
 clearTimeout(timer);$('#toast').textContent=text;$('#toast').hidden=false;timer=setTimeout(()=>$('#toast').hidden=true,4800)
}
function call(cmd,args={},label=''){
 if(pending)return Promise.reject(Error('请等待当前操作完成'))
 return new Promise((resolve,reject)=>{
  pending={id:++seq,resolve,reject}
  if(label){$('#loading span').textContent=label;loading.hidden=false}
  window.chrome.webview.postMessage({id:seq,cmd,...args})
 })
}
window.chrome.webview.addEventListener('message',({data:r})=>{
 if(!pending||pending.id!==r.id)return
 const {resolve,reject}=pending;pending=null;loading.hidden=true
 if(r.state){s=r.state;window.lastCount=s.records.length}
 if(r.error)reject(Error(r.error));else resolve(r.extra)
})
window.onunhandledrejection=ev=>{ev.preventDefault();notify(ev.reason.message)}
function dialog(title,body,action,fn){
 modal.innerHTML='<div class="split dialoghead"><h2>'+title+'</h2><button class="ghost" aria-label="关闭" id="dismiss">'+i('x')+'</button></div>'+body+
 (action?'<div class="row actions">'+btn('back','','取消')+btn('accept','',action,'primary')+'</div>':'')
 by('dismiss',()=>modal.close());by('back',()=>modal.close())
 by('accept',()=>{if([...modal.querySelectorAll('input,textarea')].some(v=>!v.reportValidity()))return;fn()})
 modal.showModal()
}
modal.onclose=()=>{modal.innerHTML=''}
function head(title,desc,actions=''){return '<header><div><h1>'+title+'</h1><small>'+esc(desc)+'</small></div><div class="row">'+actions+'</div></header>'}
function metric(icon,title,x,total,hint){
 const p=total?Math.min(100,100*x/total):0
 return '<div class="metric"><div class="row">'+i(icon)+title+'</div><div class="split"><b>'+x+'<span> / '+total+'</span></b><small>'+hint+'</small></div><div class="track"><i style="width:'+p+'%"></i></div></div>'
}
function summary(){
 const sent=s.records.filter(j=>j.Status==='已投递'),replied=sent.filter(j=>j.Reply==='已回复').length
 return '<div class="metrics">'+metric('brief','符合条件',s.jobs.length,s.total,'个模拟岗位')+
 metric('send','今日已尝试',s.used,s.profile.Limit,'剩余 '+Math.max(s.profile.Limit-s.used,0)+' 次')+
 metric('chat','已获回复',replied,sent.length,sent.length?'回复率 '+Math.round(replied/sent.length*100)+'%':'暂无已投递岗位')+'</div>'
}
function jobcell(j){
 return '<div class="identity"><span class="symbol">'+roleIcon(j.Role)+'</span><div><strong>'+esc(j.Title)+'</strong><small>'+esc(j.Company)+' · '+esc(j.City)+'</small></div></div>'
}
const empty=(title,detail)=>'<div class="empty">'+i('brief',28)+'<h3>'+esc(title)+'</h3>'+esc(detail)+'</div>'
function footer(){
 return '<div class="split footnote"><div class="row">'+i('cloud',16)+(s.offline?'模拟离线':'本机测试云端')+' · 待同步 '+s.queued+' 条事件</div><span>'+esc(s.notice||'仅处理模拟岗位，不联系招聘方')+'</span></div>'
}
function work(){
 let queued=s.remaining.length>0,jobs=queued?s.remaining:s.jobs
 const p=s.profile
 $('#page').innerHTML=head('投递工作台','模拟环境  /  '+s.owner,btn('filters','sliders','筛选条件','flat'))+summary()+
 '<section class="panel flush"><div class="split top"><div class="row"><h2>'+(queued?'待处理':'候选岗位')+'</h2><span class="tag">'+jobs.length+'</span></div><div class="row"><small>'+esc(p.City)+' · '+p.Pay+'K 起 · '+p.Size+' 人以上</small>'+(queued?'':btn('refresh','refresh','重新筛选','ghost'))+'</div></div>'+
 (jobs.length?'<table><thead><tr><th class="check">'+(queued?'':'<input id="all" type="checkbox" aria-label="全选岗位">')+'</th><th>岗位与公司</th><th>月薪</th><th>简历方向</th><th>招聘人</th><th class="end">问候语</th></tr></thead><tbody>'+
 jobs.map(j=>'<tr><td class="check">'+(queued?i('clock',16):'<input class="pick" type="checkbox" value="'+j.Id+'" aria-label="选择'+esc(j.Title)+'" '+(picked.has(j.Id)?'checked':'')+'>')+'</td><td>'+jobcell(j)+'</td><td class="money">'+j.Salary+'</td><td title="'+esc(j.Resume)+'"><span class="row">'+i('file',16)+esc(j.Role)+'简历</span></td><td><span class="tag '+(j.Online?'good':'')+'">'+(j.Online?'在线':'离线')+'</span></td><td class="end">'+btn('edit'+j.Id,queued?'file':'edit',queued?'查看':messages[j.Id]?'已编辑':'编辑','ghost')+'</td></tr>').join('')+
 '</tbody></table>':empty('无可选岗位','调整城市或筛选条件。已尝试的公司不会再次出现。'))+
 '<div class="split bottom">'+(queued?'<strong>'+(s.running?'正在模拟投递':'任务已暂停')+'</strong><div class="row">'+btn('cancel','','取消剩余')+btn('pause',s.running?'pause':'go',s.running?'暂停':'继续投递','primary')+'</div>':'<span id="selected"></span>'+btn('start','send','启动模拟投递','primary'))+'</div></section>'+footer()
 $('#filters').disabled=queued
 by('filters',filters);by('refresh',()=>search(p))
 jobs.forEach(j=>by('edit'+j.Id,()=>{
  dialog(esc(j.Title),'<small>'+esc(j.Company)+' · '+esc(j.Resume)+'</small><textarea maxlength="500" required class="space" style="width:100%" id="message" '+(queued?'readonly':'')+'>'+esc(messages[j.Id]||j.Message)+'</textarea>',queued?'':'保存问候语',()=>{
    if(!$('#message').value.trim())return
    messages[j.Id]=$('#message').value.trim();modal.close();render()
  })
 }))
 if(queued){
  by('pause',async()=>{if(s.running){await call('pause');render()}else confirmJobs(true)})
  by('cancel',()=>dialog('取消剩余任务','<p>已处理的记录会保留。</p>','取消任务',async()=>{modal.close();await call('cancel',{confirm:true});await search(s.profile)}))
  return
 }
 function selection(){
  picked=new Set($$('.pick:checked').map(c=>c.value))
  if($('#all')){$('#all').checked=picked.size===jobs.length;$('#all').indeterminate=picked.size>0&&picked.size<jobs.length}
  $('#selected').textContent='已选 '+picked.size+' 家公司'
  $('#start').disabled=!picked.size
 }
 $$('.pick').forEach(c=>c.onchange=selection)
 by('all',()=>{$$('.pick').forEach(c=>c.checked=$('#all').checked);selection()});selection()
 by('start',()=>confirmJobs(false))
}
function confirmJobs(resume){
 const jobs=resume?s.remaining:s.jobs.filter(j=>picked.has(j.Id))
 if(jobs.length+s.used>s.profile.Limit){notify('已超出今日剩余额度，请减少勾选数量');return}
 const selection=Object.fromEntries(jobs.map(j=>[j.Id,messages[j.Id]||j.Message]))
 dialog((resume?'继续':'确认')+'模拟投递 · '+jobs.length+' 家',jobs.map(j=>'<div class="listrow"><strong>'+esc(j.Company)+' · '+esc(j.Title)+'</strong><small>'+esc(j.Resume)+'</small><p>'+esc(selection[j.Id])+'</p></div>').join('')+'<small>仅生成测试记录，不发送给招聘方。</small>','确认模拟投递',async()=>{
  modal.close();await call(resume?'resume':'start',{selection,confirm:true});picked.clear();messages={};render()
 })
}
async function search(profile){
 await call('search',{profile});messages={};picked.clear();render()
}
function field(k,t,p,num=false){
 return '<label>'+t+'<input id="f'+k+'" value="'+esc(p[k])+'" '+(num?'type="number" min="'+(k==='Limit'?1:0)+'" max="'+(k==='Limit'?50:1000000)+'" required':'maxlength="500"')+'></label>'
}
function city(p,k){return '<label>城市<select id="city">'+['深圳','广州'].map(x=>'<option '+(p[k]===x?'selected':'')+'>'+x+'</option>').join('')+'</select></label>'}
function check(k,t,yes){return '<label class="row"><input id="'+k+'" type="checkbox" '+(yes?'checked':'')+'>'+t+'</label>'}
function filters(){
 const p=s.profile
 dialog('模拟岗位筛选','<div class="two">'+field('Keywords','岗位关键词',p)+city(p,'City')+field('Pay','最低月薪（K）',p,true)+field('Size','公司规模下限（人）',p,true)+field('Capital','注册资本下限（万元）',p,true)+field('Limit','每日上限（次）',p,true)+field('Exclude','排除词',p)+check('online','仅招聘人在线',p.Online)+'</div><label>问候语模板<textarea id="intro" required maxlength="500">'+esc(p.Intro)+'</textarea></label><small>可用变量：{岗位}、{技能}。多个关键词用逗号分隔。</small>','应用筛选',()=>{
  const q={City:$('#city').value,Online:$('#online').checked,Intro:$('#intro').value}
  for(let k of ['Keywords','Pay','Size','Capital','Limit','Exclude']){let el=$('#f'+k);q[k]=el.type==='number'?+el.value:el.value}
  if(!q.Intro.trim()||!q.Keywords.trim())return
  modal.close();search(q)
 })
}
function historyPage(){
 const now=new Date(),days=Array.from({length:7},(_,i)=>{let date=new Date(now.getFullYear(),now.getMonth(),now.getDate()+i-6),key=[date.getFullYear(),String(date.getMonth()+1).padStart(2,'0'),String(date.getDate()).padStart(2,'0')].join('-')
 return {label:(date.getMonth()+1)+'/'+date.getDate(),n:s.records.filter(j=>j.Day===key&&j.Status==='已投递').length}})
 const max=Math.max(1,...days.map(d=>d.n)),sum=days.reduce((a,b)=>a+b.n,0)
 $('#page').innerHTML=head('投递记录','模拟环境  /  '+s.owner)+
 '<div class="two"><section class="panel"><div class="split"><h2>近 7 天投递</h2><small>共 '+sum+' 个岗位</small></div><div class="bars">'+days.map(d=>'<div class="day"><b class="num">'+d.n+'</b><i style="height:'+(d.n/max*92)+'px"></i><small>'+d.label+'</small></div>').join('')+'</div></section>'+
 '<section class="panel"><h2>招聘方回复</h2>'+['已回复','等待回复','未检查'].map(k=>{let n=s.records.filter(j=>j.Reply===k).length;return '<div class="space"><div class="split">'+k+'<b class="num">'+n+'</b></div><div class="track"><i style="width:'+n/Math.max(1,s.records.length)*100+'%"></i></div></div>'}).join('')+'</section></div>'+
 '<section class="panel flush"><div class="top"><h2>全部记录 · '+s.records.length+'</h2></div>'+(s.records.length?'<table><thead><tr><th>岗位与公司</th><th>简历方向</th><th>投递状态</th><th>回复状态</th><th>日期</th></tr></thead><tbody>'+s.records.map(j=>'<tr><td>'+jobcell(j)+'</td><td>'+esc(j.Role)+'</td><td>'+esc(j.Status)+'</td><td><span class="tag '+(j.Reply==='已回复'?'good':'')+'">'+esc(j.Reply)+'</span></td><td class="mono">'+j.Day+'</td></tr>').join('')+'</tbody></table>':empty('暂无投递记录','在工作台确认模拟投递后，这里会显示处理进度。'))+'</section>'+footer()
}
function files(){
 $('#page').innerHTML=head('简历管理','模拟附件仅保存在本机，BOSS 检索单独选择简历目录。')+'<section class="panel">'+Object.entries(s.resumes).map(([k,v],idx)=>'<div class="split listrow"><div class="identity"><span class="symbol">'+roleIcon(k)+'</span><div><h3>'+esc(k)+'简历</h3><small>'+esc(v)+'</small></div></div>'+btn('file'+idx,'file','导入模拟图片')+'</div>').join('')+'</section><small>PNG 或 JPEG，每张不超过 5 MB。更换图片后需重新核对候选岗位。</small>'
 Object.keys(s.resumes).forEach((role,idx)=>by('file'+idx,async()=>{
  if(s.remaining.length){notify('请先结束模拟任务');return}
  await call('import',{role});picked.clear();messages={};render()
 }))
}
