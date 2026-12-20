敲码 · Windows 10 / 11（x64）

1. 请先完整解压压缩包，保留 Qiaoma.exe 旁边的 runtime 文件夹。
2. 双击 Qiaoma.exe。无需安装 Python，首次启动也能离线练习。
3. 按 Enter 开始新手引导。修改代码后按 Ctrl+S 或 F12 检查。

默认学习目录为 %USERPROFILE%\.qiaoma，保存你的答案和进度。
升级时可解压到新文件夹，原学习目录会继续使用。请定期备份学习目录。
如果在其他位置已有工作区，请在 Qiaoma.exe 所在文件夹打开 PowerShell，运行
    .\Qiaoma.exe -w "D:\我的练习"

如遇启动问题，请在该文件夹打开 PowerShell，运行
    .\Qiaoma.exe doctor
推荐使用 Windows 终端，窗口至少 80 列、24 行。
判题会在本机运行 Python 代码，请只打开可信工作区、运行可信代码。

项目主页 https://github.com/MrJiaTu/qiaoma_python
敲码使用 MIT 许可证，详见 LICENSE。
随附 Python 的许可证见 runtime\LICENSE.txt，各依赖许可证见
runtime\Lib\site-packages 下对应的 .dist-info 文件夹。
