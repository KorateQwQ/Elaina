# 桐间纱路 · Fleur de Lapin 制服

40 × 56、向右空手站姿（00 帧）。这是独立立绘素材，未替换游戏资源，也不含跑步或持物帧。

- [透明 PNG](桐间纱路.png) · [可编辑 OpenRaster](桐间纱路.ora) · [分层审稿图](桐间纱路分层图.png) · [逐层 PNG](图层/)
- 站姿对照伊蕾娜无帽原帧和 Saber 画师空手合成稿：保留鞋底线、腿向和自然下垂的手。脸部沿用近眼宽、远眼窄的朝向关系，并保留下巴下的暖色投影；制服造型取自[动画系列官网的纱路全身图](https://gochiusa.com/chara/syaro.html)。
- 金色齐刘海、卷梢和垂耳头饰优先保证原尺寸能辨认；白围裙与深色荷叶边裙分开，胸前领结、双排扣马甲与两条垂耳也可独立调整。逐层图按编号从小到大叠合，全部保留同一原点。官方全身图只出现在审稿板，不进透明成图和 ORA。

## 重建与验证

在此目录运行（Python 3.10+、Pillow，审稿板默认使用 Windows 微软雅黑）：

```powershell
$ref = Join-Path $env:TEMP 'syaro_body.png'
Invoke-WebRequest 'https://gochiusa.com/core_sys/images/main/cont/chara/syaro_body.png' -OutFile $ref
python -B build.py --reference $ref --out "$env:TEMP/sharo-review"
```

`pixels.py` 记录逐格图案和调色板；修改后先导出到临时目录审阅。脚本核对独立 PNG 和 ORA 的图层名称、顺序、尺寸、原点与 RGBA，并分别重组两套图层，与平铺 PNG 逐像素比较。审稿板包含官方原设、6× 最近邻成图、1× 原尺寸、同脚底线及同原点面部的对照。
