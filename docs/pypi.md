# 敲码 · qiaoma

在终端里亲手敲代码学 Python。从算清一碗面的找零，到独立写出个人记账本，敲码提供 **293 道中文练习**，覆盖 32 个课题。

没有 AI 补全或代写。安装完成后，编辑器、手册、提示、参考解答和判题都能离线使用。答案和进度保存在本机。

[使用手册](https://github.com/MrJiaTu/qiaoma_python/blob/main/docs/guide.md) · [Windows 免安装版](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.1.0) · [操作图集（含示例解法）](https://github.com/MrJiaTu/qiaoma_python/blob/v1.1.0/docs/v1.0.0.md)

![敲码热身题 · 试写一行彩笔算式](https://raw.githubusercontent.com/MrJiaTu/qiaoma_python/v1.1.0/docs/images/v1.0.0/trial.png)

## 开始练习

需要 Python 3.10 或更高版本。建议先激活虚拟环境。首次安装需要联网获取依赖。也可以把命令中的 `qiaoma==1.1.0` 换成从 [GitHub Releases](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.1.0) 下载的 `.whl` 文件路径。

```bash
python -m pip install qiaoma==1.1.0
qiaoma doctor
qiaoma
```

也可以用 `python -m qiaoma` 启动。敲码先在当前目录和上级目录查找学习工作区，找不到时使用或创建 `~/.qiaoma`。自选目录请在每次启动时用 `qiaoma -w "原学习目录"` 指定。

1. 按 Enter 试写一行，改好算式后再按 Enter 检查。热身通过后，按 Enter 进入「食堂饭卡找零」。
2. 修改代码，删除整行 `# 我还没做完`，按 Ctrl+S 或 F12 检查。F10 查手册不计求助，F1 看提示或 Ctrl+R 看参考解答会记录求助。
3. 按 F4 选课，按 F5 再按 Tab 看学习报告。按 F7 → D，选中到期题后按 Enter，从临时副本开始复习，原答案会保留。

本版可在做题时按 F11 查看快捷键，用 `qiaoma route` 查看学习路径。升级前按 Ctrl+B 备份答案、检查、草稿和进度。F3 选择已有备份，Enter 校验，F6 恢复到新目录。个人资料请另行保存。

使用本地 1.1.1.dev0 开发包时，若 F11 切换全屏，可按 Ctrl+O 查看按键。Windows 下可在代码和备份路径框按 Ctrl+T 选字。终端字体缺少勾号或边框时，运行 `qiaoma --plain`。公开的 1.1.0 版本尚未包含这些选项。

也可以在命令行执行 `qiaoma backup --output ../qiaoma-backup.zip`。用 `qiaoma restore ../qiaoma-backup.zip --preview` 预览。确认后改用 `--path ../qiaoma-restored`，指定尚不存在的新目录。

只打开可信的工作区和备份。判题会在本机执行练习代码和检查脚本，子进程不提供安全沙箱。
