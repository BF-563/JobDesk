param([string]$SdkPath)
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 if(!$SdkPath){
   $SdkPath=Join-Path $PSScriptRoot '.build/webview'
   if(!(Test-Path "$SdkPath/lib/net462/Microsoft.Web.WebView2.Core.dll")){
     New-Item -ItemType Directory -Force .build | Out-Null
     Invoke-WebRequest https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg -OutFile .build/sdk.zip
     if((Get-FileHash .build/sdk.zip).Hash -ne 'EF128016DD1E51C59178C827ED5B8AA3322C57AFA8675D930F8109505542AD74'){throw 'Unexpected SDK digest'}
     Expand-Archive .build/sdk.zip $SdkPath -Force
   }
 }
 Copy-Item "$SdkPath/lib/net462/Microsoft.Web.WebView2.Core.dll","$SdkPath/lib/net462/Microsoft.Web.WebView2.WinForms.dll","$SdkPath/runtimes/win-x64/native/WebView2Loader.dll" .
 Copy-Item "$SdkPath/LICENSE.txt" WebView2-LICENSE.txt
 Copy-Item "$SdkPath/NOTICE.txt" WebView2-NOTICE.txt
 $cc="$env:windir\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
 & $cc /nologo /platform:x64 /target:winexe /codepage:65001 /optimize+ /nowarn:0649 /r:System.Web.Extensions.dll /r:System.Security.dll /r:Microsoft.Web.WebView2.Core.dll /r:Microsoft.Web.WebView2.WinForms.dll /out:JobDesk-Lab.exe win\App.cs win\Engine.cs win\Link.cs
 if($LASTEXITCODE){throw 'Build failed'}
} finally { Pop-Location }

