![敲码 qiaoma · 不靠 AI，亲手敲每一行 Python](docs/brand/cover.png)

<p align="center">
  <a href="https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.1/qiaoma-1.0.1-windows-x64.zip"><strong>下载 Windows 免安装版</strong></a>　·　<a href="#开始练习">macOS / Linux</a>　·　<a href="docs/guide.md">使用手册</a>　·　<a href="https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.1">v1.0.1</a>
</p>

做**敲码**的初衷很简单。在 AI 能帮你写代码的今天，留一个自己想、自己敲、自己改的地方。

这里没有 AI 补全或代写。打开终端，从算对一碗面的找零开始，一路练到独立写出个人记账本。**32 个课题，293 道中文练习**，判题在本机完成，答案和进度也都留在本机。

![敲码实录 · 修改饭卡余额算法，检查四种消费场景，再查看今日计划和学习统计](docs/brand/demo.gif)

饭卡里有 50 元，牛肉面 12.5 元。直接填 `37.5`，换一张饭卡就错了。试着用两个变量相减，看看四种情况能否全部通过。 [逐张看完整过程 →](docs/v1.0.0.md)

## 开始练习

| 你的电脑 | 下载与启动 |
| --- | --- |
| Windows 10 / 11 x64 | [下载免安装包](https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.1/qiaoma-1.0.1-windows-x64.zip)，全部解压，双击 `Qiaoma.exe`。保留 `runtime` 文件夹，无需安装 Python，首次启动也能离线。 |
| macOS | [下载源码包](https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v1.0.1.zip)，解压后在该目录打开终端，运行 `sh start.command`。 |
| Linux | [下载源码包](https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v1.0.1.zip)，解压后在该目录运行 `python3 start.py`。 |

源码启动需要 [Python 3.10+](https://www.python.org/downloads/)、`venv` 和 `pip`，首次联网安装依赖。Windows 用户也可以用源码包里的 `start.bat`。

<details>
<summary><b>已有 Python 环境，使用 pip 或 uv 安装</b></summary>

在虚拟环境中安装 GitHub Release 提供的 wheel。

```bash
python -m pip install https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.1/qiaoma-1.0.1-py3-none-any.whl
qiaoma doctor
qiaoma
```

也可以用 `uv tool install` 加上同一个 wheel 地址。当前版本仅在 GitHub Releases 分发。

</details>

按 **Enter** 试写一行代码。进入正课后，修改程序，删掉整行 `# 我还没做完`，按 **Ctrl+S** 或 **F12** 检查。下次启动会继续使用原来的学习目录。

[从旧版升级](docs/guide.md#从旧版升级) · [启动自检](docs/guide.md#第一次使用) · [用自己的编辑器](docs/guide.md#用自己的编辑器做题)

## 你想练什么？

按 **F4** 打开课程地图，每个课题都能独立开始。

| 学习方向 | 道数 | 练习内容 |
| --- | ---: | --- |
| 初级 | 120 | 从变量、循环和函数，到读写文件和定义类 |
| 中级 | 80 | 用装饰器、生成器、类型注解和异步任务组织程序 |
| 算法 | 50 | 练双指针、链表、二叉树、回溯和动态规划 |
| 面试 | 30 | 解释语言机制，手写常见算法，分析实际场景 |
| 实战 | 13 | 独立写 10 个函数，再做记账本、成绩管理和文件整理 |

## 卡住了，或者想看看进步？

- **F1 看提示，F10 查手册。** 先想思路，再看例子。需要对照时按 Ctrl+R，参考解答会在只读窗口打开。
- **F5 看报告。** 按 Tab 查看哪些题是独立完成的、最近 30 天练了多少、哪些课题还需要巩固。
- **F7 复习。** 再按 D 从一份原始题面重做今天到期的题，原来的答案会保留。

[知识手册](docs/images/v1.0.0/guide.png) · [学习报告](docs/images/v1.0.0/report.png) · [完整课表](docs/guide.md#课程地图) · [全部快捷键](docs/guide.md#做题界面快捷键)

> 学习目录默认在 `~/.qiaoma`。判题会在本机运行代码，请只打开可信的工作区。

## 参与项目

[![跨平台测试](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/tests.yml)
[![发行包验收](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/packages.yml/badge.svg?branch=main)](https://github.com/MrJiaTu/qiaoma_python/actions/workflows/packages.yml)

[开发与出题](docs/guide.md#参与开发) · [Windows 打包](docs/distribution.md) · [PyPI 发布准备](docs/pypi-release.md) · [反馈问题](https://github.com/MrJiaTu/qiaoma_python/issues) · [MIT 许可证](LICENSE)

界面使用 [Textual](https://textual.textualize.io/)，练习方式受 [rustlings](https://github.com/rust-lang/rustlings) 和 [pythonlings](https://github.com/abhiksark/pythonlings) 启发。
