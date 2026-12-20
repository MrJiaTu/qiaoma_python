# 敲码 · qiaoma

打开终端，修好第一道「食堂饭卡找零」，再试着独立写一个小账本。敲码提供 **293 道中文练习**，覆盖 32 个课题。练习时没有 AI 补全或代写。编辑器、知识手册、参考解答和判题都能离线使用，学习进度保存在本机。

[查看操作截图](https://github.com/MrJiaTu/qiaoma_python/blob/v1.0.1/docs/v1.0.0.md) · [使用手册](https://github.com/MrJiaTu/qiaoma_python/blob/v1.0.1/docs/guide.md) · [Windows 免安装版](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.1)

![敲码终端练习演示](https://raw.githubusercontent.com/MrJiaTu/qiaoma_python/v1.0.1/docs/brand/demo.gif)

## 开始练习

需要 Python 3.10 或更高版本。建议在独立虚拟环境中安装。下载 [GitHub Release](https://github.com/MrJiaTu/qiaoma_python/releases/tag/v1.0.1) 中的 wheel，在下载目录运行以下命令。

```bash
python -m pip install ./qiaoma-1.0.1-py3-none-any.whl
qiaoma doctor
qiaoma
```

也可以用 `python -m qiaoma` 启动。敲码优先打开当前目录或上级目录中的学习工作区，找不到时会使用或创建 `~/.qiaoma`。

1. 按 Enter 开始热身，试着把加号改成乘号。进入正课后，修正第一题的余额计算，删除整行 `# 我还没做完`。
2. 按 Ctrl+S 或 F12 检查答案。遇到困难时按 F1 看提示，或按 F10 打开本课手册。
3. 按 F4 选择课题，按 F5 查看学习记录。按 F7 再按 D 可以在独立副本中复习，原答案会保留。

只打开可信的工作区。判题会在本机执行练习代码和检查脚本，子进程不提供安全沙箱。
