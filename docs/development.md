# 开发与验收

[返回首页](../README.md) · [预发布版本](https://github.com/BF-563/JobDesk/releases)

## 从源码构建

在 Windows x64 的 PowerShell 中运行。准备 Git、Python 3.12+、Node.js 24、Chrome、.NET Framework 4.8 和 WebView2 Runtime。Python 和 Node.js 需在 PATH 中。首次构建访问 npm 和 NuGet。

```powershell
git clone https://github.com/BF-563/JobDesk.git
Set-Location JobDesk
npm.cmd --prefix get_jobs/browser ci --ignore-scripts --no-audit --no-fund
.\build.ps1
.\JobDesk-Lab.exe
```

构建脚本固定 WebView2 SDK 版本并验证下载摘要。已有解压 SDK 时，可传入 `-SdkPath` 指向包含 lib、runtimes 的路径。源码构建直接使用系统 Python 与 Node.js。便携版从 runtime 目录加载运行组件。不能单独打开 ui/index.html 操作桌面端，页面通过 WebView2 消息与宿主通信。

## 模块分工

| 路径 | 职责 |
| --- | --- |
| [win/App.cs](../win/App.cs) | Windows 窗口、受限 WebView2 来源、操作白名单、只读检索、模拟同步和文件选择 |
| [ui](../ui) | 工作台、筛选与确认对话框、模拟记录、只读检索和测试设置 |
| [win/Engine.cs](../win/Engine.cs) | 模拟岗位、每日额度、单次预览、断点和待传事件。采用 Windows 当前用户 DPAPI 保护模拟数据文件 |
| [bridge.py](../bridge.py) | 通过标准输入输出桥接进程、选择本机简历、按账号加载浏览器和回环服务 |
| [get_jobs/read.mjs](../get_jobs/read.mjs) | 登录状态、职位搜索和列表读取。没有发送分支 |
| [JobDesk-cloud](../JobDesk-cloud) | 网页、登录与同步凭据校验、账号目录、SQLite 事件去重、简历方向匹配和快照 |
| [tests](../tests) | 本地双账号接口验收、移动页面及恢复检查 |

**数据流。** 真实搜索结果从独立 Chrome 经只读模块回到本机，Python 根据岗位信息和本机目录返回可选简历。桌面队列仅接受内置编号 a01 至 a14 的模拟事件。云端分别校验登录与同步凭据，按服务端身份选择数据库，按事件编号去重。编号相同且内容冲突会整批回滚。

**业务口径。** 每日额度按电脑本地日期计算，待核实也占用一次。桌面趋势按本机记录日期统计，网页按北京时间统计。回复率为已投递岗位中获得模拟回复的比例。断网时队列保留，恢复后核对账号和事件编号回执再移除。消息发送结果不明确时暂停，不自动重发。

## 测试

桌面端验收会写入模拟记录，仅对**没有 state 目录的新构建副本**执行。程序检测到已有 state 会拒绝运行验收。请另外构建副本，不要删除已有数据。

```powershell
$p = Start-Process -FilePath (Resolve-Path .\JobDesk-Lab.exe) -ArgumentList '--verify' -WindowStyle Hidden -PassThru -Wait
$p.ExitCode
python -B tests/accept.py
Push-Location JobDesk-cloud
python -B -m unittest -v test_resume_match
Pop-Location
```

- 桌面端退出码 0 表示已完成候选选择、确认、模拟处理、已回复检查、同步和账号切换。截图落在程序目录。发现错误时检查 error.log，分享前遮盖个人路径。
- 接口验收使用临时数据和回环地址。覆盖同名简历、重复岗位、越权、并发重放、乱序回复、凭据轮换、恢复验证和 360 / 390 / 430 像素触屏布局。设置 EVIDENCE 为已有的空目录可保存模拟手机截图。
- 安装 OpenSSL 后，`python -B tests/accept.py --tls` 可测试一次性本机 HTTPS 证书。无需修改系统根证书。测试不需要真实 BOSS 登录。
- 「测试设置」可单独演练断网和回执丢失。未完成任务需要本人确认继续。取消剩余任务不会清除已经处理过的记录。

## 快照与回退

关闭桌面端后，将整个程序目录保存在受控位置。同一 Windows 用户才能解开原模拟附件。仅为云端测试库制作快照时，可使用以下命令。两个目标必须不存在，且位于数据目录之外。

```powershell
$env:STATE_DIRECTORY = (Resolve-Path .\state\cloud).Path
python -B JobDesk-cloud/snapshot.py ..\jobdesk-snapshot
python -B JobDesk-cloud/snapshot.py ..\jobdesk-snapshot --restore-to ..\jobdesk-check
```

快照包括账号材料和数据库，不能提交到 Git。恢复时先核对校验结果与每个账号的最新事件，保留原始数据避免覆盖新记录。回退程序时关闭新版本，重新打开保留的旧目录。

## 常见问题

| 现象 | 处理方式 |
| --- | --- |
| 启动报 WebView2 组件缺失 | 安装 x64 WebView2 Runtime，确认 SDK 文件和 ui 目录均在程序旁 |
| 登录通过但列表为空 | 检查官网页面，确认关键词、城市和规模门槛。招聘站点改版可能需更新读取规则 |
| 需要重新登录测试云端 | 使用当前客户端弹窗显示的地址和登录码，旧进程的会话已失效 |
| 同一方向显示待选择 | 检查文件名后缀和同方向重复版本。将要测试的一套文件放入独立目录 |
| 只有源码没有程序 | 使用 Releases 中的 win-x64.zip 或按本页构建 |

## 界面与隐私回归

提交界面改动前检查数字对齐、键盘焦点、空数据、窄屏滚动和加载状态。截图只用模拟账号。不得提交登录配置、浏览器目录、真实职位截图、个人简历、密钥或运行日志。
