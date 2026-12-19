# 整曲六阶段验收

新任务的 prep.pass 带 `phraseCheck: 1`。按[人声整句](music.md#人声整句)在试接时先运行 `DJ phrase D/music.json`。audit 核对所有主段及过门的剪口与参考音频，qa 逐处核实际试听范围。已开工的旧目录保留原凭据，用独立剪口卡补查并实际复听。旧 PASS 没有验证新增项目。

锁定修改范围前复核本人指出的听点，分别记清已复现、没查到或暂时无法判断的依据。只把已核实要改的点和明确的偏好列入返工。已撤回的听点单独记更正。若旧范围已锁定，保留旧证据，按有效范围新建修订。不能为凑修前修后差异去改原音。

**DJ Studio v1.13 沿用 v1.4 验收格式。** 定好 scope 后运行 `DJ music D`，按[逐段回听](music.md)核[力量和留白](music.md#力量和留白)，在 audit 前完成 music.json。开头、段内、独唱、附加层和换歌都查。新目录首次通过 prep 时锁定流程版本。已有 v1.2 或 v1.3 的 prep.pass 可按原流程复查，保留原证据。新修订另建目录。

采用[编排对照](arrangement.md)的 `remap trace carrykeys omit through` 时，按选用的主法逐项关联试接和 `music.tests`，和其他编曲策略一样检查。`drop_window` 只参与规划。核实际回鼓与接手拍位时重听实交，记录原版与候选各自的听点。

从工程根执行，DJ 指 python3 -B .agents/skills/edm-dj-producer/scripts/dj.py。D 为本机 .dj-private 下的新任务目录。每步只写当前 JSON，再运行 DJ gate D 阶段名。所有文件路径相对工程根或绝对。以下是字段说明。ID、时间标签和编号用字符串，秒数为数字。开工先确定 scope.json，包含 version、limit（含尾音秒数）、ids（全部主段 ID）、focus（本人点名和制作人判断有风险的接缝标签）。不因重排删掉旧问题。保留旧版。相同输入可复查，已过关的输入变更则另建修订目录，复用未改的证据重新过关，不复制 pass。只做局部对照可用普通 compare，转入全曲须走盲听。

可选的 [exchange 标记与实际对照](exchanges.md)写入计划卡的 seams 或 moments。带标记并选 underlay、lead_in 的接缝在 sweep 对应实际 trial，audit 查 tests.split。选 weave、handoff、callback 时同理查 tests.weave。段内有标记和主法时同样查对应 tests，段内反馈另填 inside。试两种方法时对照音频分开。没有这类标记的旧卡按原有要求复核。持音接唱的 articulation 与换人时的 balance 报告仅供定位。保留接唱时，听完重叠中的每个词和回唱，拿单次回答版作对照。

按[音色复刻与自编伴奏](rebuild.md)在 seams 或 moments 指定 `main` 为 `repatch`、`touch`、`depth`、`score` 或 `restrike`。按[铺垫、反拍与推拉](groove.md)可选 `motif`、`offbeat` 或 `ride`。按[底鼓回归](drop.md)可选 `kickreturn`，写明首击、回鼓及中间谁带拍。各自标相应的症状标签。每种选定主法在 audit 要有同名 `music.json → tests` 对听，接缝在 design 也要有 sweep 的 trial。标出可能的症状只会推荐，实际选用后才要求证据。段内点名的问题仍进 inside。保留不同实际方案的等长对照和听感，禁止拿练习文件充数。可选 `landing` 只试算弱起与整小节余量，改动须重标各处并走原有核验。

按[选唱法与主奏问答](answers.md)指定 `retake` 配 `flat_tail`、`trade` 配 `buried_answer` 时，同样核对接缝试接和独立的 `tests.retake`、`tests.trade`。选 `trade` 要填 `answer` 的角色、整组范围、逐声听窗和相邻拍边界。只标症状可先看建议。测量是可选的，不能替代对听。在 qa 的 `music.answers` 按原编号逐处记实交的 `at title heard`，问答另记 `pulse`。撤掉的只填 `omitted` 和原因。见[示例](answers.md#导出后找回每次出现的位置)。通过 close 后用 `DJ tracklist D` 核实保留的听点。

按[两遍对照操作](returns.md)选择 `main` 为 `recast` 或 `bookend` 时，即使省略 `returns` 时间标记，接缝在 sweep 也要有对应试听，接缝和段内在 audit 都要有 `tests.recast` 或 `tests.bookend`。两种试验的文件对不能相同。仅作为备选、未选为主法也未指定试验的场合不加要求。

qa 按 `DJ plan` 列出的每个决定在 `qa.json` 的 `music.returns` 记本版的 `first`、`again`、`title`、`heard`。撤掉的只写 `omitted` 和具体原因。`seam1`、`moment2` 按原计划中两组各自的位置编号，修改时长后编号不变，按声音重找时间。`DJ tracklist` 将保留下来的回归放进曲目草稿，仍需对照实际 MP3。

本人明确要求最短时长时，在 scope.json 另填 `minimum`（秒）。例如 6 至 10 分钟用 `"minimum":360,"limit":600`。设计总长、含尾音的母带和实际试听件解码时长都要在区间内，两端均可取。未指定下限时省略该字段。

返工写明 `source` 为上次听到的版本。另用 `inside` 列出同曲剪口、段内抢拍等反馈。两组标签互不重复，至少列一项。例子如下。

```json
{"version":"edit_2","source":"edit_1","limit":1800,"ids":["A","B"],"focus":["00:58"],"inside":["01:24"],"delivery":"mp3"}
```

1. prep.json 的 clips 按 ID 建对象。每段填 sources（原曲和分轨路径数组）、cut（已切带余量 WAV）、in/out（源秒）、bpm、energy、beat（强拍弱起与半倍速）、harmony、hook、stems、phrase（可入可出位置与理由）。无把握写具体未决和规避方法。alternates 只按 focus 标签填 {"path":"备选素材路径","fit":"听到的风格联系与两边接法"}。缺原曲说明替补身份及依据。
2. design.json 含 orders（至少两项，每项有 ids 排列、rough 局部串接 WAV、heard 听感）、fixes（每个重点标签对应解决去向）、card（计划文件路径）。计划按 example.json，clips 按入场排序，桥段另列 role=bridge；每个 seam 另加 main 策略 ID 和 reject 放弃另一法的原因。DJ plan 卡片 存文本。粗排只做变化处，别提前做整曲。
3. DJ compare --blind 新目录 A.wav B.wav 或 DJ make --blind 新目录 底.wav 旧声.wav 新声.wav。每处单独随机，勿读取隐藏映射。trials.json 示例为 {"00:58":{"window":"起止和对齐锚点","blind":"新目录","methods":{"A":"延续旧底换主唱","B":"用桥曲交接"}}}，覆盖所有重点，三版加 C。若桥段长度不同，按同一决策点取等长试听窗。
4. 先听编号音频，listen.json 如 {"00:58":{"1":{"time":"第几秒","heard":"跟拍、尾字、认出新主角和厚度"},"2":{"time":"具体秒","heard":"实际听感"}}}。DJ gate D listen 成功后给映射。review.json 如 {"00:58":{"pick":"2","why":"胜因","reject":"其他版落选原因","context":"两侧各四小节复听结论","audio":"上下文 WAV 路径","pass":true}}。听不出改善留简单版。已知答案或未听不可标为盲听。
5. 先通过下文 audit，再 DJ gate D render -- python3 -B 你的整曲脚本.py。检查前四阶段通过再启动子进程。脚本读取 review 按编号映射采用胜者，写新文件。按下文[母带与交付](#母带与交付)填 qa.json，再执行 DJ gate D qa。未通过不交付。
6. 每个试接点用 DJ log "版本 标签 候选" 策略ID tested "取舍和下一轮唯一变量"，再 DJ gate D close。本人反馈随到随记。

工具核字段、文件摘要、音频参数和顺序。听感真伪、创意差异、最终是否使用选中编排须制作人据实复核。检查仅约束本入口，禁止绕开。流程无需等待本人逐关审批。

## 同类排查与二次自审

- scope.json 当本人指出所有衔接有问题时设 "allSeams":true。每处一个独立试接标签。focus 可保留本人最初点名位置，其他同类问题也必须列入 trials。新增桥曲的两端都检查。
- design 同时读取 sweep.json。problem 概括反馈对应的通病，test 写可听的判据。seams 按卡片接缝顺序从 "1" 编到最后，每项写 heard（实际听到什么）、action（怎样处理）、trial（trials 的键）。局部任务确实无问题可用空字符串并写 keepReason。通病要全查，修法因曲而异。
- focus 都要对应实际接缝。inside 不占接缝编号。两组都写 design.fixes，注明旧版哪一击或哪句歌、怎样改。段内点和所有待改接缝都要分别过 trials、listen、review、audit、log，不能用一处换歌的对照替代段内处理。没点名的同类位置也查，完好的段落照实写进 music.json 即可。
- review 后、render 前执行 DJ gate D audit。audit.json 按 trials 的键填写，每项含 at（试听秒点）、diagnosis（自己听初稿发现的具体问题）、change（针对成因改了什么）、before 和 after（初稿和修正后相同规格等长 WAV 路径）、recheck（同窗回听与前后各四小节复核结果）、resolved（布尔值）。保留每轮。优先用本轮初稿与再修稿；上轮实际交付可作初稿。已有听后修正并通过的用真实对照，不做凑次数的改动。若复审改变胜者，更新候选重过盲听再用胜者合成。先随音乐数拍再用节拍参照核强拍，关掉参照还要能跟拍。听桥两端能否先承接再交棒，有必要再试短、长两种长度，不能只拉长空白。检查重复口号和人声遮挡。

## 母带与交付

新工程 prep.pass 含 intervalCheck=1。qa.json 的 music.intervals 必须覆盖全部编排段和每次人声取段，按[人声与伴奏音程](music.md#人声与伴奏音程)填写。旧验收文件不补写，续作时仍按新听法复核。

qa.json 填 master（完整 WAV）、cue（新时间表路径）、fullListen（实际复听版本、设备或单声道限制、范围与问题）、energy（曲线与休息比例）、coverage（各段身份含替补）、openIssues（未解决项数组）。发现问题先修再听。以下字段都用最终版秒数。

- `seams` 按计划顺序从 "1" 逐缝填 start、at、end（实际复听起秒、交接秒、止秒），满足 start < at < end。填 pulse（落拍与稳定性）、bridge（两端与长度）、neighbors（相邻主句影响）、pass（布尔值）。用成片新接点划分主段，禁止照搬计划时间。改变曲序或新增接缝需更新设计再验。
- `music` 写 opening、ending、sections。每个主段例如 `"A":{"at":12,"body":[2,55.5],"priorSeconds":49,"heard":"保住第二轮答句","pulse":"原鼓末拍完整，后半段没走偏"}`。at 落在对应主段。body 为主体起止秒，不含独立过门。返工有 source 时逐段填上版同口径的 priorSeconds，新加段写 0 并说明。工具会列出增减，按内容判断是否剪掉了有用的发展。
- `checks` 按 focus 与 inside 记录每处复听结论。`anchors` 逐一给出同句新位置，例如 `{"00:58":{"id":"A","at":51.7,"phrase":"女声尾字"},"01:24":{"id":"B","at":93.1,"phrase":"第二轮拍手"}}`。段内点须在对应主体里。原句已删就写替代句或收束点及理由。保留旧标签以便找回反馈。
- `delivery` 锁定实际试听文件。先从编排时间线取得含尾音的每声道采样帧数，另核成片。不能用解码后的长度反推期望值，否则母带和 MP3 同时被截短也会漏检。

```text
DJ verify master.wav listen.mp3 --frames 5292000
DJ verify master.wav listen.mp3 --frames 5292000 --copy deliver.mp3
```

示例是 44.1 kHz 的 120 秒。将首条命令输出的 JSON 放入 qa.delivery。heard 为试听件路径，sha256 为该文件摘要，frames 为时间线帧数。release 默认同一路径，另有副本则先填拟交付路径，close 前在本机备好。按原速实际复听，将 windows 按播放顺序填为起止秒对，如 `[[0,61],[60,120]]`。可重叠，不得留空隙或漏尾。只做技术检查时保留空数组，不宣称听完。

核对编码后文件。`DJ verify` 和 qa 会单列实际试听件的综合响度与真峰值。母带合格时，编码仍可能使峰值上升。读数高于 0 dBTP 有过载风险，回到母带留余量，再编码、测量和复听。可先以 MP3 约 −1 dBTP 或更低作参考。一起听强拍、齿音、层叠最密的地方和突然抽空的段落。响度相近时也要对听音色、节奏支撑和空间的变化。

默认只交 MP3。其他格式按本人指定在 scope.delivery 和 verify 的 --format 一致写明，如 wav 或 flac。使用同采样率、同声道数、解码后帧数一致的版本。工具不设解码时长上限。编码补白或剪短导致不符，先检查导出和无缝播放信息。qa 校验完整解码、覆盖及试听件摘要，close 再比对本机交付副本。重导出须重听，不能沿用旧记录。通过后仍待本人听评。

### 随文歌单

每次发音频都在同一条消息里列时间和歌名。整曲 close 后运行 `DJ tracklist 目录`，按本版实交 MP3 和 cue 逐项核对。命令只读，按交付记录校验时间表和副本摘要，以 qa 的实际主体、接缝和回听位置起草。无 close 记录的局部试听按片内时间手列。

- 以 00:00 开始，按播放顺序写分:秒和曲名，串联或混搭写全各曲，独立过渡曲另列。标明主段、首个声音或接手的区别。分开进场时可另标具体听点。引子也写明对应曲名。
- 优先用编排卡 clips 的 title 填正式曲名，缺省用 hook 提示，逐项核查并替换非歌名的提示。修改听点按 qa.anchors 的新秒数列出，跨曲补齐两边歌名，可在该项用 title 指定。只写与本次修改相关的简短听法。
- 有删减时回到实际替代句或收束点，再听新接缝。旧时间只作标明版本的对照。发出前确认音频链接和歌单属于同一版，不能只给外部表格、时间码或工程编号。

## 原曲上下文试听

DJ context 任务目录 cuts.json 新目录。适用于 scope.ids 按原顺序排列且 focus 依次列全相邻接缝的任务。prep.clips 各项的 detail 键为曲名代号，alternates 用 sourceId 或 path 的首个点之前的文件名匹配。cuts.json 按代号索引，每项如 `{"start":12,"cue":14,"end":24,"limit":26,"files":{"mix":["原曲.m4a"],"a":["伴奏.flac"],"v":["人声.flac"]}}`。limit 可选，有禁用段时填允许的末秒。生成 index.html 与单声道 WAV，原切片前后各扩最多 12 秒，提示点仅沿用源记录。试听不够长回原轨。候选从原分轨制作。trials.window 记录两端和锚点，methods 写哪一层先换、保留什么、何时退出。脚本只验证基础证据，音乐差异靠实际听辨。

## 验收留档

close 完成后仍是候选。本人明确认可某一整曲时，先按曲名、版本和实交文件找到对应工程，核对实际策略 ID。以下示例只在本人已验收该版时使用。

```sh
python3 -B .agents/skills/edm-dj-producer/scripts/dj.py log "作品 版本 全曲" weave accepted "本人认可本版，保留原件" --release .dj-private/版本目录
```

`--release` 指向通过 close 的目录。工具核交付件与复听件，成功后把版本、实交路径和 SHA-256 写入本机历史。`DJ start` 显示最近三份验收对照，缺失或内容改变时提示找回原件。以后另开版本并保留原件。局部偏好只记相应听点，不绑定全曲。盲选胜出和技术通过只记 tested。
