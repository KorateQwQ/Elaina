# 托管拖尾分层回归检查

运行 `powershell -NoProfile -ExecutionPolicy Bypass -File Tools/ManagedTrailPreview/run.ps1`。
可用 `-TmlPath` 指定 tModLoader 安装目录。输出在 `.vissandbox/managed-trail-preview/out`。
修改 KL 的 ReColor.fx 后先运行同目录的 `compile-recolor.ps1`；它仅在隔离目录编译该 Shader，
检查输出时间戳后更新 KL/Effects/Content/ReColor.xnb。
修改风刃 Shader 后运行 `compile-wind.ps1 -FringeOnly`，更新 `Effects/Content/WindSlashFringe.xnb`。不带开关编译的是 KL 的旧效果，不用于当前风刃。

每次运行使用 Roslyn 从当前源码提取 KL 的采样逻辑、缓存/绘制钩子，以及
IceConeProj、MagicMissile、MagicMissleSpawner 的 DrawBehind、PreDraw、DrawManagedTrail 和拖尾配置。
直接编译当前 TrailManager、LayerDrawRequestSystem，提取完整 Bloom 绘制、RenderHelper 和效果绑定，
使用真实 FNA、拖尾纹理及已编译的 VertexDraw、Bloom、ReColor Shader。

检查有足够轨迹点时本帧首次显示、当前头部坐标、存活时完整路径/寿命、先拖尾后本体、
PreDraw 不重复采样、暂停/时停不采样、旧弹幕 PreDraw 行为，以及停止提交后的过期路径。冰锥和生成器在 10 次更新内收缩；飞弹在 `MagicMissileTrailVisuals.FadeTicks` 内保留完整路径，由回调自行处理淡出。这里不模拟飞弹碰撞时的 OnKill 重登记。

另外检查：

- 正式技能拖尾和本体共用 `SkillProjectileBloom` 的 `OverPlayers.Before`，拖尾 `order = -100`，本体 `0`，Bloom 粒子为 `100`。另做分层扫描时只替换拖尾的图层和时机，保留原有排序及过期策略。
- 故意打乱提交顺序，验证按 order 排序、同 order 的 ID 稳定顺序、同 ID 不同 order 的独立批次、`IsFirst/IsLast`、极端 order 和清帧；这些请求只触发一次 Bloom 流程。
- 全部九个绘制层的 Before/After 顺序，普通和 Bloom 回调各执行一次；覆盖开关 Bloom 及有无活动 SpriteBatch。
- 两种拖尾图层与 Before/After、开关 Bloom、场景 RT/backbuffer 的 16 种组合。
- 当中间没有其他内容时，BehindProjectiles 的前后阶段与 Projectiles/Before 输出逐像素一致。
- 后续空 Bloom 图层不改变之前场景的颜色。修复前可复现 2,959 个像素变暗、场景最低 Alpha 从 143 降到 80；
  改用预乘合成后，变暗像素为 0，原本不透明的场景 Alpha 保持 255。

昼夜混合回归提取 WindSlash 的两次绘制、WindSlashDrawing 网格和参数绑定，加载正式 WindSlashFringe 和 WindSlashFlow。
覆盖单条/重叠飞弹拖尾、风刃直接绘制、完整回调、双风刃、混合透明、暗色和纯黑不透明遮挡，昼夜 × RT/backbuffer 共 32 个场景。
以“原回调直接画到 HDR 背景，最终统一截断到显示范围”作为独立颜色参考；UNORM 场景会在混合前截断源颜色，
不适合用作 HDR 混合参考。要求 Bloom 强度为零时恢复该参考 RGB（容差 2/255）、开启光晕只增亮原图、
加法绘制不压暗背景，双风刃的两个尾面都应先于刃口绘制。KL 自 `b008d64` 起对请求层的全部 RGB 做模糊，
暗色也应有光晕；纯黑对照必须遮住背景且不发光，避免将场景底色错误地纳入光晕。

在 RequestBloom 中，KL 绘制助手自动为标准加法/非预乘模式记录正确的遮挡 Alpha。
自定义绘制直接设置 GraphicsDevice.BlendState 时，应使用 DrawSystem.GetBlendStateForBloom；
直接 SpriteBatch.Begin 也应传入该方法返回的状态。自定义 BlendState 仍须自身提供与 RGB 混合一致的覆盖率。

生命周期图片从上到下为冰锥、魔法飞弹、飞弹生成器。白色矩形是用于观察遮挡的替代本体，
不是实际模型或飞弹外观。这是 FNA 离线预览，绘制真实拖尾回调并运行完整 Bloom 模糊/合成。
wind-*.png 使用实际风刃绘制；trail-/overlap-*.png 使用实际魔法飞弹拖尾，均未使用矩形替代该效果。
固定运动轨迹代替 AI，也不模拟真实光照、碰撞、联机和其他模组。游戏内仍需检查高速转向及其他场景内容的遮挡。

源码模板用 `.cs.txt`，生成文件在 `.vissandbox`；这两个工具目录由现有 buildIgnore 排除。

## 风刃弧度对齐

### HTML 动态调参

从模组根目录运行 `powershell -NoProfile -ExecutionPolicy Bypass -File Tools/ManagedTrailPreview/run.ps1 -WindWeb`，在浏览器打开 `http://127.0.0.1:48731/`。服务使用后台 FNA 窗口逐帧运行风刃和 Bloom 绘制，保持启动进程运行即可预览。手动从终端启动时可按 Ctrl+C 结束。

滑块默认值来自 `WindSlashDrawing.cs` 的八个表达式体属性。可调整弧度、刃口厚度、气流强度、尾流长度、辉光、风纹密度、长尾频率和时长。页面记住调整，“对照原版”使用启动时读取的源码值。“复制当前参数”导出对应 C# 属性。修改 HTML 后刷新页面，修改 C# 或编译后的 Shader 后重新启动预览服务。

### 离线对齐检查

运行 `powershell -NoProfile -ExecutionPolicy Bypass -File Tools/ManagedTrailPreview/run.ps1 -WindAlignment`。
单独输出到 `out/wind-alignment`，使用当前 WindSlash 的实际绘制参数和混合模式。
`layer-1.png` 为刃口，`layer-2.png` 为尾面。检查两个网格的 49 个前缘点完全重合，尾面每行沿飞行反方向伸展。`compare-{day,night}-{5,10,30}-{off,on}.png` 对比昼夜和 Bloom 开关；另导出四个方向、1×、1.25×、3× 及连续帧。冷启动和经其他参数绘制后的同帧输出必须逐像素一致。

`approved-651-close.png` 对应 `Tools/WindSlashPreview/index.html` 原型的第 651 帧（时间 650），疾风、原版粉、弧度 90%、辉光 94%、长尾 15 次/秒、450 ms，其余 100%。回归核对该帧代表性长尾的位置、长度和增益，并检查 720 帧内的 180 次伸缩和峰值并发。原型与 KL 使用不同的光晕合成，不做跨渲染器逐像素等同断言。固定流场贴图用 `Tools/FixedTextureBake/run.ps1 -Check` 校验。

## 冰锥碎裂连接段

运行 `powershell -NoProfile -ExecutionPolicy Bypass -File Tools/ManagedTrailPreview/run.ps1 -IceBreak`。
输出在 `out/ice-break`：原效果/补段后的第 0～4 帧，覆盖左、右及斜向。
使用实际 OnKill 中的连接调用、连接几何、两段绘制回调、TrailManager 和完整 Bloom；
爆炸粒子与模型未模拟，橙色十字表示碎裂中心。

验证最后提交的历史路径和偏移不受死亡帧 rotation 改变影响，连接端点保持在旧拖尾头与实际爆点，
新旧两段在四次更新内同步淡出，连接段结束后不残留亮的断口；另检查零长度切线和未采样便死亡。
宽度取冰锥的 TrailWidth（当前 5），存活时的 TrailOffset（100）保持不变。
