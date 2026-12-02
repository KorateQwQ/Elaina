# 火焰龙卷观感预览

## 火蝴蝶实时调参页

双击同目录的 `打开火蝴蝶调参.cmd`，或执行 `./Tools/FireTornadoLookPreview/start-editor.ps1`。页面只显示火蝴蝶，默认循环散场片段。「全程」可查看常态生成，「全景」可查看较大活动范围。初次打开、修改参数或换随机种子时，本机服务用正式 C# 粒子逻辑计算整段姿态。页面在内存中按游戏帧索引，播放和拖时间轴都只读取目标帧。

网页使用正式蝶翼曲线、笔触贴图和材质参数。WebGL 在浏览器中执行对应 KL 的溢色提取、四级高斯降采样和重建合成，使用缩放编码的 RGBA8 缓冲区。没有 WebGL 的浏览器使用 Canvas 2D 线条预览。完整技能的 FNA 验证仍使用下方的离线导出入口。

滑块和数值框都可以调参。暂停或拖动时间轴后，改值会用同一随机种子重绘当前帧。初始速度是相对龙卷中心的首帧位移，单位为像素/帧；大小是翼根到翼尖的基础长度，散场蝶使用页面标明的尺度。常态生成间隔设为 0 可单看散场蝶。数量很大时会自动缩短放蝶间隔，以便在消融结束前放完，页面会显示实际间隔。

实机参数直接写在 `ElainaModSkills/Skills/Fire/FireButterflyTuning.cs` 的 13 个表达式体属性里。修改箭头右侧的数值并应用 C# 热重载，下一次施放火龙卷就会使用新值。每个龙卷在首次客户端 AI 时读取一次全部参数。

网页的「保存到项目」只更新这个 C# 文件里对应的数值。「还原项目值」从该文件重新读取。「导出 JSON」可供单独备份。

散场数量支持 0～256。水平和垂直跨度是以龙卷中心为原点的出生椭圆全宽和全高，任一轴设 0 即可单轴分布。落点和绕行相位均随种子变化；少量蝶优先避开后续轨迹，大群在随机候选点中优先选间距较大的落点。高密度下允许交叉。单次数量超过剩余消融帧数时，会在同一帧放出多只。

`./Tools/FireTornadoLookPreview/run.ps1 -BenchmarkButterflies` 使用同一张余焰画面比较 0、16、64、256 只存活蝴蝶的 FNA 绘制耗时，包含 KL Bloom 与每帧一个像素的同步回读。各组预热 15 帧、记录 60 帧，排除粒子生成与游戏逻辑，便于单独评估增加数量的绘制开销。

## 离线导出

把完整的 `FireTornado` 绘制（主体合并层、高亮残片、暗条带、石头粒子、正反两面气流圈、火星粒子）放进 KL 真实的 Bloom 管线（从 KL 源码编译，同 `Tools/BloomBackbufferPreview`），合成到 8 位场景上，用于比较配色与强度方案。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/FireTornadoLookPreview/run.ps1
```

输出在 `.vissandbox/fire-tornado-look/out`：

- `day-*.png` / `night-*.png`：白天/夜晚背景、第 40/75 帧，从左到右依次是 `Program.cs.txt` 中 `Looks()` 列出的方案，缩小一半。`current` 与 `FireTornado` 当前数值一致，改游戏数值时同步修改 `Look` 的默认值。
- `current-night-crop.png`：当前方案夜晚第 75 帧的全分辨率局部，用于检查火星细节。火星的运动与绘制在 `ElainaModSkills/Skills/Fire/FireTornadoSparks.cs`，游戏中的 `FireTornadoSparkDust` 与预览共用；预览按帧数预热粒子，种子固定，背面火星画在龙卷之前、正面火星画在最后，对应游戏中 Bloom 请求的 order。
- `seq-<方案>.png`：淡出进度 0 → 0.9 的序列，用于检查火焰层先消融、暗色层延后的时序。

背景、地面与树只是色块；背面气流圈画在 BehindNPCsAndTiles 层，之后画上的色块会遮住它。不模拟光照、相机缩放与其他图层，最终效果仍以游戏内为准。

`./Tools/FireTornadoLookPreview/run.ps1 -Butterflies` 另行导出 `.vissandbox/fire-tornado-look/out/finale/fire-tornado-butterflies.gif` 和原尺寸局部 `detail.png`。这个模式从施法第一帧开始推进正式火星与蝶的运动状态，按真实消融时序播放盛期末尾、散场和余焰。镜头跟随龙卷，弹幕消失时停住。导出同时检查散场放蝶次数、弹幕后仍有蝶存活及最终回收。蝶翼使用与游戏相同的三维曲线绘制器和预制 `PortalLine.png`。

同目录的 `spiral-release.gif` 以 30 帧/秒播放轴心局部。轨迹检查测量出生偏距、清晰可见阶段的最大上升、横向扩散和单帧位移，并检查绕行经过前后两面时的横移方向。

`./Tools/FireTornadoLookPreview/run.ps1 -Opening` 后台导出 `.vissandbox/fire-tornado-look/out/shell/shell-burst.gif`（左昼右夜）和原尺寸逐帧 PNG。预览与游戏共用风壁、蝶翼、尾迹及点火材质。检查风脚先起、冠口逐渐拉宽，爆发前中心光条保持原轨迹，独立外圈收紧但不塌到轴心；点火后火纹应透过高光可辨，外圈风带应随爆发淡出。预览固定镜头，包含径向模糊，不模拟游戏内震屏。

开场条带分三层：火焰外膜（宽、贴图慢，提前勾出本体体积）、风带（跟随蝶群）和火芯（贴轴细亮丝，绕得更快）。中心风带与火芯保持原先的绕行；外圈是独立的转灯斜纹，在正面保持左低右高，固定横向位置看到斜纹向上移动。`FireTornadoAirflow` 的角度约定与 `FireTornadoSparks` 相同（x = sin(angle)），改任一处都要同时验证开场条带与常态火星是否仍同向。开场蝶翼直接读取 `FireButterflyTuning` 的 `SizeMin/SizeMax` 与 `FireTornadoButterfly.ReleaseSize`，应与散场蝶大小一致。

若修改点火壳的轮廓、材质或展开曲线，先运行同脚本的 `-BakeShell` 更新正式柔光图集，再用 `-Opening` 检查合成效果。只调开场风带或火蝶不需要重烘。

中心风带和火芯始终使用原有 AirFlow2 加色双层光条，不向火面渐变。独立外圈使用 `MantleBand`：各条共享螺距、角速度、轴线和露出高度，仅初始相位有微小固定偏差。`PullStart`、`PulledRadiusRatio` 只收半径，不额外扭转。`-Opening` 会跨三个种子校验实际顶点的斜率、角距和逐帧角速度。按轨道深度先画外圈背面、再画中心光条、最后画外圈正面。外圈用预乘火面和 HDR 亚像素烧边，光晕来自 KL Bloom；原先的火带图集不参与绘制。

材质源码在 `Effects/Content/FireTornadoMantle.fx`。整段和单条预览共享正式 XNB 的同一火面函数。修改 FX 后先运行 `./Tools/FireTornadoLookPreview/compile-mantle.ps1`，再运行 `-Opening` 对照昼夜第 18、38、52、64、69、72、88 帧。只改半径、时序和宽度不需要重编 FX。
