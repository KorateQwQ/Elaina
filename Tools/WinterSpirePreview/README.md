# 无尽冰塔 · 最终奥义演出方案

伊蕾娜将目标周围的空间冻结。冰壁压住镜头，黑场退去时，目标脚下已经是一望无际的冰原。冰塔将冰原压碎，白光散去后回到原战场。即使目标悬在半空，它也始终留在原世界的战斗位置。

## 分镜

| 阶段 | 画面与动作 |
| --- | --- |
| 现实施法 | 伊蕾娜挥杖，冰棱和小冰花向冰核汇聚。冰晶升空，沿途洒落冰屑，环境转暗，目标身上凝霜。 |
| 高空急坠 | 冰核在云下短暂收拢，绽成六瓣冰花。云层掠过冰花，冰塔破云逼近。冰壁沿俯冲方向遮光、失焦，完全压住镜头的短暂黑场内切换背景。 |
| 冰原显现 | 冰壁移开，极光、冰川和整片冰面同时入镜。近景已有冰裂和山峰倒影，中央给目标留出轮廓。空中目标保留悬空姿态。省去冰面从中心向外凝结的过程。 |
| 碾压与终击 | 塔尖击中冰面，第一波碎冰沿接触面崩开。后续冲击逐次加快，冰屑迎面掠过。终击时可以让冰裂像镜面破碎一样扩散，随后雪浪和强光盖住画面。 |
| 回到现实 | 白屏完全遮住视野时撤去冰原，恢复游戏镜头。白光退去时，整片战场已飘满余雪和冰蓝浮光，画外还有雪花随风飘入。近地的光点稍亮，贴地薄雾散去后，余雪和浮光仍会飘动片刻，陆续隐去。目标仍在原处，地形、植被和环境光照保持原样。 |

## 游戏接入

- 星图可直接研习。测试参数在 `WinterSpireSkill.cs`。施法时记录施法者中心和未被演出改变的世界视野大小。`ai[0..2]` 同步帧、宽、高，`ExtraAI` 同步落点；本地玩家进入范围按当前帧接入画面及音轨，离开或切地图归还镜头。重复施放替换自己的上一座塔。
- 0～205 帧：`SpireTimeline.Ascent` 从观众机位转向施法点，先抬升推近，再加速上移到云幕接管。`CastPass` 叠加两层薄云，靠近地图上界也保留速度参照。
- 206～539 帧：按原施法范围逐帧请求 KL `ForcedFreeze`，无视霜裂，多部位按元素锚点共享控制。仅 206～320 帧停止世界绘制。强制冻结和普通冻结共用冰异常与冰霜外观；索敌、增伤用 `ElementalStatusRules.IsFrozen(npc)`，不要只查普通冻结 Buff。最后一份请求结束后正常进入霜裂。
- 321～539 帧：恢复实体绘制，冰原替换环境，物块后实体上方再画半透明冰层；镜头对准冻结时选出的落点，优先首领，不传送 NPC。540 帧白屏内恢复世界，余雪继续至 680 帧。
- 369～539 帧：单机或服务端每帧检查原范围。持续碾压按弹幕的局部免疫表每个血条独立间隔 12 帧，中途入场立即受击。369、402、429、447 帧另结算重击，不读写碾压冷却。全程在场且存活的敌人共 15 跳碾压、4 次重击。
- [KL 演出接口](../../../KL/Drawing/WORLD_SCENE.md)；`SpireRenderer.cs` 和 `WinterSpire.fx` 为游戏及离线预览实际共用实现。FNA 版并非 HTML 的逐像素复制：冰原用烘焙底图、云海和模型材质由运行时 Shader 绘制，粒子按预览轨道批量提交，拖影在最终合成内与 KL 最强请求比较。

### 重建和检查

从伊蕾娜根目录执行：

```powershell
node Tools/WinterSpirePreview/export-game.cjs # 需 Playwright + Chrome
./Tools/WinterSpirePreview/compile.ps1 # 修改 FX 后生成正式 XNB
./Tools/WinterSpirePreview/game-check.ps1
./Tools/WinterSpirePreview/logic-check.ps1
./Tools/ConstellationSkillPanelPreview/run.ps1 -Culture zh-Hans -LocalizationOnly -SpireOnly
./Tools/ConstellationSkillPanelPreview/run.ps1 -Culture en-US -LocalizationOnly -SpireOnly
```

导出生成 `Effects/Tex/WinterSpire/` 下 `Icefield.png`、`Veins.png`、`Sky.png`、`Flakes.png`、`Spire.bin` 和 `Track.pcm`。二进制按小端存储：顶点数、每顶点 10 个 float，然后 681 组镜头和批次。每帧 28 个 float；每批 uint16 数量、1 字节混合模式和 15 字节/实例数据，数量为 0 结束该帧。音轨为每帧 800 个 48kHz 立体声 PCM16 采样。固定资源不在游戏加载时生成。

`game-check` 隐藏运行全部帧及多分辨率关键帧，红色测试条模拟后景实体，结果在 `.vissandbox/winter-spire/fna`。`logic-check` 在独立进程安装实际 IL 钩子，使用游戏类型测试观众、控制、伤害排程；世界状态和伤害出口为测试替身。仍须在客户端实测真实 NPC、光照、音频、地图切换与多客户端延迟。

## 预览范围

直接打开 [index.html](index.html)，点击「有声重播」或按 R，从头播放带配乐的演出。首次自动预览不出声；开始播放后，按 M 或点击「声音」切换静音，按 B 或点击「配乐」切换钢琴混音与原音效。空格暂停或继续，拖动进度条或按左右方向键会暂停并定位到指定帧。分镜、速度、循环和纯色模式共用同一条时间轴。

完整预览长 11.35 秒，5.34 秒在黑场中切到冰原，6.15 秒触地，7.50 秒开始渐白，9.00 秒全白时切回开场的山林。点击「余雪消散」可查看收尾。

当前 HTML 展示场景与特效，开场和收尾共用同一片山林模拟正常游戏画面，落点处为目标预留空间。目标形象、实时战场、定身、伤害和联机同步留到游戏接入时处理。整屏镜面裂纹为可选表现，预览以白屏衔接。

## 回归

`index.html` 内嵌两版 48 kHz 双声道 PCM16。`export-game.cjs` 只导出原音效，不将预览配乐带入游戏。

《雪落之前》钢琴与弦乐版：钢弦木吉他轻扫起句，钢琴和独奏小提琴接力渐强。5.34 秒黑场收弓、抬踏板，保留渐弱的厅堂残响；5.77 秒钢琴右手先起，6.15 秒触地才加入低音和弦乐齐奏。急板按 130 BPM 写六连音，两组小提琴拉长句，中低弦用短弓回应。进入白场时抽掉六连音的弱音，跨拍重音接成尾句，翻高八度后由本曲的 Aadd9 和弦尾音倒放收束。配器和乐谱写在 `arrange-score.py`，不读入参考歌曲，也不使用鼓组。

钢弦木吉他和指板摩擦来自 Frank Wen 的 [FluidR3 GM](https://github.com/gleitz/midi-js-soundfonts)（[CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/)，变速、剪辑、叠加刮弦纹理和混音）。钢琴来自 Alexander Holm 的 [Salamander Grand Piano](https://tonejs.github.io/audio/salamander/README)（[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)，经移调、泛音塑形及混音），独奏小提琴、弦乐组、竖琴与钟琴来自 [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE/tree/440300901dfe9275fd84e0b7763af1f8443ae62e)。

在本目录用下列命令重建试听版（Python + NumPy，`ffmpeg` 在 PATH 中，或用 `--ffmpeg` 指定）。首次加 `--fetch` 下载缺少的乐器单音，之后可去掉此参数离线烘焙，播放页面不联网。`BGM.wav` 是配乐，`Mix.wav` 含冰塔音效，`Piano.wav`、`Guitar.wav`、`Strings.wav` 可单听钢琴、木吉他和弦乐。更新原音效时先运行 `python bake-audio.py 新版.wav`，再用新版 WAV 重新编混。

```powershell
$out = New-Item -ItemType Directory -Force "$env:TEMP/SpireMix"
$dry = Join-Path $out "Icefield-$([guid]::NewGuid()).wav"
python bake-audio.py --extract $dry
python arrange-score.py $dry $out --keys "$out/keys" --ensemble "$out/ensemble" --guitar "$out/guitar" --fetch
python bake-audio.py --mix "$out/Mix.wav"
node check-audio.cjs
```

`python bake-audio.py --extract --mix 试听.wav` 可取回混音。音频回归在离线 Chrome 中检查黑场渐弱与弱起、触地强弱反差、六连音起音和尾句回升，并检查切换配乐、拖动定位、静音、分镜和变速循环。

在已安装 Chrome、Node.js 和 Playwright 的环境中运行 `node Tools/WinterSpirePreview/check-motion.cjs`。可在命令末尾附加旧版 HTML 路径做对照。碎冰轮廓由同目录的 `bake-flakes.py` 烘焙并嵌入页面。
