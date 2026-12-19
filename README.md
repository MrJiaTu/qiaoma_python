# 敲码 qiaoma

在终端里**手敲代码**学 Python。敲码把饭卡找零、公交充值、抢票排队等场景写成了 280 道中文练习。修好程序，删掉未完成标记，就能自动检查答案。

![敲码 v0.7.0 宽屏做题界面，左侧是带高亮的 Python 代码，右侧是学习概览](docs/images/editor.png)

[查看学习仪表盘](docs/images/dashboard.png) · [查看错题订正](docs/images/completion.png) · [查看课题通关](docs/images/chapter.png)

截图来自实际运行的终端界面，使用独立工作区的演示进度。

## 特色

- **Python 代码高亮**区分关键字、函数、字符串、数字和注释。题面中的场景、任务和未完成标记也有专门的颜色。窗口达到 108 列、26 行时，右侧自动显示学习概览。
- **通关反馈**显示课题进度、新成就和下一题。订正后会提示移出错题本，按 F9 可以停下来回看代码。
- **交互式课程地图**展示 4 条轨道、28 门课题的进度。按 F4 看地图，左右切换轨道，上下浏览课题和简介，回车选题。
- **分级提示**让你先看思路，再决定是否看第二条。常见 Python 异常会附上中文建议，能定位到代码时也会标出行号。
- **学习仪表盘**显示最近 7 天的检查次数、连续打卡和下一个成就目标。命令行和终端编辑器共用同一份工作区进度。
- **错题本与收藏夹**可以单独复习。复习结束后按 F8 继续原先的课程。
- **顺序解锁**允许自由选择课题，课题内完成一题才解锁下一题。锁定题显示为 `🔒 题号 ???`。

## 安装

需要 Python 3.10+。把仓库克隆到本地后，在仓库根目录执行。

**uv（推荐）**

需要先装 uv：https://docs.astral.sh/uv/

uv 能自己下载并管理 Python 版本，不用自己找安装包：

```bash
uv python list                  # 看本机有哪些 Python 版本
uv python install 3.12          # 装一个 3.10+ 的版本（不写版本号就取最新稳定版）

uv venv --python 3.12           # 用它建虚拟环境
uv pip install -e .
```

想让整个项目固定用某个版本，执行 `uv python pin 3.12`，它会在项目里写一个 `.python-version` 文件。

**pip + venv**

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -e .
```

要跑测试就换成开发依赖：`pip install -e ".[dev]"`（uv 用户 `uv pip install -e ".[dev]"`）。

### 升级到 v0.7.0

在原虚拟环境中升级，再进入已有的学习工作区。无需重新初始化。

```bash
python -m pip install --upgrade https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v0.7.0.zip
qiaoma --version
cd ~/qiaoma-workspace    # 如果使用其他目录，请换成实际路径
qiaoma update-checks
```

从源码开发的用户也可以在更新仓库后重新执行 `pip install -e .`，然后回到学习工作区运行 `qiaoma update-checks`。

这次修复了回文判断、销量排序、类型注解、线程池和 0/1 背包共 5 道题的漏判。新工作区直接使用新版判题。旧工作区中的判题文件是独立副本，`update-checks` 只替换仍与 v0.6.0 原版一致的这 5 个文件。自定义检查、缺失文件和符号链接会跳过。重复执行不会重复更新。

答案、已完成记录、续学位置、打卡和收藏均会保留。不会自动重判旧答案。回文和排序题会替换输入复测，请保留题目中 `code` 和 `goods` 的顶层赋值。线程池题会再次执行代码，核对 `map` 实际返回的结果。

## 快速开始

敲码会在本机子进程中运行练习和检查代码。请只打开可信的学习工作区。

命令要在同一个虚拟环境里执行。uv 用户也可以不加激活，直接用 `uv run`：

```bash
qiaoma init --path ~/qiaoma-workspace   # 创建学习工作区（题目副本）
cd ~/qiaoma-workspace
qiaoma                                  # 打开做题界面

# uv 用户等价写法
uv run qiaoma init --path ~/qiaoma-workspace
```

## 命令一览

| 命令 | 说明 |
| --- | --- |
| `qiaoma` | 续做上次的未完成题，或从第一道未完成题开始 |
| `qiaoma init --path <目录>` | 创建学习工作区 |
| `qiaoma update-checks` | 为旧工作区更新 5 道题的原版判题文件 |
| `qiaoma topics` | 打开课程地图，通关后也可使用 |
| `qiaoma list` | 查看各课题进度 |
| `qiaoma stats` | 查看打卡、检查次数、通关进度和成就 |
| `qiaoma favorite variables01` | 收藏这道题，再执行一次即可取消 |
| `qiaoma review` | 查看错题本，加 `--start` 进入复习 |
| `qiaoma review favorites` | 查看收藏夹，加 `--start` 进入复习 |
| `qiaoma hint variables01` | 查看第一条提示，加 `--level 2` 看前两条，或用 `--all` 查看全部 |
| `qiaoma next` | 查看续做题目的编号、标题、文件路径和检查命令 |
| `qiaoma run variables01` | 检查答案，通过后保存进度并按顺序解锁 |
| `qiaoma --version` | 显示当前版本 |
| `qiaoma reset variables01 --yes` | 把某题重置为原始内容 |

未解锁的题目，`hint` / `run` / `reset` / `favorite` 会被拒（输出提示哪道题挡路，退出码 1）。

## 用自己的编辑器做题

在学习工作区运行 `qiaoma next`，用编辑器打开输出的文件。修复代码、删除
`# 我还没做完` 并保存后，运行它给出的检查命令。例如：

```bash
qiaoma run variables01
qiaoma next
```

检查通过后，`qiaoma list` 和下次打开的终端界面都会显示新进度。检查失败不会清除之前的完成记录。
`next` 和终端界面使用相同的选题规则，优先续做上次打开且仍可做的未完成题，否则按课程顺序选第一道未完成题。

## 做题界面快捷键

| 按键 | 动作 |
| --- | --- |
| F1 | 依次显示第一条提示、第二条提示、收起 |
| F2 | 用原始题目覆盖当前文件，保留通关记录 |
| F3 | 题目列表（可跳转已解锁的题，未解锁显示 `🔒 题号 ???`） |
| F4 | 打开课程地图，选课题后查看题目列表 |
| F5 | 打开学习仪表盘，查看近 7 天记录、成就和复习数量 |
| F6 | 收藏或取消收藏当前题目 |
| F7 | 打开复习清单，Tab 切换错题本和收藏夹，回车从选中题开始 |
| F8 | 从复习返回课程，全部完成时打开地图 |
| F9 | 通过后暂停自动跳题，再按一次进入下一题 |
| Ctrl+S | 保存并立即检查 |
| Esc / Ctrl+Q | 在做题界面保存编辑并退出。弹窗内 Esc 逐级返回 |

## 做题流程

1. 阅读题目顶部的场景和任务，修改下面的 Python 代码。阅读题可先预测运行结果，再验证自己的理解。
2. 完成后删除 `# 我还没做完` 那一行。停笔 2 秒会自动检查，按 Ctrl+S 可以立即检查。
3. 出错时根据行号和中文建议修改，或按 F1 查看提示。
4. 通过后通常会在 3 秒后进入下一题。按 F9 暂停，再按 F9 继续。最后一道题通过后会停留在毕业界面。

## 打卡与复习

每天完成一次判题就算打卡。答对和答错都计入检查次数，重复通过同一题只增加通过次数，课程进度按不同题目计算。只打开文件、查看提示、保留未完成标记或缺少检查文件都不计入。打卡按运行机器的本地日期计算，今天还没练习时会保留截至昨天的连续天数。

共 6 项成就，分别在首次通过、完成 10 题、完成 100 题、连续练习 3 天、连续练习 7 天和全课通关时解锁。

检查失败的题会进入错题本，通过后自动移出。收藏由你手动管理，通过后仍会保留。在学习工作区运行：

```bash
qiaoma stats
qiaoma review --start             # 从第一道错题开始
qiaoma favorite variables01       # 收藏或取消收藏第一题
qiaoma review favorites --start   # 按课程顺序复习收藏的题
```

复习会打开已有的题目文件，不会自动重置答案。通过后进入本轮下一题，最后一题通过后停在复习完成界面。用 F7 可以重选起点，F8 返回课程。所有记录都保存在工作区的 `state.json` 中。

## 课程地图

| 轨道 | 课题 |
| --- | --- |
| 初级（120 题） | 变量与类型 · 字符串 · 条件判断 · 循环 · 列表 · 函数 · 字典与集合 · 切片与推导式 · 异常处理 · 文件读写 · 模块与包 · 面向对象入门 |
| 中级（80 题） | 面向对象进阶 · 迭代器与生成器 · 装饰器 · 闭包与函数式 · 上下文管理器 · 类型注解与dataclass · 线程与进程 · async 异步编程 |
| 算法（50 题） | 数组与字符串双指针 · 栈队列哈希表 · 链表与二叉树 · 排序与二分 · 递归回溯与入门DP |
| 面试（30 题） | Python 核心面试题 · 大厂高频手撕题 · 场景设计题 |

## 项目结构

```
qiaoma/
├── core/                 # 清单、进度、判题运行器、重置、工作区
├── screens/ widgets/     # Textual TUI 界面
├── curriculum/           # 打包课程
│   ├── info.toml         # 课题顺序与提示
│   ├── exercises/<课题>/ # 题目文件（学员编辑）
│   └── checks/<课题>/    # 隐藏检查（与题目镜像）
tests/
├── solutions/<课题>/     # 280 份参考解答（保证每题可解）
└── ...                   # 核心模块单元测试 + TUI 冒烟测试
docs/design/               # 设计说明（顺序解锁、课题导航）
```

## 参与开发

```bash
pip install -e ".[dev]"
python -m pytest -q        # 全量测试（含 280 题参考解答可解性验证）
```

用 uv 的话：`uv pip install -e ".[dev]"`，然后 `uv run pytest -q`。

添加新课题：在 `qiaoma/curriculum/` 的 `exercises/`、`checks/` 增加镜像文件，
在 `info.toml` 登记课题与题目，并在 `tests/solutions/` 补上参考解答。

## 致谢

灵感来自 [rustlings](https://github.com/rust-lang/rustlings) 与
[pythonlings](https://github.com/abhiksark/pythonlings)，界面基于
[Textual](https://textual.textualize.io/)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
