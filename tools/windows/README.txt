敲码 · Windows 10 / 11（x64）
不靠 AI，亲手敲每一行 Python

第一次启动

1. 选择「全部解压」，保留 Qiaoma.exe 旁边的 runtime 文件夹。
2. 双击 Qiaoma.exe。无需安装 Python，首次启动也能离线练习。
3. 按 Enter 开始热身，改好算式再按 Enter 检查。热身通过后按 Enter 进入第一题。
4. 修改代码，删除整行 # 我还没做完，按 Ctrl+S 或 F12 检查。

F10 查手册不计求助。F1 看提示或 Ctrl+R 看参考解答会记录求助。
F2 重置原文件时，按 Enter 或 Esc 取消，按 Y 才会覆盖当前代码。
按 F7，再按 D，选中到期题后按 Enter。到期复习在临时副本中进行，原答案保留。

学习目录与备份

默认学习目录是 %USERPROFILE%\.qiaoma，可粘贴到文件资源管理器的地址栏。
升级前请备份整个学习目录，将程序解压到新文件夹，保留原来的学习目录。
若与外部编辑器保存的内容冲突，请按提示在学习目录的 drafts 文件夹中查找另存的草稿。

如果用过自定义目录，请每次在 Qiaoma.exe 所在的文件夹打开 PowerShell，
将下面的路径替换为包含 info.toml 的原学习目录，再运行
    .\Qiaoma.exe -w "D:\我的练习"

遇到启动问题时，在程序目录打开 PowerShell，运行
    .\Qiaoma.exe doctor
若要检查指定工作区，可用
    .\Qiaoma.exe -w "D:\我的练习" doctor

推荐使用 Windows 终端，窗口至少 80 列、24 行。
本程序尚未签名。若提示发布者未知，请核对下载来源和校验值。
校验方法 https://github.com/MrJiaTu/qiaoma_python/blob/v1.0.2/docs/distribution.md#验证下载
判题会在本机运行 Python 代码，请只打开可信工作区、运行可信代码。

项目主页 https://github.com/MrJiaTu/qiaoma_python
敲码使用 MIT 许可证，详见 LICENSE。
随附 Python 的许可证见 runtime\LICENSE.txt，各依赖许可证见
runtime\Lib\site-packages 下对应的 .dist-info 文件夹。
