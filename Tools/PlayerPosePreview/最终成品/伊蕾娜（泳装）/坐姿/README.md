# 伊蕾娜泳装坐姿

[11 个坐姿部件](图层/) · [绘制顺序](绘制顺序.txt) · [可编辑 ORA](伊蕾娜_泳装_坐姿身体.ora) · [身体合成参考](伊蕾娜_泳装_坐姿身体.png) · [扫帚与酒吧凳预览](扫帚与酒吧凳.png)

每个部件保留 40×56 透明画布，坐骨接触点在 `(19, 44)` 的像素上缘。按清单从后往前绘制，先叠后发、发结、罩衫后摆、双腿和腿饰，再画通用远臂。躯干、裙边、上衣、衣襟与肩带遮住远肩。最后由头部帧和通用近臂完成脸、前发和前手。

改动 `图层/` 中的部件后，从模组根目录运行 `pwsh -File Tools/PlayerPosePreview/run.ps1 -SwimsuitSeat` 即可查看。FNA 宿主逐张加载这些 PNG，用 `Mount.Draw` 绘制模组扫帚，用原版 `BarStool` 的物块帧和 `GetSittingTargetInfo` 定位凳子。手掌与袖口复用泳装站姿，按 `Elaina2body` 的通用臂帧选帧和旋转。对照图覆盖两种朝向的空手、单手与双手施法。

保留手改部件并同步合成参考和 ORA，运行 `python -X utf8 'Tools/PlayerPosePreview/最终成品/伊蕾娜（泳装）/制作/坐姿/build.py' --from-layers`。省略 `--from-layers` 会从像素画稿重建部件。
