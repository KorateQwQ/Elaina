# 角色像素绘制与动作预览

## 绘制指南与定稿

- 新角色先对照伊蕾娜与 Saber 的画师原稿，项目定稿优先参照天童爱丽丝与桐间纱路。[画师原稿](角色像素立绘指南.md#画师原稿参考) · [天童爱丽丝分层图](最终成品/天童爱丽丝/立绘/天童爱丽丝分层图.png) · [桐间纱路分层图](最终成品/桐间纱路/立绘/桐间纱路分层图.png)
- 画站姿、分图层或调整发色，见[角色像素立绘指南](角色像素立绘指南.md)。头顶、贴脸发束和后发的明暗关系见[头发的前后分色](角色像素立绘指南.md#头发的前后分色)。
- 画新角色的腿时，纤细体型可参考伊蕾娜，大腿结实、体型接近艾莉丝的角色可参考艾莉丝的定稿。见[按体型选腿部参考](角色像素立绘指南.md#按体型选腿部参考)。
- 做跑步循环，见[跑步动画注意事项](跑步动画注意事项.md)。其中有换衣摆后的髋膝定位、交步时追踪同一只脚，以及侧发、领带的分段回摆。
- 查看已确认的画稿，见[天童爱丽丝成品](最终成品/天童爱丽丝/)和[艾莉丝跑步定稿](跑步研究/艾莉丝/README.md)。

## 死亡击飞回归

`pwsh -File Tools/PlayerPosePreview/run.ps1 -Dissolve` 运行死亡回归并在 `.vissandbox/death-pose-preview/dissolve/` 输出正式绘制帧、缩放对照与 `dissolve.gif`，不改写跟随镜头图解。左侧为平地戴帽常服，右侧为高空反向常服。另有泳装和 108 格高空场景。第 118、119 帧对比原始身体像素，第 120 帧检查消融，后续检查暂停重绘、粉蝶存续、清场与中途复活。第 265、300 帧另检查死亡蝶没有误用火红色板。正式死亡特效调参见 [DeathDissolve](../../System/DeathDissolve.cs) 和 [蝶群路线](../../System/DeathDissolve.Wings.cs)。

[常服碰撞箱](图解/死亡动画碰撞箱/常服.png) · [泳装碰撞箱](图解/死亡动画碰撞箱/泳装.png) · [镜头跟随动图](图解/死亡动画碰撞箱/镜头跟随.gif)

青框是当前姿势与地形碰撞的矩形，标注为宽 × 高，黄点是镜头跟随的腰点。每格对应游戏中的一块砖。图解使用默认配置，常服朝右、泳装朝左，方便核对镜像偏移。游戏内不绘制辅助标记。

```powershell
python -B -X utf8 Tools/PlayerPosePreview/bake_death.py --check
pwsh -File Tools/PlayerPosePreview/run.ps1 -Death
```

原稿更新后去掉 `--check`，从[常服](最终成品/伊蕾娜/制作/受击场景/README.md)和[泳装](最终成品/伊蕾娜（泳装）/制作/受击场景/README.md)的图层合成 `Items/Armors/新版身体/Death.png`、`Items/Armors/Swimsuit/Death.png`。两张图均为朝右的 64×512 透明帧条，八格腰点一致。[KL 通用动作与碰撞箱](../../../KL/Drawing/PlayerPoses/README.md#死亡击飞)负责运动，伊蕾娜侧选择衣装并处理帽子。扫帚由原版死亡流程解除，死亡动画不再绘制。纱路测试时装尚无同规格的八帧条，当前与未穿泳装时一样使用伊蕾娜常服死亡动作。

`-Death` 自动检查资源并重建上方三张图。[PlayerDeathPose](../../../KL/Drawing/PlayerPoses/PlayerDeathPose.cs) 的默认矩形或贴图更新后重新运行即可。隐藏 FNA 宿主将实际相机下的画面和同帧的 `TopLeft`、`Size`、腰点写到 `.vissandbox/death-pose-preview/` 的 `follow-*.png` 与 `follow.json`，由 [death_review.py](death_review.py) 标注。直腿图选后仰转平的一帧，动图保留过渡过程。

同一输出目录保留固定镜头对照。`death.gif` 上排为平地死亡、下排为骑扫帚时在空中死亡，左列常服、右列泳装。`death.png` 对照两套衣装从空中落地的完整八帧，`0-00.png` 等保留每 tick 的原生画面。平地可能在第三张下落帧前触地，落腿与侧躺从实际触地时刻算起。

[回归代码](DeathPoseChecks.cs.txt) 调用安装版的 `PlayerLoader.PreKill/Kill`、`Player.UpdateDead`、`Main.DoDraw_UpdateCameraPosition` 和 `LegacyPlayerRenderer.DrawPlayers`。检查两格宽竖井、平台边缘、斜坡、半砖、墙、低顶、双向逐像素首帧、穿戴快照和配置往返。相机检查覆盖本地跟随、远端隔离、暂停重绘、缩放、震屏、世界边界、复活、幽灵与离线清理。隐藏宿主提供白光、角色身份与坐骑编号，模拟确认死亡及卸坐骑，不调用会写真实存档的完整 `KillMe`。实机仍需核对本地与远端从受击到复活的连续效果。

## 移动攻击回归

在模组源码根目录运行 `pwsh -File Tools/PlayerPosePreview/run.ps1`。打开 `.vissandbox/player-pose-preview/running-attack.png`，从上到下依次为向右空手跑、向右单手攻击、向左空手跑、向左单手攻击。每列对应同一个跑步帧，纵向比较同朝向的两行即可核对裙摆下的腿和身后的手。

[RunningAttackChecks.cs.txt](RunningAttackChecks.cs.txt) 用伊蕾娜的正式贴图、步态代码及安装版本的原版图层，检查两个朝向的 13 个步态帧。除图中的两种动作，还检查双手施法和普通物品动作的绘制记录。新角色接入时替换为该角色的贴图、绘制入口与帧表，按其支持的持物姿势核对。[接入游戏时验移动攻击](跑步动画注意事项.md#6-接入游戏时验移动攻击)

## 普通角色脚底对齐预览

运行：`pwsh -File Tools/PlayerPosePreview/run.ps1`。输出位于 `.vissandbox/player-pose-preview`，隐藏 FNA 窗口运行后自动退出，不启动或修改真实游戏与存档。

`standing-comparison-4.00.png` 与 `standing-comparison-1.25.png` 从左到右为：向右修正前、向右修正后、向左修正前、向左修正后、翻书参考。为凸显鞋底被埋的问题，场景地面在人物之后覆盖绘制；这是一条平面参考线，不是完整的 Terraria 瓦片绘制顺序。

直接链接正式 `System/ElainaDrawAlignment.cs`、`ElainaNewBodyLayer` 与 `ElainaHatLayer`；腿部使用安装版本真正的 `PlayerDrawLayers.DrawPlayer_13_Leggings`，素材使用正式身体、腿部、头部、帽子和翻书 PNG。角色身份与炼金状态是轻量隔离夹具，头部使用原版装备帧基准合成，光照、完整角色渲染器和输入未模拟。白像素加载原版 MagicPixel.xnb，无正式贴图生成或修改。

2026-10-26：真实腿部 DrawData 和贴图 alpha 测量确认普通鞋底低于角色碰撞底面 4 像素，来自原版 56 像素装备帧保留的底部留白。新 ModPlayer 对普通正重力立绘的绘制位置与手持物位置统一上移 4 像素，保持真实人物位置不变；头像、死亡、坐姿、睡眠、坐骑、变身、炼金及倒重力不应用这项修正。左右方向在两种缩放下均测得修正后鞋底与地面齐平，已打开检查生成图片；特殊姿势偏移保护断言通过，完整模组编译通过。实际游戏中的走动、跳跃、持物与其他模组绘制叠加仍需重新加载后验证。

## 暂停与主界面外观缓存检查

同一脚本还运行 `AppearanceChecks.cs.txt`，直接链接正式 `ElainaAppearanceSystem`，调用安装版本真正的 `PlayerDrawSet.BoringSetup`、`HeadOnlySetup` 及头部/腿部绘制。光照固定为白色，宿主窗口与角色身份使用夹具，装备 ID 来自实际 `Item`；正式身体、帽子与原版星云 GlowMask 均加载真实资源。

`appearance-paused-4.00.png` / `appearance-paused-1.25.png` 的三列依次为巫师帽、仅星云头盔、星云整套；上排复现先生成原版状态再替换装备的旧流程，下排是提前设置伊蕾娜外观的新流程。预览真实复现了脸部/帽子上的紫色尖角及星云腿部发光残留，已打开两种缩放确认修正后的外观。

2026-10-26：642 项断言通过，包括正常游戏/暂停/主菜单、原版头像准备、全部 282 个头部装备槽、两个正式渲染入口的调用先后、非伊蕾娜直通、原装备与角色皮肤/袍装标记恢复、嵌套绘制与异常恢复，以及重复暂停/菜单绘制不推进帽子掉落计时。正式装备隐藏皮肤/手臂标记在 PostSetupContent 初始化，绘制阶段不再修改全局装备表；材质、着色、头发、发光和复合手臂状态由原版按当前临时外观一次性计算。装备物品槽、属性、染色和饰品不改动。暂停期间也禁止旧 DrawEffects 分支推进动作计数、触发物品/变身生成或播放睡眠声。

此预览没有运行真实游戏 UI、其他模组渲染器或多人客户端；更新需重新加载模组后验证实际暂停、角色选择界面、坐骑与整合环境。所有正式贴图仍为已有打包资源。

## 睡眠小地图头像回归

2026-10-27：同一脚本新增 `SleepPortraitChecks.cs.txt`，链接正式 `SleepLayer`，通过实际头部父子图层递归和 `ElainaAppearanceSystem.DrawHead` 验证头像。`sleep-portrait-4.00.png` 与 `sleep-portrait-1.25.png` 的两列分别为向右、向左；三行分别为旧头像问题复现、修正后的头像、保留的世界睡姿图层。第三行只检查睡姿图层，不模拟床或完整世界变换。

`AfterParent(Head)` 的子图层不会再经过头像入口的 `IsHeadLayer` 筛选，因此睡姿图层必须明确排除 `headOnlyRender`。睡眠还会把装备帧移到空白区域；头像钩子临时选用正常头部帧并在 finally 中恢复，避免头像消失或污染世界姿态。检查覆盖左右朝向、两种缩放、睡姿图层保留、非伊蕾娜直通、醒来隐藏及异常后的帧恢复。当前共 670 项断言通过，已查看两张本次 FNA 离线截图；纯编译通过，游戏内效果需构建并重新加载模组后确认。

## 更好的体验绘制兼容回归

2026-10-27：正式外观钩子迁移到 `LegacyPlayerRenderer.DrawPlayerInternal`，同时覆盖世界人物、选人预览与头像；睡眠帧修正只在 `headOnly` 时应用。`ImproveGame` 提前拦截 `DrawPlayerFull` 后，其编译后的原方法可能内联很短的 `DrawPlayer` 转发方法，绕过后来注册在转发方法上的外观钩子。原有 `sortAfter = I,ImproveGame` 保持不变，也无需更改对方模组或隐身配置。

`run.ps1` 默认从相邻的 `../ImproveGame/Content/Functions/MinorPatches.cs` 每次重新提取 `TranslucentInvisPotion` 类，保留其真实 `Load`、绘制钩子与 `DrawEffects`；只适配命名空间、类可见性及配置单例。可通过 `-ImproveGame <源码目录>` 指定另一份源码。生成的夹具只保存在不打包的 `.vissandbox/player-pose-preview`。

`ImproveGameChecks.cs.txt` 在安装版本的真实 `LegacyPlayerRenderer` 上注册实际 MonoMod 钩子。旧实现对照在本机输出 `world appearance BYPASSED (reported failure reproduced)`；迁移后共 919 项断言通过，包含两种相对加载顺序、无 ImproveGame、本地/其他玩家、普通/伊蕾娜角色、隐身开关与 0/0.5/1 透明度、菜单/头像/直接内部调用、状态恢复及卸载重载。此前的暂停发光、睡眠头像与脚底对齐检查仍运行。

已打开本次 `improvegame-compat-4.00.png`（左：正常；右：50% 隐身）、暂停装备与睡眠头像图片检查。结果日志为 `checks.log`。兼容图的入口经过真实世界绘制方法及对方钩子，最终绘制由终端钩子调用原版装备状态准备、头腿图层与正式伊蕾娜身体/帽子图层；没有启动完整游戏或真实多人客户端，其他玩家以 `whoAmI` 夹具覆盖。此离线检查不能代替游戏内最终复测。

源码编译：`dotnet msbuild 伊蕾娜.csproj -t:Compile -p:BuildProjectReferences=false -v:quiet -clp:ErrorsOnly`。本次未更改预制贴图，未打包或重新加载正在运行的游戏。

## 角色像素立绘参考

天童爱丽丝最终成品分为[立绘](最终成品/天童爱丽丝/立绘/)和[跑步](最终成品/天童爱丽丝/跑步/)。两处的 `图层/` 都可按文件名前缀从小到大叠合。跑步每层是一张 40×728 透明帧条，从上到下每 56 像素一帧，对应 07–19。

艾莉丝（无斗篷）的[向右站姿立绘](最终成品/艾莉丝（无斗篷）/立绘/)包含 40×56 透明 PNG、可编辑 ORA、十张同原点图层和分层图。[向右空手跑步](最终成品/艾莉丝（无斗篷）/跑步/)包含透明帧条、分层稿、逐帧 PNG 和 90 毫秒每帧的循环动图。两位角色的跑步重建命令分别见[天童爱丽丝审稿记录](跑步研究/爱丽丝五帧审稿/README.md)和[艾莉丝审稿记录](跑步研究/艾莉丝/README.md)。

### 伊蕾娜（泳装）跑步

向右空手跑步沿用泳装站姿的 16 层和装备图 07–19 的帧序。两条大腿从裙口往下逐渐收向膝弯。第 14 帧回摆腿在第 45–47 像素行依次为 6、5、4 格宽，裸足按原画落点着地。[第 14 帧腿形对照](跑步研究/伊蕾娜（泳装）/14_腿形对照.png)

第 07、09、12、13 帧的腿脚可按同一原点对照原画。图中从上到下依次为普通装原画、上一版裸腿、本版裸腿和泳装合成。[四帧腿脚对照](跑步研究/伊蕾娜（泳装）/腿脚逐帧核对.png)

罩衫的布褶先从腰侧起伏，再传到后方衣角。身体有 8 个不同姿势，衣摆按全部 13 个播放时隙连续绘制。[修改前后同步动图](跑步研究/伊蕾娜（泳装）/泳装跑步_前后对照.gif) · [新版循环动图](最终成品/伊蕾娜（泳装）/跑步/伊蕾娜_泳装跑步.gif) · [分层稿](最终成品/伊蕾娜（泳装）/跑步/伊蕾娜_泳装_07-19.ora)

从模组根目录重建美术成品，并用现有 FNA 帧条预览器检查两个朝向。

```powershell
python -X utf8 'Tools/PlayerPosePreview/跑步研究/伊蕾娜（泳装）/run.py'
pwsh -File 'Tools/PlayerPosePreview/跑步研究/桐间纱路/preview.ps1' -FrameStrip 'Tools/PlayerPosePreview/最终成品/伊蕾娜（泳装）/跑步/伊蕾娜_泳装_07-19.png' -OutputName 'swimsuit-run'
```

### 泳装接入游戏与换装修订

`伊蕾娜的泳装` 使用时装饰品栏，也支持开启显示的普通饰品栏。立绘、跑步和坐姿以 `最终成品/伊蕾娜（泳装）` 中的分层 PNG 为编辑源。修改后从模组根目录执行：

```powershell
python -X utf8 Tools/PlayerPosePreview/bake_swimsuit.py
pwsh -File Tools/PlayerPosePreview/run.ps1 -Swimsuit
```

烘焙器按遮挡顺序输出 `Items/Armors/Swimsuit/` 下的正式 PNG。`Pose.png` 的五列依次是后发衣摆与腿、远臂、躯干、近臂、肩带。第 0 行为站姿，第 5 行为空中姿势，第 6 行为坐姿，第 7–19 行对应原游戏步态。举杖时由 `Arms.png` 的装备帧接管对应手臂。`Head.png` 用于全身，`Portrait.png` 含头像单独需要的后发与发结，透明的 `Legs.png` 占用原版腿部装备层。`bake_swimsuit.py --check` 可逐像素比较正式资源与重新合成的画稿。

`-Swimsuit` 用正式贴图、tML 排好的角色图层和原步态代码绘制。结果在 `.vissandbox/swimsuit-game-preview/`。`swimsuit-steps.png` 首列站立，随后是 13 个步态，最后三列为飞行上升、普通下落和落地站立。上下两组朝向内依次是空手、单手施法、双手施法、普通物品动作和无使用动画的持物姿势。`swimsuit-seats.png` 展示扫帚和酒吧凳的左右坐姿，三行依次为空手、单手和双手施法。`-SwimsuitSeat` 仍用于单独查看坐姿美术图层。

泳装和纱路沿用常服 `Elaina2legs.png` 的空中腿位置。将各自第 8 行的双腿和腿饰向左移 3 像素、向上移 1 像素，与站姿的其他图层合成第 5 行。新角色需按自己的裙口和腿根校准。两套时装的 `*-steps.png` 都检查双向腿层来源、锚点和手臂归属。空手站跑逐像素对照全身定稿，空中逐像素对照平移后的脚部，落地再对照站姿。

### 桐间纱路测试时装

纱路与泳装共用 [KL 基础动作接口](../../../KL/Drawing/PlayerPoses/README.md)。纱路从[站姿](最终成品/桐间纱路/立绘/)、[跑步](最终成品/桐间纱路/跑步/)和[内八坐姿](最终成品/桐间纱路/坐姿动作/内八/)读取原画。坐姿的两只空闲手取膝前的画稿，施法时分侧换成自己的泡袖和腕饰。正重力时人物坐高向下校准 2 像素，坐裙下沿贴合扫帚和凳面。

```powershell
python -X utf8 Tools/PlayerPosePreview/bake_syaro.py
pwsh -File Tools/PlayerPosePreview/run.ps1 -Syaro
```

`syaro-steps.png` 和 `syaro-seats.png` 位于 `.vissandbox/syaro-game-preview/`。脚本对照两侧的 13 帧步态与内八坐姿，并读取实际复合臂的中心、旋转和装备绘制位置。另用不同的前后手偏移验证分侧覆写。装备时装的实机查看方式与泳装相同，织布机用 10 个丝绸制作。
