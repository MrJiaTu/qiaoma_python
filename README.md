![敲码 qiaoma · 不靠 AI，亲手敲每一行 Python](docs/brand/cover.png)

<p align="center">
  <a href="https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.2/qiaoma-1.0.2-windows-x64.zip"><strong>Windows 免安装版</strong></a> · <a href="#开始练习">其他平台</a> · <a href="docs/guide.md">手册</a>
</p>

在 AI 能帮你写代码的今天，我想留一个自己想、自己敲、自己改的地方。这就是我做「敲码」的初衷。

**敲码**是一款中文 Python 终端练习工具。从算清一碗面的找零，到独立写出个人记账本，**32 个课题、293 道练习**都能在本机完成。

这里没有 AI 补全或代写。代码由你写，程序在本机检查。部分题目会换几组输入，逐项告诉你结果。需要时再打开手册、提示或参考解答。

![试写热身题 · 每盒 4 支彩笔，3 盒一共有多少支？](docs/images/v1.0.0/trial.png)

<details>
<summary>看第一题完整演示（含解法，建议先自己试一遍）</summary>

换一张饭卡、改一碗面的价格，同一段代码还能算对余额吗？动图从第一次提交开始，演示如何订正，再查看今日计划和学习统计。

![食堂饭卡找零 · 从第一次提交到四项检查全部通过](docs/brand/demo.gif)

[逐张看操作过程](docs/v1.0.0.md)（图集取自 v1.0.0，练习步骤仍适用）。

</details>

## 开始练习

**Windows 10 / 11 x64**　[下载免安装版 ZIP](https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.2/qiaoma-1.0.2-windows-x64.zip)，右键选择「全部解压」，打开 `Qiaoma` 文件夹，双击 `Qiaoma.exe`。请保留旁边的 `runtime` 文件夹。无需安装 Python，第一次就能离线练习。

程序尚未签名。如果 Windows 提示发布者未知，请核对下载来源和 [SHA-256 校验值](docs/distribution.md#验证下载)。[Code signing policy · 签名、隐私与卸载](docs/distribution.md#code-signing-policy)

**用本机 Python 启动**　[下载源码包](https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v1.0.2.zip)并完整解压。需要 [Python 3.10 或更高版本](https://www.python.org/downloads/)、`venv` 和 `pip`。首次启动会联网安装依赖。

| 系统 | 在解压目录中启动 |
| --- | --- |
| macOS | 在终端运行 `sh start.command` |
| Linux | 在终端运行 `python3 start.py` |
| Windows 源码版 | 双击 `start.bat` |

<details>
<summary>使用 pip 或 uv 安装</summary>

v1.0.2 通过 [GitHub Releases](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.2) 分发。安装时需要联网下载依赖。使用 pip 时，建议先激活虚拟环境。

```bash
python -m pip install https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.2/qiaoma-1.0.2-py3-none-any.whl
qiaoma doctor
qiaoma
```

使用 uv 时可以运行 `uv tool install` 并在后面加上同一个 wheel 地址。

</details>

## 第一次做题

1. **试写一行。** 按 Enter 进入彩笔热身题，改好算式后再按 Enter 检查。热身不计入进度。
2. **自己动手。** 热身通过后，按 Enter 进入「食堂饭卡找零」。读题、改代码，再删除整行 `# 我还没做完`。
3. **检查答案。** 按 Ctrl+S 或 F12。正式练习停笔约 2 秒也会自动检查。通过后按 F9 暂停跳题，可以多看一会儿。

## 进度在哪里？

代码和进度保存在本机。敲码先查找当前目录和上级目录里的学习工作区，找不到时使用 `~/.qiaoma`。在 Windows 上，可以将 `%USERPROFILE%\.qiaoma` 粘贴到文件资源管理器的地址栏。

如果用过自定义目录，**下次仍请指定同一目录**。例如，在 `Qiaoma.exe` 所在文件夹打开 PowerShell，把示例路径换成包含 `info.toml` 的原学习目录。

```powershell
.\Qiaoma.exe -w "D:\我的练习"
```

备份时请复制整个学习目录。若与外部编辑器的修改冲突，可在学习目录的 `drafts` 文件夹里查找另存的草稿。判题会在本机运行代码，请只打开可信的工作区。

[v1.0.2 发布说明](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.2) · [旧版升级](docs/guide.md#从旧版升级) · [启动自检](docs/guide.md#第一次使用) · [用自己的编辑器](docs/guide.md#用自己的编辑器做题)

## 接下来想练什么？

按 **F4** 打开课程地图。每个课题都能独立开始，课题内的题目按顺序解锁。

| 学习方向 | 题数 | 练习内容 |
| --- | ---: | --- |
| 初级 | 120 | 从变量、循环和函数，到读写文件和定义类 |
| 中级 | 80 | 用装饰器、生成器、类型注解和异步任务组织程序 |
| 算法 | 50 | 双指针、链表、二叉树、回溯和动态规划 |
| 面试 | 30 | 解释语言机制，手写常见算法，分析实际场景 |
| 实战 | 13 | 独立写 10 个函数，再做记账本、成绩管理和文件整理 |

- **查知识点**　按 F10 看手册，不计求助。按 F1 看提示或 Ctrl+R 看参考解答会记录求助。
- **看进度**　按 F3 查看每道题的状态。按 F5 看统计，再按 Tab 查看学习报告。
- **做复习**　按 F7，再按 D，选中到期题后按 Enter。从临时副本重做，原答案会保留。独立通过才计入今天的到期复习目标。

> 普通练习、错题本、收藏夹和专项练习会打开原文件。按 F2 后，Enter 或 Esc 取消，按 Y 确认覆盖当前代码。通关记录保留。到期复习时 F2 只重置副本。

[完整课表](docs/guide.md#课程地图) · [全部快捷键](docs/guide.md#做题界面快捷键) · [学习报告示例](docs/images/v1.0.0/report.png)

## 参与项目

[![跨平台测试](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/tests.yml)
[![发行包验收](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/packages.yml/badge.svg?branch=main)](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/packages.yml)

[开发与出题](docs/guide.md#参与开发) · [Windows 打包](docs/distribution.md) · [PyPI 可信发布](docs/pypi-release.md) · [反馈问题](https://github.com/MrJiaTu/qiaoma_python/issues) · [MIT 许可证](LICENSE)

界面使用 [Textual](https://textual.textualize.io/)，练习方式受 [rustlings](https://github.com/rust-lang/rustlings) 和 [pythonlings](https://github.com/abhiksark/pythonlings) 启发。
