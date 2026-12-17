function livePage(){
 const p=liveForm
 $('#page').innerHTML=head('BOSS 只读检索','仅在本机匹配简历，搜索结果不会进入模拟投递队列。',btn('status','refresh','检查登录','flat')+btn('login','out','打开 BOSS 登录','primary'))+
 '<section class="panel"><div class="liveform">'+field('keyword','岗位名称',p)+city(p,'city')+field('pay','最低月薪（K）',p,true)+field('size','规模下限（人）',p,true)+field('exclude','排除词',p)+'</div><div class="space split">'+check('online','仅招聘人在线',p.online)+'<small>登录状态 · '+auth+'</small></div><div class="split"><div class="row">'+btn('folder','file','选择简历目录')+'<small id="folderName">'+esc(s.folder||'尚未选择')+'</small></div>'+btn('query','search','搜索并匹配','primary')+'</div></section>'+
 '<section class="panel flush"><div class="split top"><h2>岗位匹配</h2><small>'+(live?'取回 '+live.total+' 个 · 保留 '+live.jobs.length+' 个 · 已匹配 '+live.jobs.filter(j=>j.role).length+' 个':'按岗位名称和技能摘要匹配')+'</small></div>'+
 (live?.jobs.length?'<table><thead><tr><th>岗位与公司</th><th>地区</th><th>月薪</th><th>本机简历</th><th>匹配依据</th></tr></thead><tbody>'+live.jobs.map(j=>'<tr><td><strong>'+esc(j.title)+'</strong><small>'+esc(j.company)+'</small></td><td>'+esc(j.city)+'</td><td class="money">'+esc(j.salary)+'</td><td>'+esc(j.resume)+'</td><td>'+esc(j.reason)+'</td></tr>').join('')+'</tbody></table>':empty(live?'未找到符合条件的岗位':'等待搜索',live?'尝试调整薪资或公司规模':'在独立浏览器登录后，选择本人的简历目录。'))+'</section><small>识别以「运维工程师简历」「测试工程师简历」「AI工程师简历」结尾的文件。不会上传文件。</small>'
 function remember(){
  liveForm={keyword:$('#fkeyword').value.trim(),city:$('#city').value,pay:+$('#fpay').value,size:+$('#fsize').value,exclude:$('#fexclude').value,online:$('#online').checked}
 }
 for(let cmd of ['login','status','folder','query']){
  by(cmd,async()=>{
   remember()
   if(cmd==='query'&&(!liveForm.keyword||!$('#fpay').reportValidity()||!$('#fsize').reportValidity()))return
   const r=await call(cmd==='query'?'live':cmd,liveForm,cmd==='query'?'正在检索岗位并匹配简历':'正在连接本机服务')
   if(cmd!=='status')live=null
   if(r){
    auth=({ready:'已登录',closed:'浏览器未打开',login:'请在官网完成登录',check:'请查看官网提示',error:'连接失败，请检查浏览器'})[r.status]||'未连接'
    if(r.jobs)live=r
   }
   render()
  })
 }
}
function render(){
 const tab=nav.find(a=>a[0]===page)
 $$('[data-page]').forEach(b=>b.classList.toggle('active',b.dataset.page===page))
 $('#account').innerHTML='<div class="avatar">'+s.owner[0].toUpperCase()+'</div><span>'+esc(s.owner)+'<small>测试账号</small></span>'+i('swap',16)
 ;({work,files,history:historyPage,live:livePage})[tab[0]]()
}
$$('[data-page]').forEach(b=>b.onclick=async()=>{
 if(pending||modal.open)return
 if(b.dataset.page==='cloud'){
  const c=await call('cloud',{},'正在启动测试云端')
  dialog('测试云端','<p>测试账号　'+esc(s.owner)+'</p><small>'+esc(c.url)+'</small><label class="space">本次登录码<input readonly id="access" value="'+esc(c.access)+'"></label><small>仅限本机浏览器使用。关闭客户端后服务停止。</small>','打开网页',()=>{modal.close();call('openCloud')})
  by('access',()=>$('#access').select());return
 }
 page=b.dataset.page;render()
})
by('account',()=>{
 if(s.running){notify('请先暂停任务');return}
 const name=s.owner==='alpha'?'bravo':'alpha'
 dialog('切换测试账号','<p>切换到 '+name+' 后将关闭当前账号的检索窗口，清空本页搜索结果。</p>','切换到 '+name,async()=>{
  modal.close();await call('switch',{name},'正在切换账号');picked.clear();messages={};live=null;auth='未检查';page='work';liveForm={keyword:'运维工程师',city:'深圳',pay:10,size:100,exclude:'外包，培训',online:false};render()
 })
})
by('testing',()=>{
 dialog('测试设置',check('offline','模拟断网，保留待传事件',s.offline)+'<div class="space">'+check('fail','下一次模拟投递丢失回执',s.fail)+'</div><small>未收到回执时暂停任务，保留待核实记录。</small>','保存',async()=>{
  const args={fail:$('#fail').checked,offline:$('#offline').checked};modal.close();await call('test',args);render()
 })
})
async function init(){
 await call('state');render()
 setInterval(async()=>{
  if(pending||modal.open||!s)return
  if(!s.running&&(!s.queued||s.offline)&&!s.poll)return
  let prev=JSON.stringify([s.remaining,s.records,s.queued])
  await call('tick')
  if(prev!==JSON.stringify([s.remaining,s.records,s.queued])&&['work','history'].includes(page))render()
 },1250)
}
init()
