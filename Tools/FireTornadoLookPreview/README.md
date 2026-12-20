# 火焰龙卷观感预览

## 火蝴蝶实时调参页

双击同目录的 `打开火蝴蝶调参.cmd`，或执行 `./Tools/FireTornadoLookPreview/start-editor.ps1`。页面只显示火蝴蝶，默认循环散场片段。「全程」可查看常态生成，「全景」可查看较大活动范围。初次打开、修改参数或换随机种子时，本机服务用正式 C# 粒子逻辑计算整段姿态。页面在内存中按游戏帧索引，播放和拖时间轴都只读取目标帧。

网页使用正式蝶翼曲线、笔触贴图和轻透红色板。燕尾的尾突与后翅同步折叠。WebGL 读取正式外缘和尾丝的 HDR 顶点色，用分瓣渐变近似翼膜，在缩放编码的 RGBA8 缓冲区做五级高斯降采样和归一化重建。没有 WebGL 的浏览器使用 Canvas 2D 渐变，不模拟 Bloom。精确颜色、光芯和完整技能以 FNA 离线导出为准。

滑块和数值框都可以调参。暂停或拖动时间轴后，改值会用同一随机种子重绘当前帧。初始速度是相对龙卷中心的首帧位移，单位为像素/帧；大小是翼根到翼尖的基础长度，散场蝶使用页面标明的尺度。常态生成间隔设为 0 可单看散场蝶。数量很大时会自动缩短放蝶间隔，以便在消融结束前放完，页面会显示实际间隔。

网页调节的 13 个数值在 `ElainaModSkills/Skills/Fire/FireButterflyTuning.cs` 里。修改箭头右侧的数值并应用 C# 热重载，下一次施放火龙卷就会使用新值。每个龙卷在首次客户端 AI 时读取一次这组数值。

网页的「保存到项目」只更新这个 C# 文件里对应的数值。「还原项目值」从该文件重新读取。「导出 JSON」可供单独备份。

散场数量支持 0～256。水平和垂直跨度是以龙卷中心为原点的出生椭圆全宽和全高，任一轴设 0 即可单轴分布。落点和绕行相位均随种子变化；少量蝶优先避开后续轨迹，大群在随机候选点中优先选间距较大的落点。高密度下允许交叉。单次数量超过剩余消融帧数时，会在同一帧放出多只。

`./Tools/FireTornadoLookPreview/run.ps1 -BenchmarkButterflies` 使用同一张余焰画面比较 0、16、64、256 只存活蝴蝶的 FNA 绘制耗时，包含 KL Bloom 与每帧一个像素的同步回读。各组预热 15 帧、记录 60 帧，排除粒子生成与游戏逻辑，便于单独评估增加数量的绘制开销。

## 圆翼与燕尾对照

在仓库根目录运行 `./Tools/FireButterflyPreview/run.ps1 -Compare`。隐藏窗口的 FNA 预览使用正式蝶翼绘制器、`PortalLine.png` 和 KL Bloom，左右两栏共用相同姿态和扇翅相位。输出在 `.vissandbox/butterfly-glass/`，每组有 GIF 动图和同名 PNG 首帧：

- `fire`：正式轻透红翼膜。`moonlight`：同一套绘制换成原蓝色色板。两组下排均为 1:1 翼长采样，大图放慢扇翅以便看清轮廓。导出前在透明底检查两套色板的首帧覆盖率逐像素一致，并检查圆翼、燕尾都有足够的半透明着色面积。
- `swarm`：两栏共用同一批 `FireTornadoButterfly`，缩小出生范围，翼长放大 2.5 倍，按每秒 30 个游戏帧慢放。未叠加龙卷本体。

火龙卷和死亡蝶默认都是 B 燕尾，分别由 `FireButterflyTuning.Shape` 和 `FireButterflyDrawing.PinkShape` 控制。把对应属性改为 `ButterflyShape.Round` 并热重载，可单独切回 A 圆翼。两者共用翼膜绘制，分别使用 `FireButterflyDrawing.Fire` 和 `FireButterflyDrawing.Pink` 色板。调参页的基础翼长只影响火龙卷，死亡蝶独立读取 `FireButterflyTuning.PinkSize`。死亡叠加层不经过 KL Bloom，使用 `DeathDissolve.WingGain` 补亮 RGB，不改变翼膜透明度。

不加 `-Compare` 可在 `.vissandbox/fire-butterflies/` 导出当前轮廓的独立环飞和近景动图。环飞轨迹仅用于观察姿态，绘制器与模组共用。

`./Tools/FireButterflyPreview/run.ps1 -Palette` 用同一组飞行实例，逐帧核对正式火蝶、死亡蝶与参考燕尾在 Bloom 前的覆盖率；任一正式入口改回圆翼都会使这项定稿检查失败。`.vissandbox/butterfly-palette/same-frame.png` 取原对照动图第 008 号帧，下方为同一区域放大；`same-flight.webp` 从这帧开始循环。三栏依次为参考蓝、旧版火红、正式轻透红。灰度增量取第 008 号帧中有覆盖的像素，比较开启 Bloom 后与同位置空背景的平均灰度差，不是 Alpha 或物理亮度。

`-Palette` 同时导出火蝶在实机截图背景色 `#409194`（`day.png`）、浅蓝天（`sky.png`）以及关闭 Bloom 的青色背景（`day-unlit.png`）上的六种姿态。上中下三排分别用 1×、2×、4× 投影。按透明底的覆盖率筛出翼膜，每排单独检查亮度的第 5 百分位不低于背景，避免亮边和大图掩盖小尺寸下的暗斑。

`night-base.png` 与 `night.png` 使用相同的五级 KL Bloom，区别仅在于是否向外缘、尾丝写入 HDR 颜色。逐排比较轮廓外像素的红通道增量总和，不把亮边本身算作光晕。`FireButterflyDrawing.FireRimGain` 控制翼尖增益，`FireRootLight` 控制翼根保留多少增益，透明度低于 `FullRimOpacity` 时平滑收回增益。关闭 KL Bloom 时直接使用原色，不改变翼膜、分瓣线或粉蝶。

## 离线导出

火龙卷调色入口在 `ElainaModSkills/Skills/Fire/FireTornadoPalette.cs`。`Flame` 和 `Highlight` 控制大面积火焰，`Core` 控制明亮残片，`Charcoal` 控制暗带和石块，`Ember` 控制火星与烧边，`RingRim` 控制气流圈。调色倍率只影响 RGB，关闭 Bloom 时恢复原始颜色。检查主火纹与黑带的分隔时使用下方 FNA 导出，网页只预览火蝶。

把完整的 `FireTornado` 绘制（主体合并层、高亮残片、暗条带、石头粒子、正反两面气流圈、火星粒子）放进 KL 真实的 Bloom 管线（从 KL 源码编译，同 `Tools/BloomBackbufferPreview`），合成到 8 位场景上，用于比较配色与强度方案。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/FireTornadoLookPreview/run.ps1
```

输出在 `.vissandbox/fire-tornado-look/out`：

- `day-*.png` / `night-*.png` 为日景和夜景的第 40、75 帧。每张图从左至右依次为当前效果、无火星、火星 HDR 10、火星 HDR 5，缩小一半。游戏和 FNA 预览共用 `FireTornadoPalette.cs`，按 KL 默认设置使用 5 级 Bloom。
- `current-night-crop.png`：当前方案夜晚第 75 帧的全分辨率局部，用于检查火星细节。火星的运动与绘制在 `ElainaModSkills/Skills/Fire/FireTornadoSparks.cs`，游戏中的 `FireTornadoSparkDust` 与预览共用；预览按帧数预热粒子，种子固定，背面火星画在龙卷之前、正面火星画在最后，对应游戏中 Bloom 请求的 order。
- `seq-<方案>.png`：淡出进度 0 → 0.9 的序列，用于检查火焰层先消融、暗色层延后的时序。

背景、地面与树只是色块；背面气流圈画在 BehindNPCsAndTiles 层，之后画上的色块会遮住它。不模拟光照、相机缩放与其他图层，最终效果仍以游戏内为准。

`./Tools/FireTornadoLookPreview/run.ps1 -Butterflies` 另行导出 `.vissandbox/fire-tornado-look/out/finale/fire-tornado-butterflies.gif` 和原尺寸局部 `detail.png`。这个模式从施法第一帧开始推进正式火星与蝶的运动状态，按真实消融时序播放盛期末尾、散场和余焰。镜头跟随龙卷，弹幕消失时停住。导出同时检查散场放蝶次数、弹幕后仍有蝶存活及最终回收。蝶翼使用与游戏相同的三维曲线绘制器和预制 `PortalLine.png`。

同目录的 `spiral-release.gif` 以 30 帧/秒播放轴心局部。轨迹检查测量出生偏距、清晰可见阶段的最大上升、横向扩散和单帧位移，并检查绕行经过前后两面时的横移方向。

`./Tools/FireTornadoLookPreview/run.ps1 -NightFinale -CheckDefaults` 在 `out/finale/night/` 逐 tick 导出夜景收尾。`finale.gif` 为原速全景，`wings-slow.gif` 从火焰散开时开始，以半速播放同一组帧的局部，像素放大 3 倍。两段都保留火星、余焰和正式蝶群参数，不额外增亮或聚拢。原生画面为 `000.png` 起的 1000×1200 帧序列，按 `count.txt` 限定帧数，60 帧/秒播放。

`./Tools/FireTornadoLookPreview/run.ps1 -Opening` 后台导出 `.vissandbox/fire-tornado-look/out/shell/shell-burst.gif`（左昼右夜）和原尺寸逐帧 PNG。底部环带从稀疏火纹逐渐连成旋转的亮弧，沿用爆发环带的前后分层。宽风丝与细火芯都从两侧不同高度显现，前端先随风卷入、尾部稍后跟进；检查第 18、36、54、68 帧的横向收束和点火前的余势。预览使用正式光带、火蝶、尾迹与爆发代码，包含径向模糊，不模拟震屏。

火蝶先画拖尾、再画半透明蝶翼。`FireTornadoOpening.BuildTail` 按距蝶身的距离分别调整发光和宽度，防止高亮尾迹从后翅透出。`TailRootInset`、`TailFullLightDistance`、`TailFullWidthDistance` 均以基础翼长为单位。开场导出会在 1×、1.5×、2× 下检查蝶心没有尾迹颜色、亮带与蝶身之间有过渡，且没有整条消失。可对照第 17、23 帧的高速入场与第 68 帧的弯道。

`SourceDistance` 控制来流离轴距离，风丝半径从该起点等比收至 `WindRadius` 或 `CoreRadius`；`EntryTurns` 和 `SpinGain` 控制起转和加速，`WakeDuration` 控制保留多长的飞行历史。开场用宽幅镜头保留两侧远端。导出用三个种子检查两侧入场、前后面交替，并测量八帧前的风头距当前带身折线的距离；只检查头尾间距不能排除整条光带平移。第 68 帧昼景可检查蝶尾连续性；蝶尾继续使用正式 XNB 的 Tail pass，底部环带的消融、颜色和缩放与游戏共用。

改点火壳的轮廓、材质或展开曲线时，先用 `-BakeShell` 更新柔光图集，再用 `-Opening` 验证。只改来流或火蝶不需要重烘。
