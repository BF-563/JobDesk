# 来源与许可说明

本仓库公开用于学习与参考。请分别核对各组件原有许可，本仓库未为全部代码统一声明新的开源许可证。

| 组件 | 来源与说明 |
| --- | --- |
| 本机模块 | [GET JOBS](https://github.com/loks666/get_jobs)，保留 [PolyForm Noncommercial 1.0.0 和 Required Notice](get_jobs/LICENSE)。请留意非商业用途条款 |
| 浏览器模块 | 来自本机 GET JOBS 浏览器实现的只读子集，保留[原作者声明及许可文本](get_jobs/browser/LICENSE)。本版裁剪了联系、发送及其他无关动作 |
| 工作台与岗位筛选 | 保留 [Apache 2.0](JobDesk-cloud/LICENSE) 及 [findjobs 声明](JobDesk-cloud/NOTICE)。本版修改了账号、同步、备份和网页展示 |
| Nunito 变量字体 | [Fontsource](https://fontsource.org/fonts/nunito)，拉丁字符子集，随附 [OFL](ui/OFL.txt) |
| WebView2 | 构建使用 Microsoft WebView2 SDK，二进制包附带原始 LICENSE 与 NOTICE |
| Python、Node.js、Patchright | 便携包保留运行组件的许可和第三方说明。浏览器依赖见 [package-lock.json](get_jobs/browser/package-lock.json) |

## 设计参考

- [吴哲轩 Chris 的 de-ai-ui](https://github.com/tinydesign-wq/chris-skills) 提供了间距、色阶、图标、图表和数字排版检查方法。
- [Math Curve Loaders](https://github.com/paidax01/math-curve-loaders) 提供数学曲线加载效果参考。工作台用独立编写的 SVG 参数曲线实现，未在本仓库或安装包中分发原组件库。
