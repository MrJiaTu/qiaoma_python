敲码 · Windows 10 / 11（x64）
不靠 AI，亲手敲每一行 Python

第一次启动

1. 选择「全部解压」，保留 Qiaoma.exe 旁边的 runtime 文件夹。
2. 双击 Qiaoma.exe。无需安装 Python，首次启动也能离线练习。
3. 按 Enter 开始热身，改好算式再按 Enter 检查。热身通过后按 Enter 进入第一题。
4. 修改代码，删除整行 # 我还没做完，按 Ctrl+S 或 F12 检查。

F10 查手册不计求助。F1 看提示或 Ctrl+R 看参考解答会记录求助。
F11 或 Ctrl+O 查看按键，F4 选课。Ctrl+G 打开今日计划，F8 直接续学。
F2 重置原文件时，按 Enter 或 Esc 取消，按 Y 确认。修改过的代码会先保存到 drafts。
按 F7，再按 D，选中到期题后按 Enter。到期复习在临时副本中进行，原答案保留。

中文输入和显示

可以直接输入中文。遇到候选框偏移时，在编辑器或备份路径框按 Ctrl+T。
用输入法选好字，再点「插入」。取消会保留原文。代码编辑器可以按 Ctrl+Z 撤销。
写代码时用英文括号和引号，字符串和注释里的中文可以保留。

若勾号缺字或边框错位，在 Qiaoma.exe 所在文件夹打开 PowerShell，运行
.\Qiaoma.exe --plain
这次启动会使用简单边框和符号。如果汉字仍是方框，请选择能显示中文的等宽终端字体。

学习目录与备份

默认学习目录是 %USERPROFILE%\.qiaoma，可粘贴到文件资源管理器的地址栏。
升级前请备份整个学习目录，将程序解压到新文件夹，保留原来的学习目录。
若与外部编辑器保存的内容冲突，请按提示在学习目录的 drafts 文件夹中查找另存的草稿。

做题时按 Ctrl+B，确认路径后按 Enter 打包。普通练习会保存，不运行代码。
按 F3 选取 ZIP，按 Enter 预览，按 F6 确认恢复到新目录。按 Esc 返回原练习。
复习临时副本不导出。ZIP 未加密，请妥善保管，只打开可信的备份。

也可在程序目录打开 PowerShell，备份和恢复敲码管理的文件。
备份名不能与已有文件重名，恢复时请指定一个尚不存在的新目录。
    .\Qiaoma.exe backup --output "$HOME\敲码备份.zip"
    .\Qiaoma.exe restore "$HOME\敲码备份.zip" --preview
    .\Qiaoma.exe restore "$HOME\敲码备份.zip" --path "$HOME\敲码还原"
    .\Qiaoma.exe -w "$HOME\敲码还原" route
ZIP 包含题面、检查、Python 草稿和学习记录。个人笔记等其他文件请另行复制。
若 state.json 损坏，先运行 .\Qiaoma.exe recover 预览，再决定是否加 --yes 恢复。
恢复会保留损坏的原件。没有上次记录时，请从先前保存的工作区 ZIP 恢复。

如果用过自定义目录，请每次在 Qiaoma.exe 所在的文件夹打开 PowerShell，
将下面的路径替换为包含 info.toml 的原学习目录，再运行
    .\Qiaoma.exe -w "D:\我的练习"

遇到启动问题时，在程序目录打开 PowerShell，运行
    .\Qiaoma.exe doctor
若要检查指定工作区，可用
    .\Qiaoma.exe -w "D:\我的练习" doctor

推荐使用 Windows 终端，窗口至少 80 列、24 行。
本程序尚未签名。若提示发布者未知，请核对下载来源和校验值。
校验方法 https://github.com/MrJiaTu/qiaoma_python/blob/main/docs/distribution.md#验证下载
判题会在本机运行 Python 代码，请只打开可信工作区、运行可信代码。

项目主页 https://github.com/MrJiaTu/qiaoma_python
敲码使用 MIT 许可证，详见 LICENSE。
versions.txt 列出解释器、依赖和输入 wheel 的 SHA256 摘要。
随附 Python 的许可证见 runtime\LICENSE.txt，各依赖许可证见
runtime\Lib\site-packages 下对应的 .dist-info 文件夹。
