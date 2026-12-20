# 敲码 · qiaoma

在终端里亲手敲代码学 Python。从算清一碗面的找零，到独立写出个人记账本，敲码提供 **293 道中文练习**，覆盖 32 个课题。

没有 AI 补全或代写。安装完成后，编辑器、手册、提示、参考解答和判题都能离线使用。答案和进度保存在本机。

[使用手册](https://github.com/MrJiaTu/qiaoma_python/blob/v1.0.2/docs/guide.md) · [Windows 免安装版](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.2) · [操作图集（含示例解法）](https://github.com/MrJiaTu/qiaoma_python/blob/v1.0.2/docs/v1.0.0.md)

![敲码热身题 · 试写一行彩笔算式](https://raw.githubusercontent.com/MrJiaTu/qiaoma_python/v1.0.2/docs/images/v1.0.0/trial.png)

## 开始练习

需要 Python 3.10 或更高版本。建议先激活虚拟环境，下载 [v1.0.2 的 wheel](https://github.com/MrJiaTu/qiaoma_python/releases/download/v1.0.2/qiaoma-1.0.2-py3-none-any.whl)，在下载目录运行以下命令。首次安装需要联网获取依赖。

```bash
python -m pip install ./qiaoma-1.0.2-py3-none-any.whl
qiaoma doctor
qiaoma
```

也可以用 `python -m qiaoma` 启动。敲码先在当前目录和上级目录查找学习工作区，找不到时使用或创建 `~/.qiaoma`。自选目录请在每次启动时用 `qiaoma -w "原学习目录"` 指定。

1. 按 Enter 试写一行，改好算式后再按 Enter 检查。热身通过后，按 Enter 进入「食堂饭卡找零」。
2. 修改代码，删除整行 `# 我还没做完`，按 Ctrl+S 或 F12 检查。F10 查手册不计求助，F1 看提示或 Ctrl+R 看参考解答会记录求助。
3. 按 F4 选课，按 F5 再按 Tab 看学习报告。按 F7 → D，选中到期题后按 Enter，从临时副本开始复习，原答案会保留。

只打开可信的工作区。判题会在本机执行练习代码和检查脚本，子进程不提供安全沙箱。
