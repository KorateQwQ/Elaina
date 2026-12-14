// 所有落点都以画面方向计，帧号从 01 开始。时间单位为 10 ms。
// 停顿期间仍有呼吸、眼睑、手腕和发梢动作。男方侧头偏移量单独控制。
//  时长  男髋    芙髋    抬膝      脚踝差  芙肩   芙头   眼  歪头 男头  卷梢    垂手 受力
const poses = [
//       X Y     X Y     X Y      y    X  Y    X  Y   闭  左  X   左  右  dx dy
  [9,   0,0,    0,0,   24,30,    2,   0, 0,   0, 0,   1,1, 0,   0, 0,   0, 0,  0],
  [9,   0,0,    0,0,   24,30,    2,   0,-1,   0,-1,   1,1, 0,   0, 0,   0, 0,  0],
  [4,   2,0,   -1,0,   24,30,    1,   0, 0,   0,-1,   1,1, 0,   0, 0,   0,-1,  0],
  [4,   5,1,   -3,1,   23,29,   -1,  -1, 0,   0,-1,   1,0, 1,  -1, 0,   1,-1,  2],
  [5,   5,1,   -3,1,   23,29,   -1,  -1, 1,   0, 0,   2,0, 2,  -1, 1,   1,-1,  2],
  [5,   5,1,   -3,1,   23,29,   -1,  -1, 2,  -1, 2,   2,0, 2,  -1, 2,   1, 0,  2],
  [6,   4,1,   -3,1,   23,30,    0,  -1, 1,  -1, 2,   2,0, 2,   0, 2,   1, 1,  1],
  [6,   5,1,   -3,1,   23,29,    0,  -1, 1,  -1, 1,   2,0, 2,   1, 1,   0, 1,  1],
  [9,   5,1,   -3,1,   23,29,   -1,  -1, 1,   0, 1,   1,0, 2,   1, 0,   0, 0,  1],
  [5,   4,1,   -2,1,   23,29,    0,  -1, 1,   0, 1,   1,0, 2,   0,-1,   0, 0,  0],
  [5,   3,1,   -2,1,   24,30,    0,  -1, 1,   0, 1,   0,0, 2,   0,-1,   0, 0,  0],
  [6,   3,0,   -1,0,   24,30,    1,  -1, 0,   0, 1,   0,0, 1,  -1, 0,   0, 1,  0],
  [6,   2,0,   -1,0,   24,30,    1,   0, 0,   0, 0,   0,0, 1,  -1, 0,  -1, 1,  0],
  [7,   1,0,   -1,0,   24,30,    1,   0, 0,   0, 0,   0,1, 1,   0, 1,  -1, 0,  0],
  [7,   1,0,    0,0,   24,30,    2,   0, 0,   0, 0,   0,1, 0,   1, 1,   0, 0,  0],
  [7,   0,0,    0,0,   24,30,    2,   0, 0,   0, 0,   1,1, 0,   1, 0,   0, 0,  0]
];
export const count = poses.length;
export const hit = 3;
export const delays = poses.map(p => p[0]);
export function pose(n) {
    const i = ((n % count) + count) % count;
    const [tick,mx,my,fx,fy,kx,ky,ankle,dx,dy,hx,hy,lid,tilt,md,left,right,handX,handY,press] = poses[i];
    const pre = poses[(i + count - 1) % count];
    const maleShoulder = Math.round(mx * .44);
    const bend = Math.round(mx * .55);
    const chestX = 36 + dx, chestY = 25 + dy;
    const hipX = 34 + fx, hipY = 38 + fy;
    return {i,delayMs:tick*10,kx,ky,ankle,ankleX:kx-8,ankleY:ky+ankle,press,lid,tilt,left,right,hipX,hipY,chestX,chestY,
        headX:36+hx, headY:hy, lagY:pre[11], spring:Math.sign(pre[11]-hy),
        wristX:44+handX, wristY:38+dy+handY, kneeX:37+(fx<-1?1:0),
        mx,my,bend,maleShoulder, maleY:(i===1?-1:my), maleHead:md, maleNod:pre[2],
        rootX:22+mx, rootY:39+my, rimX:hipX-2, rimY:hipY+1, splash:i-hit,
        elbowX:15+Math.round(.4*maleShoulder), elbowY:ky+3+Math.round(ankle*.5),
        chin:23+hy, footX:36,footY:55};
}
