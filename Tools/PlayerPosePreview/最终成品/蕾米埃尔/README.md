# 蕾米埃尔 · 白衣站姿

[透明立绘](立绘/蕾米埃尔.png) · [可编辑 ORA](立绘/蕾米埃尔.ora) · [全身参考与分层图](立绘/蕾米埃尔分层图.png)

画布为 80 × 56 px。人物沿用项目向右普通站姿的 40 × 56 基准帧，原点在扩展画布的 `(20, 0)`，脚底位于 `y = 55`。银灰翼装和腰后羽翼可分别开关。独立 PNG 共用同一原点，按 `01` 至 `10` 由后往前叠合。

姿态根据官方代理人档案和白衣全身立绘改绘为空手落地站姿。[《绝区零》官方代理人档案](https://www.hoyolab.com/article/45530757) · [ZZZLore 社区图鉴收录的游戏立绘](https://www.zzzlore.com/agents/remielle/gallery) · [制作使用的全身参考](制作/白衣全身参考.webp)

从模组源码根目录运行以下命令可重建并校验立绘。像素画稿位于 `制作/art.py`。

```powershell
python -B "Tools/PlayerPosePreview/最终成品/蕾米埃尔/制作/build.py"
```
