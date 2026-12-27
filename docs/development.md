# 敲码开发手册

[用户手册](guide.md) · [维护约定](../AGENTS.md) · [路线图](../TASKS.md) · [交接记录](../HANDOFF.md)

敲码把题面、手册、提示和判题保留在本机。学习者亲手编写代码。新增功能先考虑断网时能否使用、旧进度能否读回，以及界面能否说清下一步。

## 在 Windows 开始

先用 `git status -sb` 和 `git branch -vv` 确认所在分支、上游和未提交改动。在已有开发分支上接着工作即可。另开任务可从合适的基线用 `git switch -c <分支名>`。有本地改动时先查清来源。远程只读检查用 `git ls-remote --heads --tags origin`。

在仓库根目录用 PowerShell 运行。要求 CPython 3.10 及以上。以下命令无需激活虚拟环境或修改系统执行策略。第一次安装依赖需要网络，已准备好完整 wheel 目录时可使用 pip 的 `--no-index --find-links`。

```powershell
py -3 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -e ".[dev,release]"
& $python -m pip check
& $python -m qiaoma --version
& $python -m qiaoma start --path ".\build\试用练习"
& $python -m qiaoma -w ".\build\试用练习" doctor
```

开发和测试只需要 `.[dev]`。构建或验收 Python 包再安装 `release`。macOS 和 Linux 用 `python3 -m venv .venv`，之后用 `.venv/bin/python`。用户双击启动时，`start.py` 会维护单独的 `.qiaoma-run`。调试启动器可用 `py -3 start.py --version`，然后对同一个试用目录执行 `py -3 start.py -w ".\build\试用练习" doctor`，确认第二次复用已有环境。

## 找到要改的地方

| 入口 | 责任与约束 |
| --- | --- |
| [CLI](../qiaoma/cli.py)、[应用](../qiaoma/app.py) | 确认工作区，区分首次引导、直接续学和今日计划。显式目录无效应报错，避免回退到另一份学习数据 |
| [清单](../qiaoma/core/manifest.py)、[工作区](../qiaoma/core/workspace.py) | 从内置课程复制缺失的题面和检查。手册与参考解答保留在包内。题号与课题编号须能作为普通文件名 |
| [进度](../qiaoma/core/state.py)、[掌握度](../qiaoma/core/mastery.py)、[计划](../qiaoma/core/plan.py)、[路线](../qiaoma/core/pathway.py) | 共用解锁、首通、求助、打卡、排期与选题逻辑。时间相关测试传固定日期，保留未知字段和旧题号 |
| [判题](../qiaoma/core/runner.py)、[复习](../qiaoma/core/review.py) | 在子进程中执行可信练习和检查。区分未完成、作答失败和环境异常。复习副本和读写固定文件的内置题使用临时目录 |
| [练习页](../qiaoma/screens/exercise.py)、[组件](../qiaoma/widgets) | 编辑、自动检查、异步结果和下一题。慢检查返回时核对题号、编辑版本和磁盘内容。中文按终端列宽排版 |
| [重置](../qiaoma/core/reset.py)、[备份](../qiaoma/core/backup.py)、[升级](../qiaoma/core/upgrade.py) | 先保存草稿，校验原件，再切换文件。恢复工作区只写新目录，课程升级只匹配历史原件 |

### 进度写入

用 `with state.edit() as current:` 在工作区锁内更新最新快照。把判题、等待输入等慢操作放在锁外。写入前检查已有内容，先写同目录临时文件，刷新到磁盘后再替换。保存成功才把变动同步到界面。不要修改完成记录来模拟没有发生过的学习行为。

工作区的 `.qiaoma.lock` 是进度、答题文件、备份和课程升级共用的锁文件，正常退出后仍会保留。按键增减计划目标时，在锁内读取当前数值再调整。判题进程在编译前验证两份文件的字节摘要，落盘前在锁内复核，复习副本只核对新版检查和编辑状态。外部编辑器和同步软件不会遵守这把锁。处理冲突时应检查原始字节，特别是 UTF-8 BOM 和 CRLF。备份与恢复的范围、边界和操作见[用户手册](guide.md#备份和恢复)。

### 新增或修订一道题

1. 用稳定的课题编号和题号，在 [curriculum](../qiaoma/curriculum) 的 `exercises`、`checks`、`solutions` 下放置同名文件。同步 `info.toml` 中的难度、顺序与两级提示。新课题还需要在 `handbook.toml` 写入可独立运行的示例、输出与易错点。
2. 题面说明使用中文，建议每行不超过 72 列。只留一行 `# 我还没做完`。保留标记时不执行，去掉标记后原题应能快速指出待修正的问题。不要把参考解答填进学员文件。
3. 对变量或函数题可参考 [饭卡找零](../qiaoma/curriculum/checks/variables/variables01.py) 的 `_check_cases`。需验证状态变化、异常、顺序时可用 `with _check_cases.case("场景名"):`。按真实需求检查边界，允许等价实现，避免依赖机器速度。项目题验证单步出错时能否显示其余步骤的结果。
4. 为误判保留最小提交样例和正确的另一种写法。排序和查找可用 `_check_cases.measure_comparisons` 统计代表性输入的整数比较次数。新增检查要先判断旧运行器是否支持该方法，保留原先的基础场景。内置文件读写题要检查工作目录隔离。子进程限时无法保护本机免受任意代码影响，只运行可信样例。
5. 基于 v1.0.2 的这一轮课程调整，在审阅差异后运行 `python tools/check_upgrade.py --write-fingerprints` 生成原件摘要，再运行不带参数的验证。`dev1` 的原件从维护分支的 `f1a9e63` 读取。若要同时核对 `dev0` 的指纹，生成和验证两次命令都加 `--dev0-wheel dist/1.1.0.dev0/qiaoma-1.1.0.dev0-py3-none-any.whl`。该本地原件不入库，脚本先核对 SHA-256，再只读提取课程。没有原件时保留 `originals_dev0.py`。升级检查现已覆盖 v1.1.0。本轮未改课程，下一次修改 v1.1.0 的原件时，要先把这版原件摘要加入升级匹配，保留已有各代指纹。增加题数时同步维护课程数量、打包验收、测试和手册。

## 回归测试

在上面的 PowerShell 会话继续执行。测试用临时目录，手工试用也要显式选择试用目录。不要把真实进度、个人答题文件和 ZIP 备份提交到仓库。

```powershell
New-Item -ItemType Directory -Force build/maintenance | Out-Null
& $python -X utf8 -m pytest -q --tb=short --durations=10 --junitxml=build/maintenance/tests.xml
& $python -X utf8 tools/audit_curriculum.py --jobs 3 --json build/maintenance/audit.json --html build/maintenance/course-review.html
& $python -X utf8 tools/check_upgrade.py
git diff --check
```

- 先跑受影响的测试模块，交接前跑全量。请记录解释器、依赖版本、通过和跳过数量、失败用例及复现命令。普通 Windows 会话可能无法创建符号链接，目录联接另有独立测试。保留在 Linux 和 macOS 上的验证。
- 题库脚本检查 293 套文件和题面，在独立副本对照原题、去标记、空文件和参考解答。对可从第一组字面量构造常量结果的题目，再提交写死的变量或函数返回值。检查场景名称须非空且在本题中唯一。离线报告可按关键词、课题和变更类型检索。详见[题库报告](course-audit.md)。
- 历史升级脚本用本地 `git archive` 读取九个发布标签和 `f1a9e63`，不切换分支、不修改原工作区。需要保留这次维护提交和完整标签的克隆。仅有分发包时仍能运行 pytest 和题库检查。
- 界面用 Textual Pilot 的 `run_test(size=(宽, 高))`。手动复核 32×16、40×16、80×24 和 120×30。操作新手引导、编辑器、F11、Ctrl+G、F7、F8、Ctrl+B 备份、F3 校验和 F6 恢复、外部编辑冲突和失败后重试。实际终端和字体仍需人工体验。

### 中文输入与字体验收

先运行 `python -X utf8 -m pytest -q tests/test_chinese_input.py tests/test_display_compat.py tests/test_responsive.py`。在支持的最低 Textual 版本和当前版本复查。注意事件模拟只能验证已提交的字符，候选词选择要在图形桌面复测。

1. 在临时目录打开 `python -m qiaoma --plain start --path "临时学习目录"`。比较普通模式，从 80×24 缩到 32×16 再放大。检查题名、锁定状态、进度条、统计数字、选课和按键说明。`--plain` 只在本次调用生效。用 `symbols()` 处理固定的装饰符号，禁止对题目、答案、路径或程序输出整体替换。
2. 新起一行注释，输入或粘贴 `# 中文　甲乙𠀀`（中间为全角空格）。调整窗口让长行软换行，检查光标。在 Ctrl+B、F3 路径框输入长中文路径，缩窄后检查插入点仍可见，按 Esc 返回。用 Ctrl+O 查看按键，F11 被终端占用时也能进入。
3. 有 Windows 桌面时按 Ctrl+T，在[系统编辑框](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-dialogboxindirectparamw)里逐键输入拼音，观察候选窗，空格选词，确认中文后插入，检查撤销、取消和替换反向选区。输入框按需加载，不依赖 Tk 或剪贴板。请记录终端、字体和具体输入途径，不将单一环境的结果外推到所有终端。
4. 确认编辑器中的中文注释和字符串保存后字节不变。用 `总价 = 12，2` 等会引发语法错误的例子验证半角提示，错误行应指向自己的代码。手动验证完清点测试产物，交接记录注明仍未覆盖的系统差异。

## 在 GitHub 核对跨平台测试

本次维护分支 `codex/maintenance-20261226` 推送后会运行 [tests](../.github/workflows/tests.yml) 和 [packages](../.github/workflows/packages.yml)。两个工作流只有仓库读取权限。`main` 和以它为目标的拉取请求仍沿用原来的触发条件。若后续合并，请复核是否还需要保留这个临时分支的触发条件。

1. 在 [Actions](https://github.com/MrJiaTu/qiaoma_python/actions) 按分支筛选，核对两个工作流都对应本次提交。后续推送会产生新的运行记录。
2. `tests` 包含 Ubuntu 的 Python 3.10、3.13、3.14，以及 Windows 和 macOS 的 3.13。查看每一项的 `Test` 步骤，分别记录失败和跳过数。3.13 还会检查源码启动器的首次启动和环境复用。各平台的 `pytest-…` 附件保留 7 天，内含 JUnit XML。
3. 单独核对课程升级与 293 题的验收。`course-audit` 附件中有 JSON 和可离线打开的 HTML。`packages` 应先验证 wheel 和源码包，再用同一份 wheel 构建并测试 Windows x64 免安装版。

开发分支的附件用于测试。正式版仍须单独核对 `main` 上同一提交的测试和打包结果，并取得发布确认。本次分支推送不会生成发布草稿、向 PyPI 上传或请求代码签名。

## 性能和交付

关闭其他测试、打包任务后执行 `python -X utf8 tools/benchmark.py --runs 7`。它使用全新的临时工作区和子进程，先预热一次，再给出各项中位数，单位为毫秒。版本、续学和计划包含进程启动，首屏从导入应用到 80×24 的计划弹窗首次空闲。选题每轮执行 100 次取均值。重复初始化只测已有工作区。请在同机同环境对比，避免将单次数字设成跨平台门槛。

交付前按 [Python 包验收](pypi-release.md#在本地复核) 和 [Windows 免安装版](distribution.md#构建-windows-x64-版) 构建。先验证 wheel 和源码包，再用同一份 wheel 构建 Windows ZIP。开发预览包只用于本地验收。推送、签名请求和公开发布均须另行确认。
