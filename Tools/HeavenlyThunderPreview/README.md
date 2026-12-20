# 天雷接入与回归

正式技能在 `ElainaModSkills/Skills/Lightning`，施法在 `ElainaActions/Action_Lightning.cs`。复用现有技能图标、云噪声的 R 通道与 KL 短电弧图集。网页和 `Perf` 保留早期演示与独立管线的对照，不能用它们估算当前 KL 版本的绘制耗时。

## 天雷与 KL Bloom

- `ThunderSystem` 在角色绘制后收集画面内的天雷，`ThunderRenderer` 提交一次 `RequestBoundedBloom`，由 KL 在 `Dust.After` 执行。多道雷共享捕获和模糊，边界由图元的屏幕范围决定，KL 另加光晕边距。其他技能只有在同一层、同一时机才会合并。火龙卷的两层与天雷分开处理。
- 雷段先在透明底上取最大值，光斑和粒子随后叠加。调色入口为 `ChannelLight`、`GlowLight` 和 `SpriteLight`。关闭 Bloom 时直接在场景上滤色。正式天雷 FX 只保留 `Lines`、`Glows` 和 `Sprites`。
- 全屏闪光走普通 `RequestAfterDust`，使用 `FlashStrength` 和 `FlashLimit`。仅有闪光时也能绘制，无须申请 Bloom。

## 调整节奏与伤害

- 数值编辑器 `Tools/MageBalance/index.html` 的天雷行可填写“持续秒”。留空使用 `ThunderRules.DurationSeconds` 的 15 秒默认值，也可直接在 `SkillBalance.json` 的 `prototype.Lightning` 行写入 `durationSeconds`。Debug 读取源码配置，Release 读取打包配置。
- `cast` 控制角色占手时间。默认 2 秒中，第 26 帧举到斜上方，第 90 帧星爆，开始计雷暴持续时间。收势按角色动作推进，星爆保留世界坐标，后续落雷围绕施法者当前位置。
- `SkillHitBalance.LightningStrikeDamageMultiplier` 控制每道雷占技能整次伤害的比例，默认 0.05。消耗、冷却、结晶与伤害预算都来自原技能行。大小改变雷道宽度与接地覆盖范围，接地帧对每个命中目标结算一次。分叉、冲击波和余电只负责表现。
- 星爆后按 `ThunderRules.SkyFadeEnd` 渐暗，默认 2 秒后首雷才开始下落。`MeanInterval` 和 `IntervalJitter` 控制后续间隔。雷暴结束不截断已生成的雷。
- 仅施法者在生成每道雷时按 `LockChance`（默认 75%）决定是否索敌。普通敌人权重为 1，KL 潮湿状态用 `WetTargetWeight`（默认 4）。同一元素主体共用一次抽签，未找到合格目标时按原范围随机落雷。
- 用 `DescentTicks` 预判一次，瞄准目标露出部分的中心。`ThunderStrike.ai[0..2]` 依次为种子、生成时的施法者高度、与落点同列的途经高度（0 表示未锁定）。各端在主干裁剪前按弧长平滑变形，之后不再追踪 NPC，也不保证命中。
- 随机落雷穿过施法者上方的砖和液体；锁定更高的目标时，提前在目标高度恢复碰撞。选点、雷道裁剪、接地复查、判伤和贴地电流共用这个高度。若该高度已在液体内部，跳过同列连续的同种液体，仍在下一片液面或地面停下。
- `Targeting.cs.txt` 用两层洞穴、上下两层熔岩和连续深水检查主干命中、接地命中、随机落雷和地板遮挡。`Checks.cs.txt` 区分与格线重合的真实液面和水体内部格线，并检查跨越起碰高度的雷段。
- 接地前复查液面。创建主干或液体截短时更新水平范围和每 8 段的包围盒，精判仍使用原始逐段判定，范围更大的接地圆单独检查。

## 后台检查

在项目根目录运行，需本机 tModLoader、同级 KL、已编译的依赖和 Python Pillow。改动 FX 时带上 `-CompileShader`，通过 KL 的 XNA 编译器更新正式 XNB。工具在隐藏的 FNA 窗口完成一次绘制后退出。

```powershell
pwsh -File Tools/HeavenlyThunderPreview/run.ps1 -CompileShader
pwsh -File Tools/ConstellationSkillPanelPreview/run.ps1 -Culture zh-Hans -ThunderOnly -SkipChecks
pwsh -File Tools/ConstellationSkillPanelPreview/run.ps1 -Culture en-US -ThunderOnly -SkipChecks
```

`.vissandbox/thunder` 中，`cast-*.png` 是起手、蓄力、爆裂、收势，`thunder-running.png` 是双向 13 帧步态，`shore.png` 和 `strike-*.png` 是岸边双雷及其消散。星图截图在 `.vissandbox/constellation-skill-panel/output/<语言>`。

`Targeting.cs.txt` 通过实际排程和弹幕生成参数检查普通目标、潮湿权重、体节、遮挡、预判及位移躲避，并对比客户端与专服路径。用未分组的参考实现对照 102400 组碰撞，其中包含液体截断和对象池复用。排程和碰撞分别计时，预热后取 21 批中位数；前者含弹幕生成拦截，不含实际建雷，后者使用已经建好的路径，不含绘制。`shore.png` 的两道雷分别锁定预览世界坐标 (240,320)、(966,200)。

检查使用实际模组 DLL 的技能、角色动作和图层，直接链接正式路径与绘制源码，加载正式 XNB。隔离宿主拦截弹幕生成以记录参数，单独推进弹幕和缺失弹幕的角色动作。森林截图、手工标定的岸线、白色角色光照和手动指定的双雷时间用于检查外观。实际客户端日光、声音、其他模组叠加以及跨机器联机仍需进游戏验证。

`Bloom.cs.txt` 通过本次构建的 `KL.dll` 执行请求和合成，检查场景目标、直接后缓冲、2/5/7 级的均匀亮度、暗色和零 Alpha 加色、背景排除、全屏请求与局部请求的两种顺序、单独闪光及 Bloom 开关。

## 2026-12-15 离线绘制对照

RTX 3080、FNA D3D11，1 倍缩放，默认 5 级 Bloom。天雷用同一批图元分别重放迁移前的独立管线和 KL 管线。地面在角色中心下方 32 像素，四个落点均在画面内。同步样本取接地后第 3 帧，错开样本每隔 16 帧一道。火龙卷取第 75 帧，绘制前后两层、火星和火蝶。两种技能分别在各自的离线宿主重放。

| 绘制样本 | 1080p 耗时（ms） | 4K 耗时（ms） |
| --- | ---: | ---: |
| 旧独立管线双雷同步 | 0.406 | 0.621 |
| KL 双雷同步 | 0.774 | 1.549 |
| 旧独立管线四雷同步 | 0.668 | 1.037 |
| KL 四雷同步 | 1.139 | 2.404 |
| KL 四雷错开 | 0.857 | 1.739 |
| KL 火龙卷盛期 | 1.249 | 2.694 |

每组连续画 6 帧后读回一个像素，预热后按随机顺序测 21 组，分别扣除同尺寸空场中位数，最后取三轮中位数。耗时包括 CPU 提交和等待 GPU 完成，不含游戏其他负载。同步四雷是压力测试，单个雷暴正常会错开落雷。单独测平地查找落点与生成路径，复用对象池后客户端每道约 0.14 ms，仅生成主干约 0.035 ms，均只在建雷时发生。
