using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Linq;
using System.Drawing;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Collections.Generic;
class Link:IDisposable {
 Process proc;
 string root=AppDomain.CurrentDomain.BaseDirectory;
 public class Result{
  public string status,reason,access,token,name,id;
  public int total,versions,port;
  public Row[] jobs;
 }
 public class Row{public string title,company,city,salary,resume,role,reason;}
 public Result Call(object input){
  lock(this){
   if(proc==null||proc.HasExited){
    var py=Path.Combine(root,"runtime","python.exe");
    var si=new ProcessStartInfo(File.Exists(py)?py:"python.exe","-B -X utf8 bridge.py"){
      WorkingDirectory=root,CreateNoWindow=true,UseShellExecute=false,RedirectStandardInput=true,RedirectStandardOutput=true,StandardOutputEncoding=Encoding.UTF8};
    si.EnvironmentVariables["PATH"]=Path.Combine(root,"runtime")+";"+Environment.GetEnvironmentVariable("PATH");
    si.EnvironmentVariables["TEMP"]=si.EnvironmentVariables["TMP"]=Directory.CreateDirectory(Path.Combine(root,"state","tmp")).FullName;
    proc=Process.Start(si);
   }
   byte[] bytes=Encoding.UTF8.GetBytes(Engine.Json.Serialize(input)+"\n");
   proc.StandardInput.BaseStream.Write(bytes,0,bytes.Length);proc.StandardInput.BaseStream.Flush();
   var line=proc.StandardOutput.ReadLine();
   if(line==null)throw new Exception("测试服务未启动，请检查运行组件");
   return Engine.Json.Deserialize<Result>(line);
  }
 }
 public void Dispose(){if(proc!=null&&!proc.HasExited)proc.StandardInput.Close();}
}
