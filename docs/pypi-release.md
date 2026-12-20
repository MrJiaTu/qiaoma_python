# PyPI 发布准备

当前交付渠道为 [GitHub Releases](https://github.com/MrJiaTu/qiaoma_python/releases)。仓库的构建和验收步骤只生成文件，不会向 PyPI 或 TestPyPI 上传。安装步骤见 [wheel 安装说明](pypi.md)。

发布页的 `qiaoma-1.0.2.tar.gz` 是供 pip 安装的 Python 源码分发包，随附独立的安装说明。也可直接安装 wheel。需要查看完整文档和离线图集时，请下载 [GitHub 源码 ZIP](https://github.com/MrJiaTu/qiaoma_python/archive/refs/tags/v1.0.2.zip)。Windows x64 学员可直接使用 [免安装版](guide.md#第一次使用)。

## 在本地复核

在干净的源码目录和开发虚拟环境中操作。建议使用 Python 3.13，确保 `dist/` 为空。构建及安装依赖需要网络连接。

```bash
python -m pip install build twine
python -m build --outdir dist
python -m twine check --strict dist/*
python tools/check_dist.py dist
```

- `build` 先生成源码分发包，再用该包生成 wheel。Twine 检查两份文件的元数据和说明格式。若目录中还有 Windows 免安装包或校验文件，请只向 Twine 传入 `.whl` 与 `.tar.gz`。
- 验收脚本分别创建临时虚拟环境，安装两个包，检查依赖、版本、许可证及 293 套题目、判题脚本和解答。每次安装都会创建默认和自选两个工作区，在自选目录运行 `doctor`、完成第一题并更新课程。验收还会核对答案和通关记录、下一题的检查命令，以及默认工作区有无意外写入。脚本会运行包内代码，只用它检查可信构建。
- 升级版本时同步更新 `pyproject.toml`、`qiaoma/__init__.py`、[PyPI 项目介绍](pypi.md)、首页和各份安装说明中的版本及下载链接。检查介绍中的图片、链接在仓库外也能打开。

## 将来正式发布

1. 确认项目所有权、分发名 `qiaoma` 的可用性和版本号。未查到公开页面也可能存在保留名称或历史冲突。同一版本的同名文件不能重新上传。
2. 由拥有发布权限的维护者启用双因素认证。在 GitHub 创建受保护的 `pypi` 环境，配置审核和发布标签限制。首次发布可在 PyPI 的 [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) 中添加待创建项目的发布者，绑定所有者 `MrJiaTu`、仓库 `qiaoma_python`、未来发布工作流的准确文件名和环境 `pypi`。
3. 另行授权后再添加发布工作流。只允许审核过的标签发布，在独立发布任务中授予 `id-token: write`。用 PyPA 官方发布操作上传同一次构建中已经验收的 wheel 和源码包，核对摘要，只上传这两份文件。无需把长期令牌写入仓库。
4. 如需先在 TestPyPI 演练，请单独配置该站的发布者及环境。正式发布成功后，在干净虚拟环境中从 PyPI 安装指定版本，核对版本和 `qiaoma doctor`，再向用户推荐按包名安装。
