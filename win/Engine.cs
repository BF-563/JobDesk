using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using System.Security.Cryptography;

public class Job {
 public string Id,Title,Company,City,Role,Skill,Resume,Message,Status,Reply,Day;
 public int Low,High,Size,Capital;
 public bool Online;
 public long At;
 public string Salary { get {return Low+"–"+High+"K";} }
 public Job(){}
 public Job(string id,string title,string company,string role,string skill,int low,int high,int size=500,int cap=800,bool online=true,string city="深圳"){
  Id=id; Title=title;Company=company;Role=role;Skill=skill;Low=low;High=high;Size=size;Capital=cap;Online=online;City=city;
 }
}
public class Profile {
 public string City="深圳",Keywords="运维，测试，AI",Exclude="外包，培训",Intro="您好，我对{岗位}很感兴趣，有{技能}相关经验，期待进一步交流。";
 public int Pay=10,Size=100,Capital=300,Limit=5;
 public bool Online=true;
}
public class Store {
 public string Owner;
 public Profile Settings=new Profile();
 public List<Job> Records=new List<Job>(),Remaining=new List<Job>();
 public List<Dictionary<string,string>> Queue=new List<Dictionary<string,string>>();
 public Dictionary<string,string> Resumes=new Dictionary<string,string>();
 public Dictionary<string,string> Images=new Dictionary<string,string>();
}
public class Engine {
 public static readonly JavaScriptSerializer Json=new JavaScriptSerializer(){MaxJsonLength=32000000};
 public static string Today {get{return DateTime.Now.ToString("yyyy-MM-dd");}}
 public static string[] Roles={"运维","测试","AI"};
 public static Job[] Catalog(){return new Job[]{
 new Job("a01","Linux 运维工程师","青山数科","运维","Linux",14,20),
 new Job("a02","自动化测试工程师","云帆软件","测试","接口测试",13,18),
 new Job("a03","AI 应用工程师","星桥智能","AI","RAG",18,26),
 new Job("a04","SRE 运维工程师","青山数科","运维","K8s",18,24),
 new Job("a05","平台运维工程师","松林网络","运维","Docker",12,16,200),
 new Job("a06","软件测试工程师","澄海互联","测试","Python",11,15),
 new Job("a07","AI 算法工程师","湖畔研究院","AI","模型评估",20,28,200,800,false),
 new Job("a08","运维助理","石榴科技","运维","Linux",5,8),
 new Job("a09","驻场测试","远程外包","测试","Python",12,16),
 new Job("a10","运维工程师","未核验公司","运维","Linux",16,19,200,0),
 new Job("a11","AI 开发工程师","木棉智能","AI","RAG",15,23,500,500,true,"广州"),
 new Job("a12","高级测试工程师","南岭科技","测试","Python",13,18,200,500,true,"广州"),
 new Job("a13","云运维工程师","珠江网络","运维","Docker",12,18,500,400,true,"广州"),
 new Job("a14","测试开发工程师","小微软件","测试","Python",12,20,25)
 };}
 public Store Data;
 public List<Job> Preview=new List<Job>();
 public string Dir,Notice="";
 public bool Logged,Running,Offline,FailNext;
 public DateTime Until;
 public Action<List<Dictionary<string,string>>> Remote;
 string file;
 byte[] Entropy;
 public Engine(string root,string name){
  if(name!="alpha" && name!="bravo")throw new Exception("非模拟账号");
  Dir=Path.Combine(root,name);Directory.CreateDirectory(Dir);file=Path.Combine(Dir,"desk.dat");
  Entropy=Encoding.UTF8.GetBytes("JobDesk-Lab-1/"+name);
  Data=File.Exists(file)?Read<Store>(file):new Store(){Owner=name};
  if(Data.Owner!=name)throw new Exception("资料归属异常");
  foreach(var role in Roles)if(!Data.Resumes.ContainsKey(role))Data.Resumes[role]=name+" · "+role+"简历（示例）";
 }
 T Read<T>(string path){return Json.Deserialize<T>(Encoding.UTF8.GetString(ProtectedData.Unprotect(File.ReadAllBytes(path),Entropy,DataProtectionScope.CurrentUser)));}
 void SaveAs(string path,object obj){
  var bytes=ProtectedData.Protect(Encoding.UTF8.GetBytes(Json.Serialize(obj)),Entropy,DataProtectionScope.CurrentUser);
  File.WriteAllBytes(path+".tmp",bytes);
  if(File.Exists(path))File.Replace(path+".tmp",path,null);else File.Move(path+".tmp",path);
 }
 public void Save(){SaveAs(file,Data);}
 public int Count {get{return Data.Records.Count(x=>x.Day==Today);}}
 static string[] Words(string value){return value.Split(new[]{',','，','、'},StringSplitOptions.RemoveEmptyEntries).Select(x=>x.Trim()).Where(x=>x!="").ToArray();}
 public void Search(Profile p){
  if(!Logged||Running)throw new Exception("请先模拟登录，或等待任务结束");
  Preview.Clear();
  if(p.Intro.Trim()==""||Words(p.Keywords).Length==0)throw new Exception("请填写关键词和问候语");
  Data.Settings=p;Save();
  var seen=new HashSet<string>(Data.Records.Select(x=>x.Company));
  foreach(var j in Catalog()){
   if(j.City!=p.City||j.High<p.Pay||j.Size<p.Size||j.Capital<=0||j.Capital<p.Capital||(p.Online&&!j.Online))continue;
   if(!Words(p.Keywords).Any(x=>j.Title.IndexOf(x,StringComparison.OrdinalIgnoreCase)>=0)||
    Words(p.Exclude).Any(x=>(j.Title+j.Company).IndexOf(x,StringComparison.OrdinalIgnoreCase)>=0)||!seen.Add(j.Company))continue;
   j.Resume=Data.Resumes[j.Role];
   j.Message=p.Intro.Replace("{岗位}",j.Title).Replace("{技能}",j.Skill);
   Preview.Add(j);
  }
  Until=DateTime.UtcNow.AddMinutes(5);
 }
 public void Start(List<Job> items,bool confirmed){
  if(!confirmed||!Logged||Running||Data.Remaining.Count>0||Until<DateTime.UtcNow||items.Count==0||
    items.Distinct().Count()!=items.Count||items.Any(x=>!Preview.Contains(x)||x.Resume!=Data.Resumes[x.Role]||String.IsNullOrWhiteSpace(x.Message)))throw new Exception("请重新预览并勾选有效岗位");
  if(items.Count+Count>Data.Settings.Limit)throw new Exception("超过当日限额，请减少勾选数量");
  Data.Remaining=items.ToList();Preview.Clear();Save();Running=true;Notice="正在逐项模拟发送";
 }
 public void Pause(){Running=false;Notice="已暂停，剩余 "+Data.Remaining.Count+" 个岗位";}
 public void Resume(bool confirmed){
  if(!confirmed||!Logged||Running||Data.Remaining.Count==0||Data.Remaining.Count+Count>Data.Settings.Limit)throw new Exception("请重新确认未发送岗位");
  Running=true;Notice="已继续";
 }
 public void Cancel(){Running=false;Data.Remaining.Clear();Save();Notice="已取消剩余任务";}
 void Enqueue(Job j,string status,bool reply){
  var ev=new Dictionary<string,string>{{"event_id",Guid.NewGuid().ToString("N")},{"at",DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")},{"job_ref",j.Id},{"status",status}};
  if(!reply){ev.Add("company",j.Company);ev.Add("city",j.City);ev.Add("salary",j.Salary);ev.Add("title",j.Title);}
  Data.Queue.Add(ev);Save();
 }
 public void Step(){
  if(!Running)return;
  if(!Logged||Count>=Data.Settings.Limit){Pause();return;}
  var j=Data.Remaining.First();
  if(Data.Records.Any(x=>x.Id==j.Id||x.Company==j.Company)||j.Resume!=Data.Resumes[j.Role]){Pause();return;}
  Data.Remaining.RemoveAt(0);j.Day=Today;j.At=DateTime.UtcNow.Ticks;j.Status="待核实";j.Reply="未检查";
  Data.Records.Insert(0,j);Enqueue(j,j.Status,false);
  var payload=new { job=j.Id,company=j.Company,message=j.Message,resume=j.Resume,image=Data.Images.ContainsKey(j.Role)?Data.Images[j.Role]:"fixture-"+Data.Owner+"-"+j.Role };
  string receipt=Path.Combine(Dir,j.Id+".mock");
  if(File.Exists(receipt))throw new Exception("已有模拟发送记录，停止重发");
  SaveAs(receipt,payload);
  if(FailNext){FailNext=false;Running=false;Notice="模拟回执丢失，已暂停。该岗位不会重发。";return;}
  j.Status="已投递";Enqueue(j,j.Status,false);
  if(Data.Remaining.Count==0){Running=false;Notice="本批已完成，正在自动检查模拟回复";}
 }
 public string SimulatedReply(Job j,bool final){
  var ready=final||(DateTime.UtcNow.Ticks-j.At)>TimeSpan.FromSeconds(4).Ticks;
  return ready&&((j.Id.Last()-'0')%2==(Data.Owner=="alpha"?1:0))?"已回复":"等待回复";
 }
 public void Poll(){
  if(!Logged)return;
  foreach(var j in Data.Records.Where(x=>x.Status=="已投递"&&x.Reply!="已回复")){
   var next=SimulatedReply(j,false);
   if(j.Reply!=next){j.Reply=next;Enqueue(j,next=="已回复"?"replied":"waiting",true);}
  }
 }
 public int CloudCount;
 public void Sync(){
  if(Offline)return;
  string path=Path.Combine(Dir,"inbox.dat");
  var inbox=File.Exists(path)?Read<Dictionary<string,string>>(path):new Dictionary<string,string>();
  while(Data.Queue.Count>0){
   var batch=Data.Queue.Take(25).ToList();
   foreach(var ev in batch){
    string id=ev["event_id"], content=Json.Serialize(ev);
    if(inbox.ContainsKey(id)&&inbox[id]!=content)throw new Exception("事件冲突");
    inbox[id]=content;
   }
   if(Remote!=null)Remote(batch);
   SaveAs(path,inbox);Data.Queue.RemoveRange(0,batch.Count);Save();
  }
  CloudCount=inbox.Count;
 }
}
