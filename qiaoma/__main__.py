"""支持 python -m qiaoma，在终端未配置脚本搜索路径时也可启动。"""

from .cli import main

if __name__ == "__main__":
    main()
