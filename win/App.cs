using System;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using System.Drawing;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Collections.Generic;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

class App:Form {
 const string Origin="https://jobdesk.invalid/";
 readonly WebView2 view=new WebView2();
 readonly Link link=new Link();
 readonly Dictionary<string,Link.Result> cloud=new Dictionary<string,Link.Result>();
 readonly Dictionary<string,string> dirs=new Dictionary<string,string>();
 readonly string root=AppDomain.CurrentDomain.BaseDirectory;
 readonly bool testing;
 Engine desk;
 bool busy;
 string owner {get{return desk.Data.Owner;}}
 string folder {get{return dirs.ContainsKey(owner)?dirs[owner]:"";}}
 [STAThread] static int Main(string[] args){
  Application.EnableVisualStyles();
  Application.SetCompatibleTextRenderingDefault(false);
  bool created;
  using(var instance=new Mutex(true,"Local\\JobDeskPreview"+(args.Contains("--verify")?"Test":""),out created)){
   if(!created){MessageBox.Show("已有一个窗口正在运行");return 1;}
   try{Application.Run(new App(args.Contains("--verify")));return Environment.ExitCode;}
   catch(Exception err){MessageBox.Show(err.Message);return 1;}
  }
 }
 App(bool test){
  testing=test;
  if(testing && Directory.Exists(Path.Combine(root,"state")))throw new Exception("请在无 state 的副本中执行验收");
  Text="JobDesk  ·  求职工作台（测试）";
  AutoScaleMode=AutoScaleMode.None;
  MinimumSize=new Size(940,650);
  ClientSize=new Size(1280,832);
  StartPosition=FormStartPosition.CenterScreen;
  Controls.Add(view);view.Dock=DockStyle.Fill;
  Load+=async(s,e)=>{try{await Init();}catch(Exception ex){Fail(ex);}};
  FormClosed+=(s,e)=>link.Dispose();
 }
 void Fail(Exception e){
  Environment.ExitCode=1;
  if(testing)File.WriteAllText(Path.Combine(root,"error.log"),e.ToString());
  else MessageBox.Show(e.Message,"JobDesk");
  Close();
 }
 async Task Init(){
  var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(root,"state","webview"));
  await view.EnsureCoreWebView2Async(env);
  var core=view.CoreWebView2;
  core.Settings.AreDefaultContextMenusEnabled=false;
  core.Settings.AreDevToolsEnabled=false;
  core.Settings.IsStatusBarEnabled=false;
  core.Settings.AreHostObjectsAllowed=false;
  core.SetVirtualHostNameToFolderMapping("jobdesk.invalid",Path.Combine(root,"ui"),CoreWebView2HostResourceAccessKind.Deny);
  core.NavigationStarting+=(s,a)=>{a.Cancel=a.Uri!=Origin+"index.html";};
  core.NewWindowRequested+=(s,a)=>a.Handled=true;
  core.WebMessageReceived+=OnRequest;
  LoadAccount("alpha");
  core.Navigate(Origin+"index.html");
  if(testing)await Verify();
 }
 Link.Result Connect(){
  if(!cloud.ContainsKey(owner)){
   var c=link.Call(new{cmd="cloud",name=owner});
   if(c.status!="ready"||c.name!=owner||c.port<1)throw new Exception("无法启动测试云端");
   cloud[owner]=c;
  }
  return cloud[owner];
 }
 public class Ack {public string owner{get;set;}public string[] accepted{get;set;}}
 void Sync(List<Dictionary<string,string>> batch){
  if(batch.Any(x=>!Engine.Catalog().Any(j=>j.Id==x["job_ref"])))throw new Exception("仅支持模拟岗位");
  var c=Connect();
  var req=(HttpWebRequest)WebRequest.Create("http://127.0.0.1:"+c.port+"/delivery-sync");
  req.Method="POST";req.AllowAutoRedirect=false;req.Proxy=null;req.Timeout=5000;
  req.Headers["X-Account"]=owner;req.Headers["X-JobDesk-Sync"]=c.token;
  req.ContentType="application/json";
  byte[] bytes=Encoding.UTF8.GetBytes(Engine.Json.Serialize(new{events=batch}));
  req.ContentLength=bytes.Length;
  using(var stream=req.GetRequestStream())stream.Write(bytes,0,bytes.Length);
  using(var res=req.GetResponse())
  using(var reader=new StreamReader(res.GetResponseStream())){
    var ack=Engine.Json.Deserialize<Ack>(reader.ReadToEnd());
    if(ack.owner!=c.id||!ack.accepted.SequenceEqual(batch.Select(x=>x["event_id"])))throw new Exception("回执不匹配");
  }
 }
 void LoadAccount(string name){
  var next=new Engine(Path.Combine(root,"state","mock"),name);
  next.Logged=true;next.Remote=Sync;
  if(next.Data.Remaining.Count==0)next.Search(next.Data.Settings);
  desk=next;
 }
 object Snapshot(){
  return new {owner,folder,profile=desk.Data.Settings,records=desk.Data.Records,remaining=desk.Data.Remaining,
    jobs=desk.Preview,running=desk.Running,offline=desk.Offline,fail=desk.FailNext,notice=desk.Notice,
    poll=desk.Data.Records.Any(j=>j.Status=="已投递"&&j.Reply!=desk.SimulatedReply(j,true)),
    resumes=desk.Data.Resumes,used=desk.Count,queued=desk.Data.Queue.Count,synced=desk.CloudCount,total=Engine.Catalog().Length};
 }
 void Import(string role){
  if(!Engine.Roles.Contains(role))throw new Exception("未知方向");
  using(var d=new OpenFileDialog(){Filter="模拟简历|*.png;*.jpg;*.jpeg",Title="仅导入模拟图片"}){
   if(d.ShowDialog(this)!=DialogResult.OK)return;
   if(new FileInfo(d.FileName).Length>5000000)throw new Exception("图片需小于 5 MB");
   var bytes=File.ReadAllBytes(d.FileName);
   using(var img=Image.FromFile(d.FileName))if(img.Width<1)throw new Exception();
   string sig=BitConverter.ToString(SHA256.Create().ComputeHash(bytes)).Replace("-","").Substring(0,10);
   desk.Data.Resumes[role]=role+" · "+sig;
   desk.Data.Images[role]=Convert.ToBase64String(bytes);
   desk.Save();desk.Search(desk.Data.Settings);
  }
 }
 public class Request {
  public string cmd,name,role,keyword,city,exclude;
  public int id,pay,size;
  public bool online,fail,offline,confirm;
  public Profile profile;
  public Dictionary<string,string> selection;
 }
 async void OnRequest(object sender,CoreWebView2WebMessageReceivedEventArgs ev){
  if(ev.Source!=Origin+"index.html"||IsDisposed)return;
  int id=0;bool locked=false;object extra=null;string error=null;
  try{
   var q=Engine.Json.Deserialize<Request>(ev.WebMessageAsJson);id=q.id;
   if(busy)throw new Exception("正在处理上一项操作");
   busy=locked=true;
   bool pending=desk.Data.Remaining.Count>0;
   switch(q.cmd){
    case "state":break;
    case "switch":
     if(desk.Running)throw new Exception("请先暂停投递");
     if(!testing)await Task.Run(()=>link.Call(new{cmd="close",name=owner}));
     LoadAccount(q.name);break;
    case "search":
     if(pending||q.profile.Limit<1||q.profile.Limit>50)throw new Exception("请核对限额与未完成任务");
     desk.Search(q.profile);desk.Notice="";break;
    case "import":if(!pending)Import(q.role);break;
    case "start":
     var items=q.selection.Select(x=>{
       var job=desk.Preview.Single(j=>j.Id==x.Key);
       job.Message=x.Value;return job;
     }).ToList();
     desk.Start(items,q.confirm);break;
    case "pause":desk.Pause();break;
    case "resume":desk.Resume(q.confirm);break;
    case "cancel":if(q.confirm)desk.Cancel();break;
    case "test":desk.Offline=q.offline;desk.FailNext=q.fail;break;
    case "tick":
     bool wasRunning=desk.Running;
     desk.Step();desk.Poll();
     if(wasRunning&&!desk.Running&&desk.Data.Remaining.Count==0)desk.Search(desk.Data.Settings);
     if(!desk.Offline&&desk.Data.Queue.Count>0)await Task.Run(()=>desk.Sync());
     break;
    case "cloud":
     var c=await Task.Run(()=>Connect());
     extra=new{url="http://127.0.0.1:"+c.port+"/",access=c.access};break;
    case "openCloud":
     Process.Start("http://127.0.0.1:"+Connect().port+"/");break;
    case "folder":
     using(var d=new FolderBrowserDialog()){if(d.ShowDialog(this)==DialogResult.OK)dirs[owner]=d.SelectedPath;}break;
    case "login":case "status":case "live":
     if(testing||desk.Running)throw new Exception("请先暂停模拟投递");
     if(q.cmd=="live"&&!Directory.Exists(folder))throw new Exception("请先选择本机简历目录");
     var r=await Task.Run(()=>link.Call(new{cmd=q.cmd=="live"?"search":q.cmd,name=owner,folder,q.keyword,q.city,q.exclude,q.pay,q.size,q.online}));
     extra=new{r.status,r.jobs,r.total,r.versions};break;
    default:throw new Exception("不支持此操作");
   }
  }catch(Exception err){error=err.Message;}
  finally{
   if(locked)busy=false;
   if(!IsDisposed&&!Disposing)view.CoreWebView2.PostWebMessageAsJson(Engine.Json.Serialize(new{id,error,extra,state=locked?Snapshot():null}));
  }
 }
 async Task WaitFor(string expr){
  for(int i=0;i<100;i++){if(await view.ExecuteScriptAsync("Boolean("+expr+")")=="true")return;await Task.Delay(100);}
  throw new Exception("Timeout: "+expr);
 }
 async Task Shot(string name){
  await Task.Delay(400);
  using(var f=File.Create(Path.Combine(root,name+".png")))await view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
 }
 async Task Verify(){
  await WaitFor("document.querySelectorAll('.pick').length===5");
  await Shot("desktop");
  await view.ExecuteScriptAsync("document.querySelector('.pick').click();document.querySelectorAll('.pick')[1].click();document.querySelector('#start').click()");
  await WaitFor("document.querySelector('dialog[open] #accept')");
  await view.ExecuteScriptAsync("document.querySelector('#accept').click()");
  await WaitFor("window.lastCount===2");
  await view.ExecuteScriptAsync("document.querySelector('[data-page=history]').click()");
  await WaitFor("document.querySelector('tbody .good')?.innerText==='已回复'");
  await Shot("history");
  await view.ExecuteScriptAsync("document.querySelector('[data-page=work]').click();document.querySelector('#refresh').click()");
  await WaitFor("document.querySelectorAll('.pick').length===3");
  await Shot("progress");
  await view.ExecuteScriptAsync("document.querySelector('[data-page=live]').click()");
  await WaitFor("document.querySelector('#query')");
  await Shot("search");
  await view.ExecuteScriptAsync("document.querySelector('#account').click();document.querySelector('#accept').click()");
  await WaitFor("document.querySelectorAll('.pick').length===5 && window.lastCount===0");
  if(desk.Data.Queue.Count!=0||desk.Count!=0||owner!="bravo")throw new Exception("Account switch failed");
  Close();
 }
}
