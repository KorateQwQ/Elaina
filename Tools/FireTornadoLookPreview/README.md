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

`./Tools/FireTornadoLookPreview/run.ps1 -Opening` 后台导出 `.vissandbox/fire-tornado-look/out/shell/shell-burst.gif`（左昼右夜）和原尺寸逐帧 PNG。底部环带从稀疏火纹逐渐连成旋转的亮弧，沿用爆发环带的前后分层。宽风丝与细火芯都从两侧不同高度显现，前端先随风卷入、尾部稍后跟进；检查第 18、36、54、68 帧的横向收束和点火前的余势。预览使用正式光带、火蝶、尾迹与爆发代码，包含径向模糊，不模拟震屏。

`SourceDistance` 控制来流离轴距离，风丝半径从该起点等比收至 `WindRadius` 或 `CoreRadius`；`EntryTurns` 和 `SpinGain` 控制起转和加速，`WakeDuration` 控制保留多长的飞行历史。开场用宽幅镜头保留两侧远端。导出用三个种子检查两侧入场、前后面交替，并测量八帧前的风头距当前带身折线的距离；只检查头尾间距不能排除整条光带平移。第 68 帧昼景可检查蝶尾连续性；蝶尾继续使用正式 XNB 的 Tail pass，底部环带的消融、颜色和缩放与游戏共用。

改点火壳的轮廓、材质或展开曲线时，先用 `-BakeShell` 更新柔光图集，再用 `-Opening` 验证。只改来流或火蝶不需要重烘。
