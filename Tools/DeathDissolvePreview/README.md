# 伊蕾娜 · 化蝶

用浏览器打开 [index.html](index.html) 即可离线播放。切换「高空」可看下坠途中消融。「重播」从死亡瞬间开始，拖动时间轴会暂停，暂停时切换场景保留同一帧。

平地和高空分别在第 38、153 帧触地。两个场景从死亡后第 120 帧（2 秒）开始消融，约 3.5 秒时身体消失。九只粉蝶从正在消融的像素处分批飞出，最后一只在约 6 秒时消散。浏览器预览的时序、粒子和飞行曲线在 [effect.js](effect.js) 中。

## 资源与重建

- [Capture.cs.txt](Capture.cs.txt) 在隐藏 FNA 窗口里调用 KL 的 `PlayerDeathPose.Start/Update/Draw`，使用 `Items/Armors/新版身体/Death.png`，以白光、平坦石面和默认碰撞箱导出常服无帽动作。`run.ps1` 生成 [assets.js](assets.js)，包含去重后的透明姿势、腰点轨迹和 `FireButterflyDrawing.BrowserPinkShape()` 的曲线、粉色色板与振翅参数。正常播放无需启动 FNA。
- 死亡蝶使用 B 燕尾和独立的粉色色板，复用[火龙卷的投影](../FireTornadoLookPreview/wings.js)，两条尾突随翅膀开合。Canvas 2D 使用渐变近似粉色半透明翼膜，光晕、飞行轨迹、镜头和身体消融由播放器绘制。正式实现见 [DeathDissolve.cs](../../System/DeathDissolve.cs) 和 [DeathDissolve.Wings.cs](../../System/DeathDissolve.Wings.cs)。正式绘制回归用 `pwsh -File Tools/PlayerPosePreview/run.ps1 -Dissolve`。
- [paint.py](paint.py) 用固定种子生成 [dusk.png](dusk.png) 和 [moss.png](moss.png)，分别为夜景远景和草地前景。[fragment.py](fragment.py) 可将同一播放器及依赖内联到指定的 HTML 片段中。

在模组根目录运行下列命令。`-Check` 只比对已保存的 `assets.js`，去掉该参数才会更新。绘制背景需要 Python 和 Pillow，浏览器检查使用可由 Node 解析的 Playwright 及本机 Chrome。

```powershell
python -B -X utf8 Tools/PlayerPosePreview/bake_death.py --check
pwsh -NoProfile -File Tools/DeathDissolvePreview/run.ps1 -Check
python -B -X utf8 Tools/DeathDissolvePreview/paint.py
node Tools/DeathDissolvePreview/check.cjs
```

检查在 `.vissandbox/death-dissolve-preview/` 导出代表帧与原生尺寸截图，逐帧核对首次粉光、上边界和末尾清场，并验证回拖、半速、暂停和布局。未覆盖其他衣装、帽子、联机、复活或实机光照。
