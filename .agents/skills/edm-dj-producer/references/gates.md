# 整曲六阶段验收

**v1.3** 定好 scope 后运行 `DJ music D`，按[逐段回听](music.md)在 audit 前完成 music.json，qa 时填 qa.json 的 music。开头、段内、独唱和附加层独立检查，接缝仍走原流程。已用旧版通过 prep 的目录保留原证据，新增 music.json 即可在 audit 前接入。已过 audit 的旧版留作对照，新修订另建目录。

从工程根执行，DJ 指 python3 -B .agents/skills/edm-dj-producer/scripts/dj.py。D 为本机 .dj-private 下的新任务目录。每步只写当前 JSON，再运行 DJ gate D 阶段名。所有文件路径相对工程根或绝对。以下是字段说明。ID、时间标签和编号用字符串，秒数为数字。开工先确定 scope.json，包含 version、limit（含尾音秒数）、ids（全部主段 ID）、focus（本人点名和制作人判断有风险的接缝标签）。不因重排删掉旧问题。保留旧版。相同输入可复查，已过关的输入变更则另建修订目录，复用未改的证据重新过关，不复制 pass。只做局部对照可用普通 compare，转入全曲须走盲听。

1. prep.json 的 clips 按 ID 建对象。每段填 sources（原曲和分轨路径数组）、cut（已切带余量 WAV）、in/out（源秒）、bpm、energy、beat（强拍弱起与半倍速）、harmony、hook、stems、phrase（可入可出位置与理由）。无把握写具体未决和规避方法。alternates 按 focus 标签填 {"path":"备选素材路径","fit":"听到的风格联系与两边接法"}。缺原曲说明替补身份及依据。
2. design.json 含 orders（至少两项，每项有 ids 排列、rough 局部串接 WAV、heard 听感）、fixes（每个重点标签对应解决去向）、card（计划文件路径）。计划按 example.json，clips 按入场排序，桥段另列 role=bridge；每个 seam 另加 main 策略 ID 和 reject 放弃另一法的原因。DJ plan 卡片 存文本。粗排只做变化处，别提前做整曲。
3. DJ compare --blind 新目录 A.wav B.wav 或 DJ make --blind 新目录 底.wav 旧声.wav 新声.wav。每处单独随机，勿读取隐藏映射。trials.json 示例为 {"00:58":{"window":"起止和对齐锚点","blind":"新目录","methods":{"A":"延续旧底换主唱","B":"用桥曲交接"}}}，覆盖所有重点，三版加 C。若桥段长度不同，按同一决策点取等长试听窗。
4. 先听编号音频，listen.json 如 {"00:58":{"1":{"time":"第几秒","heard":"跟拍、尾字、认出新主角和厚度"},"2":{"time":"具体秒","heard":"实际听感"}}}。DJ gate D listen 成功后给映射。review.json 如 {"00:58":{"pick":"2","why":"胜因","reject":"其他版落选原因","context":"两侧各四小节复听结论","audio":"上下文 WAV 路径","pass":true}}。听不出改善留简单版。已知答案或未听不可标为盲听。
5. 先通过下文 audit，再 DJ gate D render -- python3 -B 你的整曲脚本.py。检查前四阶段通过再启动子进程。脚本读取 review 按编号映射采用胜者，写新文件。qa.json 填 master（完整 WAV）、cue（时间表路径）、fullListen（全长复听范围与问题）、energy（曲线与休息比例）、coverage（各段身份含替补）、checks（每个重点标签对应新时间与复听结果）。执行 DJ gate D qa。另核对交付压缩版、时间表和播放器。未通过不交付。
6. 每个试接点用 DJ log "版本 标签 候选" 策略ID tested "取舍和下一轮唯一变量"，再 DJ gate D close。本人反馈随到随记。

工具核字段、文件摘要、音频参数和顺序。听感真伪、创意差异、最终是否使用选中编排须制作人据实复核。检查仅约束本入口，禁止绕开。流程无需等待本人逐关审批。

## v1.2 同类排查与二次自审（必做）

- scope.json 当本人指出所有衔接有问题时设 "allSeams":true。每处一个独立试接标签。focus 可保留本人最初点名位置，其他同类问题也必须列入 trials。新增桥曲的两端都检查。
- design 同时读取 sweep.json。problem 概括反馈对应的通病，test 写可听的判据。seams 按卡片接缝顺序从 "1" 编到最后，每项写 heard（实际听到什么）、action（怎样处理）、trial（trials 的键）。局部任务确实无问题可用空字符串并写 keepReason。通病要全查，修法因曲而异。除段间接缝，也检查段内同类症状，在 heard/action 记录时间和处理。
- review 后、render 前执行 DJ gate D audit。audit.json 按 trials 的键填写，每项含 at（试听秒点）、diagnosis（自己听初稿发现的具体问题）、change（针对成因改了什么）、before 和 after（初稿和修正后相同规格等长 WAV 路径）、recheck（同窗回听与前后各四小节复核结果）、resolved（布尔值）。保留每轮。优先用本轮初稿与再修稿；上轮实际交付可作初稿。已有听后修正并通过的用真实对照，不做凑次数的改动。若复审改变胜者，更新候选重过盲听再用胜者合成。先随音乐数拍再用节拍参照核强拍，关掉参照还要能跟拍。听桥两端能否先承接再交棒，有必要再试短、长两种长度，不能只拉长空白。检查重复口号和人声遮挡。
- qa.json 新增 openIssues 数组和 seams 对象。按同一顺序逐一从真实母带听，填 start、end（数字秒，包住卡片新接点）、pulse（落拍与稳定性）、bridge（两端与长度）、neighbors（前后主句影响）、pass（布尔值）。发现问题如实列出，未解决不得过关。改动后重听相邻和全曲同类位置。审美取舍可列备选，已知缺陷不能当取舍。

## 原曲上下文试听

DJ context 任务目录 cuts.json 新目录。适用于 scope.ids 按原顺序排列且 focus 依次列全相邻接缝的任务。prep.clips 各项的 detail 键为曲名代号，alternates 用 sourceId 或 path 的首个点之前的文件名匹配。cuts.json 按代号索引，每项如 `{"start":12,"cue":14,"end":24,"limit":26,"files":{"mix":["原曲.m4a"],"a":["伴奏.flac"],"v":["人声.flac"]}}`。limit 可选，有禁用段时填允许的末秒。生成 index.html 与单声道 WAV，原切片前后各扩最多 12 秒，提示点仅沿用源记录。试听不够长回原轨。候选从原分轨制作。trials.window 记录两端和锚点，methods 写哪一层先换、保留什么、何时退出。脚本只验证基础证据，音乐差异靠实际听辨。
