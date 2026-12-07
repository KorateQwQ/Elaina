using Microsoft.Xna.Framework;

namespace 伊蕾娜;

public partial class ElainaModplayer
{
    private int drawsSinceStep;
    private int lastStepY;

    public void 判定动作状态()
    {
        if (!Elaina || Player.dead || Player.legFrame.Y < 7 * 56) return;

        drawsSinceStep++;
        if (Player.legFrame.Y == lastStepY) return;

        int stepInterval = (int)MathHelper.Lerp(10, 2, global::System.Math.Abs(Player.velocity.X) / 7);
        if (lastStepY == 0 || drawsSinceStep >= stepInterval)
        {
            drawsSinceStep = 0;
            lastStepY = Player.legFrame.Y;
            return;
        }

        Player.legFrame.Y = PreviousStep(Player.legFrame.Y);
        if (Player.bodyFrame.Y >= 7 * 56)
            Player.bodyFrame.Y = PreviousStep(Player.bodyFrame.Y);
    }

    private static int PreviousStep(int y) => y == 7 * 56 ? 19 * 56 : y - 56;
}
