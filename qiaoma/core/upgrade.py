"""按旧版内容指纹更新工作区中的原版判题文件。"""

from codecs import BOM_UTF8
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from .locking import workspace_lock
from .originals_dev0 import COURSE_DIGEST as DEV0_DIGEST
from .originals_dev0 import ORIGINALS as DEV0_ORIGINALS
from .originals_dev1 import COURSE_DIGEST as DEV1_DIGEST
from .originals_dev1 import ORIGINALS as DEV1_ORIGINALS
from .originals_v1 import COURSE_DIGEST, ORIGINALS
from .workspace import check_student_path, create_new_file, packaged_curriculum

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
# v0.9.0 的原版练习和检查，统一换行后取摘要。
_V09_FILES = {
    "checks/algo_array/algo_array10.py": "630b70b3cec19c85d6523f3ce1c7f4734df6207db23ac62896e3d3e119b385b3",
    "checks/algo_stack/algo_stack07.py": "2c0128d5196a8e6b01d9aecdc1c107b95e13c274c616af54e04cf8456a0ee5ab",
    "checks/algo_stack/algo_stack08.py": "166a7faf296c6c6c7a3b5ab71f6f0c833a4ef4bb96b82572ae8cee0583b40d77",
    "checks/algo_stack/algo_stack10.py": "961a1f3ba0d41eac66410fe1c6ea43f4a2df3c908863a4c68102636444a8597b",
    "checks/closures/closures08.py": "f6b467c361d5e5393b68b4494b51a7803dea9384482cae21e7c29469388ad600",
    "checks/dicts/dicts01.py": "b9d6368ec2e9e26108b0f55d3622c5483e0bc0999b4139756564e7cf5af3b355",
    "checks/dicts/dicts02.py": "c878f0a9af7b3305294418ee19cc23a11ed229bdaf7d13fc0d1a1215bf67bbc5",
    "checks/dicts/dicts03.py": "54fcc866a863e3f5d92eef3ee93794f9fd3aa8e6ba45f9a7e538997b74d90950",
    "checks/dicts/dicts04.py": "5a1c1e9c72db7fb9259b637408fc877b30d93c87dc18692fca4fa986a0d38e84",
    "checks/dicts/dicts05.py": "a687e26ff1c2d2585e0262dc5c4d497aa550dad00d342bce4b5d46e0df12fcc6",
    "checks/dicts/dicts06.py": "f8575f5f9156872bbbbc184b2a27129d11c87f883cc6eca3fa60ff6f335abc52",
    "checks/dicts/dicts07.py": "64d0496a107b00792c9b881828589dd9bdb15f7f29fcce7ccddc6858ef1234d0",
    "checks/dicts/dicts08.py": "f1c277b769a541ea3c50975b2a59c2602008368be74bd2876e7a7d09804b7f93",
    "checks/dicts/dicts09.py": "7d6734cbd1295b59d7624fef862928028952c34e08626eeacd976f56b518ddf1",
    "checks/dicts/dicts10.py": "2ee93974cf924792891c313556573143c0f5afd8d3908d5305a253ef58e2207b",
    "checks/exceptions/exceptions01.py": "fa3fac79defc93d2f6b40f7cb2ee1e1b1ee94fe8103e77e2e4ba4a0384db511e",
    "checks/exceptions/exceptions02.py": "ac24e73a8ed1f206befb5d5df6d1819cd7e1d8b666f8d1dfaae8f77e42f3dec2",
    "checks/exceptions/exceptions03.py": "0b09dbedc4352fc19b65e21a2db2b5bed8b3a1d9b8a157283727d4f8bf895384",
    "checks/exceptions/exceptions04.py": "aef16c6eba46e2e04ec72df88b95ff00f1410f11ff8c3bf09536fdeef2c55521",
    "checks/exceptions/exceptions05.py": "14dc6a8ada276872e7949df339ba609057661b91a4fcab486b52dafc0d8b9bfe",
    "checks/exceptions/exceptions06.py": "37d52b36fd5f2bd77cccd8cfa14bd48158315608eabdfa676ec6e3ac27024373",
    "checks/exceptions/exceptions07.py": "c3d30afd705cfacdd6373892a500f272af673abf8a28670b8e4044df04ac5383",
    "checks/exceptions/exceptions08.py": "6e4a55b01d97f0adf6f35b1cfd377e14d95267d5ef5df671571f153d8cc5776e",
    "checks/exceptions/exceptions09.py": "a819b9f9a6937f856b60f0e27eadff466ddad682a46676184f3aa241b0147d02",
    "checks/exceptions/exceptions10.py": "c7901fbac0545013b0bb6504f2215a3ab709bcbd360039c72f23ae52f555f0c0",
    "checks/files/files01.py": "200b1fef42693d99cba6959c153ee8eaa55243eceb838e59b565c65236a34b3a",
    "checks/files/files02.py": "07a5acc1a4eba5dc32df178f7a7e4364285fdbd95ba12a4544b620e2c7e8e557",
    "checks/files/files03.py": "2fd34c65c49367d8915f2f1ab3e92b673003c7fc45abcdb07079bc1ce22fc326",
    "checks/files/files04.py": "45b29d5eca5bcd0cd04635036ce0aa978cf3cb9632be34582d6187b33f0fa730",
    "checks/files/files05.py": "b3395f7e3cf53cf5d658f39c9a050f277a9391685a89599fa2042ffe88698486",
    "checks/files/files06.py": "79fec9e1afa7ba775e774f3870596424c76f46158a56a2c04611ef2c7140fd6e",
    "checks/files/files07.py": "e588d1ea07254e2b6fe150984a9bcb3fac74d9febbe2e38f61e1891f992d232d",
    "checks/files/files08.py": "8aa4c763d5b4164fa22fa9a8a223c8a002b75d5356d671bb529216cc2df87707",
    "checks/files/files09.py": "3e268034f2d262101768dbd699fe76d30bcbf5d36b040e6fcac8c92babf61f1a",
    "checks/files/files10.py": "86f564aa8621a2448cff0229f7d71d630543987d7cd1740244b13b526e87bb11",
    "checks/modules/modules01.py": "a65c95af18765c829e5195ef45c7bc615604634e6aa0cd2982e292126ff11996",
    "checks/modules/modules02.py": "dfcb457d72254be6becc8a4c641266823e1bea2b32dfec1e22cca97d245379dc",
    "checks/modules/modules03.py": "8dc8becf793f67d652117580c55e73ade202c9010b0345a64289913c7c7de8a8",
    "checks/modules/modules04.py": "82b9b55102584d95e6540d390a6246884c1eb5bca7343d42678c76cbc2cf3be5",
    "checks/modules/modules05.py": "b7d68cc4399e30757070797e93d70dc650ac4cf28800613bdd41737a51101a19",
    "checks/modules/modules06.py": "249803c8ed78b8bfcb6058802f44a684b43d5be8f55bdff5a6730f2e050bea5e",
    "checks/modules/modules07.py": "c1c9feeb5d95b1bdb163fa40d3e2b37fb7d8a9ba21a802ee177f96aa01b68ecb",
    "checks/modules/modules08.py": "1f28907cfcafff0dcf7eed2056f4a4b164d8fb5beefb69778d09743f47c004b2",
    "checks/modules/modules09.py": "13d1fd04d3d9c5e757d45c6b3b5edb6b5985fec339f60db1418330433912eb67",
    "checks/modules/modules10.py": "7161dbdd1bd58dd289e461b1eaa90b17d16b5363dea325de9b8659eaa2db59a8",
    "checks/oop_basic/oop_basic01.py": "d94936f24010d82f84c541f8bc63c891214d6eae9f1953cd688aa7e557cfe213",
    "checks/oop_basic/oop_basic02.py": "34047d158ddca2488fa6fd8bf25be9f85e8a7fcb115d7c03817d0edc09c16936",
    "checks/oop_basic/oop_basic03.py": "eb719eae383932300a9caabb67510e4087b3634efd1d4dd8c57c88714042e52a",
    "checks/oop_basic/oop_basic04.py": "1d5ae1b722d18aa5733bc3a43387b449504624ea64c4a6955ff7dac3482c7928",
    "checks/oop_basic/oop_basic05.py": "692d72202179412e339fbd1f27ef08da7e6f171fd744ebf14a150fe78f1362b0",
    "checks/oop_basic/oop_basic06.py": "ed019fdd919a4fc2f08f10a1e14568b682021e6554efdb2e274169632627b082",
    "checks/oop_basic/oop_basic07.py": "861316cba7c7c447369f9c064bed10d8f825c8ffa2ceef33fb5711a7c3380e99",
    "checks/oop_basic/oop_basic08.py": "68191ebd872c32444d2fa90660695ccdf2e055742a73655e6526701a8fda2a52",
    "checks/oop_basic/oop_basic09.py": "4e039512a61cae6cd3b727b348bdcb944bcf4e009f8d175bf7723558e270a55e",
    "checks/oop_basic/oop_basic10.py": "ab53cba2378bda7d65189ca4b13a7f9834c49c207c46c9ad555aafd649b9c211",
    "checks/slicing/slicing01.py": "874d8bdb46e3c567793a3daf36ad719aecceab5af6912b17e8a302cb99c73e4d",
    "checks/slicing/slicing02.py": "53fa4471d56add9fe7facf7dd129af88171db93fb7195ce2dbcc46beea008183",
    "checks/slicing/slicing03.py": "bc289a51a84f7e6ecb58eb0aa1fff4352be6653cbc1dca80b8a9a783c41c3081",
    "checks/slicing/slicing04.py": "ec62d3d924acfaa8fe4f96c17a6ea52b6be3c5ea6df64e037d785a2a040c5580",
    "checks/slicing/slicing05.py": "069b6a00c23ab6f8ed7c08b9b9b82caadd2c282fb768d9e8c6f13e877e67ae8b",
    "checks/slicing/slicing06.py": "ad3d0c4c0333a6052cdbc1e8ff0311d570e087bfc4ac9622f599647d6e38f80c",
    "checks/slicing/slicing07.py": "e147394611f77672038e092f6c0958e06f74ad80a5e0cb00d8b2b5f6f295de18",
    "checks/slicing/slicing08.py": "369d28ea85da53c79cd45cceb2c97c398031532b510c0b5a4cc672e968e827a8",
    "checks/slicing/slicing09.py": "3f4f2ed28db94c804379f36301f93df1a720864c2ba2136543d64c76ae08294b",
    "checks/slicing/slicing10.py": "c43b0b3248d8b2a8c1179cea2bee46fe505e8809fbfafcf83c09511383ce35b5",
    "exercises/algo_array/algo_array01.py": "eaa2118f6057d21f9b2449e057d80da928978295d9825c3d7417e0c4e2054965",
    "exercises/algo_array/algo_array02.py": "dc605ffc19e8b5282a9931b2564b86f4048e83653bff9a07678b071ffba40d92",
    "exercises/algo_array/algo_array03.py": "d72c6eb8cc9f983519f2f56dd9536bce13e71f68768d20b3226d08df4ee1c16d",
    "exercises/algo_array/algo_array04.py": "e3dc8600b2773f28765cc13e2911bd6ba47b2e3977aba0275bf512b94b612901",
    "exercises/algo_array/algo_array05.py": "69a28a64d9e14d259cf61bafd71547720ed03cd8fa4771b3568364b46b38d292",
    "exercises/algo_array/algo_array06.py": "ae3bdf7e0530b54e8932b7727d3f59ff9289cc67a6f77360de6194de080812e6",
    "exercises/algo_array/algo_array08.py": "dab2fc97c65d8d2c73640f78da19b33d40629917b11189e8fd0e9b203d4b0246",
    "exercises/algo_array/algo_array09.py": "03b8d3f2933cee73017643d421f5986ca8ecc049b994579adda40d8acd8e23f5",
    "exercises/algo_dp/algo_dp01.py": "2cbcfc63d3f427e9c6e14ea11f814f66318694e58c8c4993100c2f5cb0a36570",
    "exercises/algo_dp/algo_dp03.py": "13e739d8df71616cb78f9867e29cacac4275ce22d81ca5c97a3c4967cab13655",
    "exercises/algo_dp/algo_dp04.py": "37f60049b089e5128b8e7f6343e0e548483538e512400b922d4b38c83941c953",
    "exercises/algo_dp/algo_dp06.py": "ab21c8b7c301cb1f8e7a5a2704ea740e0276af8417bf9e8450db427e71564423",
    "exercises/algo_dp/algo_dp08.py": "3c8c212b3d9f39038c67e6fee254483ec088c3314b59ef0d7d3c588daed28150",
    "exercises/algo_dp/algo_dp10.py": "c4aa7e1fae34b57fe58977201dab2b0c235a59271ecd97c5134bfeaed2ffbe44",
    "exercises/algo_sort/algo_sort10.py": "67de73f0cd17634e6a47f9bde130a22497c689e922e0a2df2fc2ff306087057d",
    "exercises/algo_stack/algo_stack03.py": "3e8674746b624ad9ff6049c60d60188aa0cba8a7ef115a18b8c9935c742cd98f",
    "exercises/algo_stack/algo_stack05.py": "8a5b9b63045bfceb7e67a9159b50787314d0a15413cf456bead29829aacd81bc",
    "exercises/algo_stack/algo_stack07.py": "fa4ce23dbd570a4c589614c35a9383be550952560ea8db64556d8e11a1196f01",
    "exercises/algo_stack/algo_stack09.py": "b14a65eefe6c3f779e80a14cda763bf93bc41aaa61f52676df478d17da842872",
    "exercises/algo_stack/algo_stack10.py": "57ba155541920a0a24499c434381f9f211cfbe81bb74c25bad851e989393aee7",
    "exercises/algo_tree/algo_tree09.py": "c800969ca3adc6142bbf46c7c2fb2df736d2a26ee0ec58bb35df3f2b58bd8178",
    "exercises/async/async05.py": "c5063eb094158e11de134e2908ceb1a96a22999c03e479b759c8ffc8e64ed64a",
    "exercises/closures/closures03.py": "e838603fb39b0105f592124878a748f8ee3a6748af430f4a4c30b3c55fad5cbe",
    "exercises/concurrency/concurrency01.py": "617364333c35b010fb0bc039f0205d4b37e56aaba70d55a40a13fa7ee0cc2e17",
    "exercises/concurrency/concurrency07.py": "93735b3afe33087b17942384c2e2db7184c14377077a2f812e477bee6674a950",
    "exercises/concurrency/concurrency10.py": "9713114e0124ebba19833466172d82a3185bc9a308af33995631e734cbaa10fc",
    "exercises/conditions/conditions01.py": "2acd673c45f96a0e8adbf77d9d14168be0d11046138178b4f0259250e7e20582",
    "exercises/conditions/conditions02.py": "1ead874f72f4541c7a07d92f196c70c24334c24004754a18d21d558c0856c842",
    "exercises/conditions/conditions03.py": "c5f42f3887d6326ff4e13e930fc42e64038ec623da323c86acca06dfc8ddd160",
    "exercises/conditions/conditions04.py": "9853b7720e06aeb588c7ba62527e9cdeffeceb7d564575e7136bd8c46f41884f",
    "exercises/conditions/conditions07.py": "566c50d951bb6ab5b12008b1de823c62a182c2a06cd9759659a7639060222997",
    "exercises/conditions/conditions09.py": "4b762a7c79da868b8426180d3e803c0f607f2119c595c709f3caeefa02c22680",
    "exercises/context/context02.py": "58814b49c90778f92efc2452ba7e391a0ae5e6b57449ec14f12b7c1463c555bd",
    "exercises/context/context03.py": "cda9b67ec2746d2740911b4894b0e94f8dc3434e67f4880f5bb5f9b2b23ddec0",
    "exercises/context/context08.py": "0b43ebf5dd4016f4166182a6d4586fd860d3b618395f2d4684820de06c90ff2d",
    "exercises/dataclass/dataclass07.py": "33c08db61231b9e347b10244436b7b9f065f85e5e04256966bc89cc5a4d00c19",
    "exercises/decorators/decorators06.py": "4ac819c78427b576ef96cd5bd39b835712632c2d8d809bc89970de0ae9021f00",
    "exercises/dicts/dicts03.py": "47e0eddd3c5268d0bd4f8a9e8c8b0c9841f76a23f527a6da83abf6559108a880",
    "exercises/dicts/dicts05.py": "001d2c1376be1ef8da7459f2889f5f2528efeb51f2ea74f2786729f31a0335c5",
    "exercises/exceptions/exceptions01.py": "cc0a91e8930fcc1569347d8de5e4f296e8a0779c778393b3799e24ee33381c8f",
    "exercises/exceptions/exceptions09.py": "9c0ff6c40a00a3cac47d135628d45f7ba81022896198119bbaf529a9f7d1993f",
    "exercises/functions/functions01.py": "dc9026de2faa3bcff10b8194b5a293632b5f82a13615d8cdb78792a12686b36c",
    "exercises/generators/generators01.py": "170556d558e5bc9a2ede40f36db4d631da4870f6b62dfdaaa3f950f5a07af0df",
    "exercises/generators/generators02.py": "0055dd16adfffc020ba10166b58e16df0c0dab87f0d9caab8a6f0db83d6b57c6",
    "exercises/grades/grades01.py": "2f50383556cadc8f3b93314e1d9f6e44e19239ac0870d45972b2d2e71aa0125c",
    "exercises/interview_basics/interview_basics02.py": "8863d1677c3cfc96d4f83599e204e1e1d7ccfea26989d19adca445087cf0350b",
    "exercises/interview_basics/interview_basics04.py": "7367e0784bd7eb46109ff8652e8dc467a14903c329a7e565a714e929e6b7375c",
    "exercises/interview_basics/interview_basics06.py": "b60a9b9acf5c93a5b323f3fba5c768ea730a2a6be6bbbda0bacd1840b2a59a05",
    "exercises/interview_basics/interview_basics08.py": "4fa42ee7ccdd5bc5ae9d66d3fc6c07e1ff4baebafdb26d84dc7fd0b98c4cce1a",
    "exercises/interview_basics/interview_basics10.py": "6bf564bd8bc819d19847fb9129a83147ae0bb974881a77d339653bea8aa5b3e5",
    "exercises/interview_coding/interview_coding01.py": "4b933959057f8ba9312cb3b50116d023ed6f816766464e92df081f5aa8def02c",
    "exercises/interview_coding/interview_coding04.py": "1cec9f355a196f2e577b908b888d364e190a794f89b1e4e02ee6d1fc9e591557",
    "exercises/interview_coding/interview_coding09.py": "04126587f59191cd0591243bcd13f3ffb90e8b4f21be7e15aebe0e45098ba3ea",
    "exercises/interview_design/interview_design02.py": "6c4e25a973d64d4650a728d7487bcf03e6050eaec3348203c06fde63287d6d29",
    "exercises/interview_design/interview_design04.py": "cb0fc43e8bca672d03d09cf72388d569d8a7805fab2b40c7f20b22dbd3b7e032",
    "exercises/interview_design/interview_design06.py": "49103db4badfbe5bff22514c3c41abbc628c5ad40b8e4cb9f3bbdb80effdc5d4",
    "exercises/interview_design/interview_design08.py": "ed599c7f83019cb217805197d8c95756ac7f4b13aefc1d28f129ee6a9ba4af17",
    "exercises/lists/lists05.py": "291679ef806dc5cea981dfd3437380386b14e513fdc5015dde61bad4f52cc233",
    "exercises/lists/lists06.py": "554a0c927f1b5f29faf2a82756a26dd2f4ef9bfec7f9d1ddf7224cd66302a4b1",
    "exercises/loops/loops01.py": "4cc26c28b9746e918dbdef8bc36202947fca7fe4f4946f029824056658b9cb7d",
    "exercises/loops/loops06.py": "2cbe6019505637a3f2a1d725c9894e885f61e13c066eacd435580efed64d6a99",
    "exercises/loops/loops07.py": "a74ea111103f89b51b8322ada99706bac1b5b05369ba67df8a2ea9725c676266",
    "exercises/loops/loops08.py": "0acafe800cb28aaeb93637b26574a71657ae8e9df3aa1843572d64bfcdaff945",
    "exercises/loops/loops09.py": "ce1e43e954b657bf8946596b52a94c8a34df9df457ce6bf483aa57544ee2b014",
    "exercises/loops/loops10.py": "41d94c1dcd3fc03b11b8fca60c116e0318f84fd639da1c887e6a09262f6be9c7",
    "exercises/modules/modules02.py": "fedd6652924b3b119ed1ae78fd26197e920736fc72511f1bc91b7ce4896f1fd0",
    "exercises/modules/modules06.py": "0e52c727d14f1d2c50842def02487e3ffd2b200eebebf942716308b014a3e6df",
    "exercises/modules/modules09.py": "26c48c7c061fbdc027772793acbb9b96baea3e5c70584ef9aa37e52e19a97650",
    "exercises/oop_adv/oop_adv01.py": "cb2bbcb7ca513347f7c66be2d18dd9be6cc6fb5f405f5d7828d1b6e9b7127412",
    "exercises/slicing/slicing01.py": "8e4bd402593c2373683fde5994efa0b5f96aabfebefaa54eb8e4d6da2dce39da",
    "exercises/slicing/slicing02.py": "7d7b680d618da4ce0a523e4d5ed1e1a1068d798fee758dbf6fd6b7b6d4239a58",
    "exercises/slicing/slicing05.py": "d415710ebd20e64489681300c2ba767a56c500c7b52e48d7e05d43c702d59506",
    "exercises/slicing/slicing08.py": "4ecc2d14c54ef6f10310206f1e672ba0d55886e7789edec321261ffcf300807b",
    "exercises/slicing/slicing10.py": "18d1f57a8b7c515f331f12051d55b9132696ce2b3cce35a5e4e4f26b1371ee22",
    "exercises/strings/strings01.py": "328444af855cbc8d7377d43d181ea444e6bdeeb8b2c2bc1c9a50496499be2c4b",
    "exercises/strings/strings02.py": "43b36434a996e5fd1c3b6f6b910a245d35cdc7c293c060ea8e43d73b16d7f882",
    "exercises/strings/strings03.py": "b0a9d1ca19e7fc48d98ad9d8d4e97a442bd891bc91ea6171ded51f92a8345af8",
    "exercises/strings/strings09.py": "6e7dc5d368e27d42510a4e5e12c76874716363289e1766c9f89483e5cc54af0c",
    "exercises/variables/variables01.py": "4a8f0c0c952d2662b6350b1289f2975473e8cf7be2c107cffc13518dc1323bbe",
    "exercises/variables/variables02.py": "61a83a3109855aaca2b542e865bea580efb2eb4462013b3be6c1503af7d2a955",
    "exercises/variables/variables04.py": "7416177aa85ce39331f87f19c58a1235e6d2ef4dae0587f519af77ea2cdc2546",
    "exercises/variables/variables05.py": "9c1f133e44318916b400f8759fcefed97622ec0d50670e44823164aa2a5bba8e",
    "exercises/variables/variables06.py": "9e6a29e7a6a43c5fe994d8324793d276b3c0c9594b611abc625b3e54d116b2d1",
    "exercises/variables/variables07.py": "89deeb698f51c00160253552735491c1e7db2fb74e5e070bb454624a81a7ced3",
    "exercises/variables/variables09.py": "bd3c74c2d3fe3a28dbf0c08d19cdb15549614b03a1d04dcf78c98d016b71dac8",
}


def _normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _replace(path: Path, data: bytes, *, expected: bytes) -> None:
    """只替换刚才验过指纹的原件，外部编辑器可能在写临时文件时保存。"""
    temp_path = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            temp.write(data)
        if path.resolve() != path or path.read_bytes() != expected:
            raise OSError(
                f"升级期间文件已更改，已保留并停止升级。请重新运行升级命令。{path}"
            )
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def _refresh_originals(root: Path, *versions: dict[str, str]) -> int:
    # 同一题可能经历几版修改，合并指纹后只读取一遍学习目录中的文件。
    known: dict[str, set[str]] = {}
    for originals in versions:
        for relative, digest in originals.items():
            known.setdefault(relative, set()).add(digest)
    updated = 0
    for relative, digests in known.items():
        target = root / relative
        if not target.is_file() or target.resolve() != target:
            continue
        raw = target.read_bytes()
        old = _normalized(raw)
        if sha256(old).hexdigest() in digests:
            new = (packaged_curriculum() / relative).read_bytes()
            if _normalized(new) != old:
                _replace(target, new, expected=raw)
                updated += 1
    return updated


def update_checks(workspace: Path) -> tuple[int, int]:
    """保留 v0.7.0 升级命令，仅处理最初的五道题。"""
    root = workspace.resolve()
    check_student_path(root)
    with workspace_lock(root):
        return _update_checks(root)


def _update_checks(root: Path) -> tuple[int, int]:
    """由两种升级入口在持锁时调用，避免同一进程重复申请文件锁。"""
    updated = _refresh_originals(
        root,
        {"checks/" + path: digest for path, digest in _ORIGINALS.items()},
    )
    return updated, len(_ORIGINALS) - updated


def _refresh_course_files(root: Path) -> int:
    # 只按已知原始内容升级，不凭文件名覆盖学员修改过的答案和自定义检查。
    return _refresh_originals(
        root, _V08_FILES, _V09_FILES, ORIGINALS, DEV0_ORIGINALS, DEV1_ORIGINALS
    )


def update_course(workspace: Path) -> tuple[int, int]:
    """升级标准课程。先核对冲突，最后切换清单，中断后可重新执行。"""
    root = workspace.resolve()
    check_student_path(root)
    with workspace_lock(root):
        return _update_course(root)


def _update_course(root: Path) -> tuple[int, int]:
    from .manifest import load_manifest

    source = packaged_curriculum()
    info = root / "info.toml"
    if info.resolve() != info:
        raise ValueError("课程清单是符号链接，未更新。")
    raw = info.read_bytes()
    current = _normalized(raw.removeprefix(BOM_UTF8))
    latest = (source / "info.toml").read_bytes()
    if current == _normalized(latest):
        return 0, _refresh_course_files(root)
    digest = sha256(current).hexdigest()
    if digest in (COURSE_DIGEST, DEV0_DIGEST, DEV1_DIGEST):
        # 0.8.0 及之后的已知版本均包含实战轨道。仅更新原版题面、检查和清单。
        updated = _refresh_course_files(root)
        _replace(info, latest, expected=raw)
        return 0, updated + 1
    if digest != _OLD_MANIFEST:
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
        if target.resolve() != target:
            raise ValueError(f"新增题目路径中含符号链接，已停止升级。{target}")
        create_new_file(target, content)
    updated, _ = _update_checks(root)
    updated += _refresh_originals(root, _COURSE_FILES)
    updated += _refresh_course_files(root)
    _replace(info, latest, expected=raw)
    return len(extra), updated
