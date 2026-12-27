# 敲码维护约定

开发入口见[开发手册](docs/development.md)。目标是让学习者用中文在本机练习 Python，亲手读题、编写、检查和订正。保持离线练习能力，不接入 AI 补全、代写或遥测。运行依赖尽量少，兼容 Python 3.10 及以上。

## 接手和交接

1. 阅读 [任务表](TASKS.md) 和 [交接记录](HANDOFF.md)，检查 `git status -sb`、`git branch -vv`、`git log -5 --oneline`。需要同步时先只读核对 `git ls-remote --heads --tags origin`。
2. 在独立本地分支工作。保留他人未提交的更改。删除重要数据、向远程推送、发布版本、请求签名或变更账号权限前，先取得项目所有者确认。
3. 每阶段先复现，再改动、测试。将实际验证结果、已知局限和下一步写回上述两份记录。不要把本机通过写成全平台通过。

## 本地开发

Windows PowerShell 可直接指定虚拟环境解释器，无需修改执行策略。

```powershell
# 首次建立环境时执行前两行
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -X utf8 -m pytest -q
New-Item -ItemType Directory -Force build/maintenance | Out-Null
.\.venv\Scripts\python.exe -X utf8 tools/audit_curriculum.py --jobs 3 --json build/maintenance/audit.json
.\.venv\Scripts\python.exe -X utf8 tools/check_upgrade.py
git diff --check
```

课程升级验证需要完整的历史标签和开发版提交 `f1a9e63`。只拿到发行包时，按[开发手册](docs/development.md)区分无需历史的检查。macOS 和 Linux 使用 `python3 -m venv .venv`，后续解释器为 `.venv/bin/python`。测试数据用 `tmp_path`、`TemporaryDirectory` 或明确指定的临时工作区。不要对真实的 `~/.qiaoma`、用户答案、仓库内置题库运行会写入的练习命令。

## 变更检查

- `qiaoma/core` 负责课程、状态、判题、升级和计划。CLI 和 Textual 复用规则。进度写入使用 `State.edit()`，保留旧字段、未知题号和并发更改。写答案须比较原始字节。失败时保留原件，并明确告知用户。
- `qiaoma/screens` 和 `widgets` 处理界面。中文按终端列宽计算。用 Textual Pilot 验证普通、窄屏和宽屏及键盘操作。至少检查 40×16、80×24 和 120×30，以及 32×16 的引导与计划入口。锁定题不显示答案或题名。打开题面不执行代码。
- 命令行同时服务源码启动器、已安装的命令和 Windows 免安装包。先核对工作区再写入，参数解析失败时保留原件。子命令禁用长选项缩写，防止 `--y` 意外触发确认。
- `qiaoma/curriculum` 中的题面、检查和参考解答按课题与题号镜像存放。检查正例、错误答案、边界输入、提示和手册。修改已有文件时保留旧版内容指纹，验证 `update-course` 只更新未修改的原件。涉及已有判题时先补出可复现的错误提交，再验证可接受的等价写法。不要对整个题库执行自动修复或格式化，题目中有意保留的错误、未绑定名称和历史摘要都有用途。
- 判题子进程会执行本机代码，限时与临时目录无法提供安全沙箱。只运行可信课程和测试样例。系统错误不计入错题或打卡。
- 修改打包时核对 [Windows 流程](docs/distribution.md) 和 [Python 分发](docs/pypi-release.md)。发布素材、测试报告、环境、备份和学习数据留在仓库之外或忽略目录。保持手动发布和逐次审批。开发版使用 `.devN` 区分正式附件，发布前核实当前稳定版本、工作流固定摘要及同提交的测试状态。
