"""按旧版内容指纹更新工作区中的原版判题文件。"""

from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from .workspace import packaged_curriculum

# v0.6.0 对应文件的 SHA-256，只统一 CRLF 与 LF，不忽略其他改动。
_ORIGINALS = {
    "strings/strings10.py": "50eda06d6272d8341d7509ac47d92e98b799a8604827fdc8939e31a28d1c51b4",
    "closures/closures08.py": "aa1e5cbfed5f4a2b8e2c969b0a8454080007f12e164c4c857b2f00260b26f897",
    "dataclass/dataclass08.py": "2a07a1c2c902caa10c34ed87b5c472850d7b895e2167d9be284f6a860c58f314",
    "concurrency/concurrency09.py": "7982bc527d27c7f6438d159216427006869d41d08fc8bad09d5c87f1a6cd072b",
    "algo_dp/algo_dp05.py": "89cc590d651457797546988983faaddacbd64362067c7571476d5ba2136844b1",
}


# v0.2.0 到 v0.7.0 共用课程清单。仅替换原封未动的旧题面和判题。
_OLD_MANIFEST = "cd9e282e3ee23732c22ad4564a119bce5d7ad875c23bfbbba008f4f46fc445d6"
_COURSE_FILES = {
    "exercises/algo_sort/algo_sort05.py": "6e1ab34f5dc3c97f817f3c3010d4c9aadec543ee8fc1d83e211d9724415bc7f7",
    "exercises/concurrency/concurrency07.py": "350ae281d5a328c6de52d3bfd980b87e2d8161fb774d3f5c73ea14da80be24d7",
    "exercises/functions/functions05.py": "8e62b464362194e90422c4e754d86594ac334ab7584270b5bf1cc75e402b0f84",
    "exercises/interview_basics/interview_basics05.py": "5b8fd02a057ec40cbdd344aafc5e81adb5f30c962aab2a777341fba32a99c389",
    "exercises/interview_design/interview_design06.py": "7dec1121ccdec0a996aa5b24a7aa726498e19293a507cf61403a3f8411ef7884",
    "exercises/interview_design/interview_design07.py": "4d1a6241c50d18f817a461b9edf8acfb3827aa9c359035ef0648cdd7d72f2bb7",
    "checks/algo_tree/algo_tree09.py": "9088362c1d0b9096aa4ece2903464ee8321c2da38131386f0318d89fb94efbe7",
    "checks/interview_design/interview_design06.py": "8156bebdaa6ed04f37548fe2d6d779ae5fdbb134e8b9384b5335da646bf3dca4",
    "checks/interview_design/interview_design07.py": "ccf6f411594063c12e7fb09b7e01f3e2a444ae1c62580911dbc5ddc2dde2e64e",
}

# v0.8.0 与 v0.9.0 课程清单相同，需单独比对题面和判题文件。
_V08_FILES = {
    "checks/algo_array/algo_array03.py": "b879ebf3fa4f315d316206eb1ab018fb00f3ea070186d785e20f32dfc023077a",
    "checks/algo_array/algo_array08.py": "18ecd0670a5c1842e4cca9db66c1df1ea26138fa562d4deddec34abc99974d14",
    "checks/algo_dp/algo_dp01.py": "b5b90fa8cfc71b33b281857aac71fce5b5be2dcd223a0e2cfb0c74bfc13dab8c",
    "checks/algo_stack/algo_stack02.py": "d5604cc01d0a778318fdca61d76498a29dcc226f1d07863296a2eee32f14213d",
    "checks/algo_stack/algo_stack09.py": "f2b7e0cf7509f919d908e2daade0a661b74b4af7ea3fa26bd0c65052f5940803",
    "checks/concurrency/concurrency01.py": "74a6661b48bf0dd1b121f9ba96ec6552bbbfb9ad1d2adadcda4e81c064d4390c",
    "checks/concurrency/concurrency02.py": "e148bdade8c1733b9afbcdccb3a789ac36d5c288e7deb6a223b0860d52e45e21",
    "checks/concurrency/concurrency03.py": "7f1e6fc711cd7451ba05a55f8ec36b79d40bf14d49b276f44d520a65cdf1b151",
    "checks/concurrency/concurrency05.py": "45be650f5b3a56cec957b931b89b551a632887430b4b7001332e4fb85d738208",
    "checks/concurrency/concurrency06.py": "323b9e2a48a9869824604939d9efa3dab7966cdd786021e4eee818c0dc70db55",
    "checks/concurrency/concurrency08.py": "48e15f6189924b8a3787229ce4617b6075a6e9e563c3ac9f5dba85cb69e4c9c9",
    "checks/conditions/conditions01.py": "672c5129ef096e19e94972e6750704cf2851e6b48c0d77533050ce900b20154e",
    "checks/conditions/conditions02.py": "15e00fa65091f4db66fc2bbe643eaceef38b824f26948781fae14d5685ab55ce",
    "checks/conditions/conditions03.py": "fe796d43800e9e34fc42444385047a8076e2c45dce9e7fdb75d9ce840c19afda",
    "checks/conditions/conditions04.py": "8d19366ff0ed0ef5522b724b929ae576515bd1ae6b20d9155fbc56671e19a760",
    "checks/conditions/conditions05.py": "5e12d7cc9b3e6d05b94c9e002814336b2316bddd8a1b8359d9aacd04c859831f",
    "checks/conditions/conditions06.py": "cdaf39e18c0ea9e8327628350a8ffc4dcdab99519b52e6841c2d5048b0058b66",
    "checks/conditions/conditions07.py": "831ff4204be6db11609ab23b6b9e2a5add349c043f15461fa1f3841e714bb09a",
    "checks/conditions/conditions08.py": "5f23c8208b4c98e3ba20b6b66f91e0a318cc86ae7530d6972563eeb7edda9004",
    "checks/conditions/conditions09.py": "a19328a51c340f83569a6ec2fc3ebd98f2568a2605b6c486a76c4a226af81278",
    "checks/conditions/conditions10.py": "911e4aac31596af515c54f25896d756422411812ace3976bb5f01e65bcd5e2d9",
    "checks/context/context05.py": "4bf6d732292a40a011aa086aaef86bd88d6d23b4deb95151e14c194676ff0881",
    "checks/functions/functions01.py": "6ba4f0add8b2150590cebe9803a436b36f3f1acf67dd5d868248003a60d55b26",
    "checks/functions/functions02.py": "84c2a57f7c9477936eb41c9350ff8e8092a50433446421d0b576ce67bde8f0f2",
    "checks/functions/functions03.py": "e124eeb7ebad59b4616db0b36ba1f90f41767e6af35af31e05bb7e4d0d0c57a3",
    "checks/functions/functions04.py": "8783d5ff605e2da27f32f9a4c6ea07d07a6910a3f4b77d887f5197d9284a100c",
    "checks/functions/functions05.py": "3a62a023744812c4e15a2ca977779ddf9c894804cd6d35352d17dfe055168937",
    "checks/functions/functions06.py": "27a2af68f6a17928ad4a0bf798c7ffff3b8836ca65b79aebba78796a1707a381",
    "checks/functions/functions07.py": "de9910586d36903bf429a1b56597e18c5185766f59f57f82e16f79b658c3bdbb",
    "checks/functions/functions08.py": "f9c324f202a13d0d3b1f7cac70b66e762efcc648da91c280957c7aefb75af5f7",
    "checks/functions/functions09.py": "c03443af35ed3ef01c5f91559d853fce6981bd5c4e016d420b7dbbe966b7f283",
    "checks/functions/functions10.py": "00fe4b90846d98154e22d461ea0b3a5bd70df406937faf387923cde23048d5da",
    "checks/interview_basics/interview_basics07.py": "5860c3adc8bdb7b81d7d8eba331fee2235fa030ef9ec096ba3ced16460a364a2",
    "checks/interview_coding/interview_coding05.py": "afe206b18383fcb06ca934bdd20993b313adeb02ae31d4b361e842c98dccc6e8",
    "checks/interview_coding/interview_coding09.py": "a459c66684b315e70ae576b20cfadd8553f5b239323917c1003b84012687b884",
    "checks/interview_design/interview_design05.py": "84b43e3699e290f932c95a8ef341cd032ed5b0bb84af5a45b2893250c120512a",
    "checks/lists/lists01.py": "8c30dcfabd60515e7ecc12c2727d0a4208b7fe62d944fded52aebb975a22c4e1",
    "checks/lists/lists03.py": "18b0fa5c78f395df8d5bf21c6c14fc0fa0fadc7b43ac4e31c6e2cf64ae135b6e",
    "checks/lists/lists04.py": "eaf03c3eea84021af0ca2b1f28b2c8756680e4910d768064ce1ad69e8e8ac9e1",
    "checks/lists/lists05.py": "59140f83b386b7561ee3846c232f52b3fc02d2c58c74436a2ba34d38654e4cb1",
    "checks/lists/lists06.py": "746204cb3d09da15b354d86cadada9a817d013dbddf7a7ffc3d839db18758dae",
    "checks/lists/lists07.py": "3630ff9a568d05046c9360fb5e904b6c864c63846d8bf093f37675a214fff55f",
    "checks/lists/lists08.py": "c503aa6bc33659a04c12cc30727c55b69f183585e49a8dbcdef7b8dce909a054",
    "checks/lists/lists09.py": "8daf14a2579037106c2bea1e1bbee1f2ba0dd411385031983b6be5abd8f738f5",
    "checks/lists/lists10.py": "5af61cdee0d8517750eaaf3396c14613786329423157640a9cad22fd96d80068",
    "checks/loops/loops02.py": "0ea2fd275efb3e65c13e018069b17b169d30275af0087176b94aa64bd41fc68d",
    "checks/loops/loops03.py": "cb4b48553ec350ce8999cdc13881b87ef165cd7aeb02ba74e6f04c73596bae39",
    "checks/loops/loops04.py": "466fa2f0145a345f5465bbb3938dd3ea91deaef81902b69059be9630916c2d82",
    "checks/loops/loops06.py": "6a5a2b0b1cc435d9035a6451ebfc3a49aeacec0cff94dfc221ed3c85067b808f",
    "checks/loops/loops09.py": "5d98096d79662043362d187ac213a7ea836f70f7a42d2057968278f758cc0329",
    "checks/loops/loops10.py": "caee3ac759e5d33173f16da3537b7c5dc215fd31e684cd7edca1f53d0a5690b9",
    "checks/strings/strings01.py": "2e31fe7426af5c4c11c1524d15b8d8c00a93b123e310c82c5235fbe9ba711451",
    "checks/strings/strings02.py": "8ca33c27d833b4f6e53807530650d17332bc2dbd05947639e0e19648b8b9f217",
    "checks/strings/strings03.py": "3c280136a8f2b952e96145a87e0491f87cd543593d24dcc1c1388b15d0a96799",
    "checks/strings/strings04.py": "996f9d938e37197550f8c9c7e188321a1fad11a41ac526feee4cb3220bb90fa9",
    "checks/strings/strings05.py": "283b3de86cd113b319a6b4af035086cc739e3db885695d6300f3d45a9bcee7fa",
    "checks/strings/strings06.py": "ccb930dfb27100fafc48c143570cfc028bf2610a9d009e90ecaf92b9e79f5556",
    "checks/strings/strings07.py": "281d01b5b17136edb2cf871be8fca506290adb0e43a3f10e06185f2e211e5109",
    "checks/strings/strings08.py": "c191c770d655ec089b30d869949a106c647f12110ef917746ba110de660615ce",
    "checks/strings/strings09.py": "178a65ffe0664eae9001a4413c4e99863e93d42d0703babab8c161535fe49fcb",
    "checks/strings/strings10.py": "6c8722874941eb61ce6fb68c4f6ea241f2f48794036b13be1f211a577e3634f3",
    "checks/variables/variables01.py": "4a2891526eebfeeb366a0209bd95744bb50101f73acb87448aa936209d549982",
    "checks/variables/variables02.py": "1820bf06b37d8d776ed6eac29145889c72721fb141a116229a7b18a193482461",
    "checks/variables/variables03.py": "ed2035a1ab1ea5043c865d419b00de52be15127322a30c8398e42f6b661f8117",
    "checks/variables/variables04.py": "faef2640d7b64ca7a0cfbbd497d76e9faa7ac64906ec302d08442f52ac2d8d8b",
    "checks/variables/variables05.py": "7e7a00b1d0d0ae203cf2c5f53e56f2cc95a9decd28334dd6972ca7b21f3c98fe",
    "checks/variables/variables06.py": "926e864c8d5dd1a19553d8f24706a83bd893edb9bad8844a31b4fa8df7a8303d",
    "checks/variables/variables07.py": "5210259b28dec17aeae932c0759fd33f0cb7e60dd1a8e01c4bc6547707ac28fb",
    "checks/variables/variables08.py": "e94ff6c92a0bbb56cbea54ea3d613e3d9fb74a0e1ef4f4e628284f87eb76de35",
    "checks/variables/variables09.py": "b0b86b259f8d2d22838a950e6703cf8322249deaf684228047cc6c48c89d01d7",
    "checks/variables/variables10.py": "18d24c3b6d2491e5cd029d00b4c230c4357084412994dff16eeff55e6c1c1ed1",
    "exercises/interview_basics/interview_basics07.py": "d6e67b2469b80956e003b6679d3c41af53548532819c4c1b7197e3d1cfe0317c",
}


def _normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _replace(path: Path, data: bytes) -> None:
    temp_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(data)
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _refresh_originals(root: Path, originals: dict[str, str]) -> int:
    updated = 0
    for relative, digest in originals.items():
        target = root / relative
        if not target.is_file() or target.resolve() != target:
            continue
        old = _normalized(target.read_bytes())
        if sha256(old).hexdigest() == digest:
            new = (packaged_curriculum() / relative).read_bytes()
            if _normalized(new) != old:
                _replace(target, new)
                updated += 1
    return updated


def update_checks(workspace: Path) -> tuple[int, int]:
    """保留 v0.7.0 升级命令，仅处理最初的五道题。"""
    updated = _refresh_originals(
        workspace.resolve(),
        {"checks/" + path: digest for path, digest in _ORIGINALS.items()},
    )
    return updated, len(_ORIGINALS) - updated


def update_course(workspace: Path) -> tuple[int, int]:
    """升级标准课程。先核对冲突，最后切换清单，中断后可重新执行。"""
    from .manifest import load_manifest

    root = workspace.resolve()
    source = packaged_curriculum()
    info = root / "info.toml"
    if info.resolve() != info:
        raise ValueError("课程清单是符号链接，未更新。")
    current = _normalized(info.read_bytes())
    latest = (source / "info.toml").read_bytes()
    if current == _normalized(latest):
        return 0, _refresh_originals(root, _V08_FILES)
    if sha256(current).hexdigest() != _OLD_MANIFEST:
        raise ValueError(
            "检测到自定义课程清单，已保留整个工作区。请用 qiaoma init 在新目录体验新版。"
        )

    previous = {ex.id for ex in load_manifest(root).exercises}
    extra = [ex for ex in load_manifest(source).exercises if ex.id not in previous]
    additions = []
    for exercise in extra:
        for path in (exercise.path(source), exercise.check_path(source)):
            target = root / path.relative_to(source)
            if target.resolve() != target:
                raise ValueError(f"新增题目路径中含符号链接，未更新。{target}")
            if target.exists():
                if not target.is_file() or _normalized(
                    target.read_bytes()
                ) != _normalized(path.read_bytes()):
                    raise ValueError(f"新增题目与已有文件冲突，未更新。{target}")
            else:
                additions.append((target, path.read_bytes()))

    for target, content in additions:
        target.parent.mkdir(parents=True, exist_ok=True)
        _replace(target, content)
    updated, _ = update_checks(root)
    updated += _refresh_originals(root, _COURSE_FILES)
    updated += _refresh_originals(root, _V08_FILES)
    _replace(info, latest)
    return len(extra), updated
