import {bound,mix,ramp} from '../../高清帧图_落定版/源文件/plates.mjs';

const count=53, ms=20;
// 在闭合时间轴上求三次 Hermite 曲线。首尾使用相邻周次的控制点计算切线。
// 每行的首项是帧号。各通道在极值处分开换向，跨圈不另插预备或收势帧。
function track(knots,velocities){
  const len=knots.length;
  const point=i=>knots[(i+len)%len];
  const frame=i=>point(i)[0]+count*Math.floor(i/len);
  const speed=(i,k)=>(point(i+1)[k]-point(i)[k])/(frame(i+1)-frame(i));
  function tangent(i,k){
    if(velocities)return velocities[(i+len)%len];
    const a=speed(i-1,k),b=speed(i,k);
    return a*b>0?2*a*b/(a+b):0;
  }
  return n=>{
    const next=knots.findIndex(p=>p[0]>n),right=next===-1?len:next,left=right-1;
    const span=frame(right)-frame(left),u=(n-frame(left))/span;
    return point(left).slice(1).map((a,index)=>{
      const k=index+1,b=point(right)[k];
      return mix(a,b,u*u*(3-2*u))+span*u*(1-u)*((1-u)*tangent(left,k)-u*tangent(right,k));
    });
  };
}

// 主动行程。下降 440 ms，回升 620 ms。底部压缩的同时减速，整个周期只有两次换向。
const pelvis=track([
  [1,70],[5,58],[10,30],[15,-8],[18,-36],[20,-53.5],
  [23,-64],[26,-55],[30,-34],[36,-4],[43,33],[49,61]
],[0,-4.7,-6.4,-8.8,-9.5,-7,0,4.9,5.3,5.05,5.5,3.3]);

// 肩、肘、膝、躯干侧摆。肩线低点在第 25 帧，两臂支点由原稿前景定位。
const torso=track([
  [2,-40,-16,-14,-3],[5,-37,-15,-12,-1],[9,-25,-10,-8,2],
  [13,-9,-4,-2,4],[17,11,4,6,3],[20,26,13,15,1],
  [23,49,24,23,-1],[25,58,28,25,-2],[28,46,23,20,-1],
  [31,33,17,15,1],[35,18,11,10,2],[40,0,3,3,1],
  [45,-16,-5,-4,-2],[50,-32,-13,-11,-4]
]);
// 头部横移、纵移、滚转、俯仰、发梢惯性。上行、下行分别走不同的弧。
const head=track([
  [1,-7,-10,-1.6,.04,4],[4,-3,-15,-1.15,.07,9],[7,1,-12,-.10,.20,10],
  [10,3,-3,1.25,.42,6],[14,.4,13,2.9,.85,-1],[17,-2.5,26,3.3,1,-7],
  [20,.4,37,2.65,.72,-12],[23,5.4,51,1.0,.39,-17],[24,6.9,58,.33,.30,-18],
  [27,9,73,-.86,.14,1],[30,7.7,65,-.45,.09,17],[32,5.5,54,.04,.07,15],
  [35,3,40,.35,.04,5],[38,1,29,.06,.03,-3],[43,-4.8,14,-.85,.02,-6],
  [48,-10,3,-1.92,.01,-3],[51,-9.4,-3,-1.86,.02,.6]
]);
// 弧度消减、压缩量、展宽量。回弹直接接回升，保留一格横向滞后。
const pads=track([
  [17,0,0,0],[18,.05,.25,.5],[19,.32,2.8,4],[20,.61,6.5,9],
  [21,.83,10.4,15],[22,.96,13,19.5],[23,1,14,22.5],[24,.98,13.6,24],
  [25,.86,12.2,21],[26,.67,9.3,15],[27,.43,6.1,8],[28,.24,3.5,3],
  [29,.09,1.3,.4],[30,.015,.18,-.6],[31,0,0,0]
]);
// 眼睑、嘴形、颊色。头部跟进时短暂闭眼，回升时逐渐放松。
const reaction=track([
  [3,0,-.19,.04],[8,.04,-.14,.05],[13,.14,.01,.12],[16,.29,.09,.23],
  [18,.47,.17,.34],[20,.74,.32,.51],[22,.96,.56,.70],[23,1,.71,.81],
  [26,1,1,1],[28,.88,.91,.97],[31,.56,.63,.81],[36,.33,.37,.59],
  [43,.17,.13,.34],[49,.06,-.05,.14]
]);
const keys=new Map([[1,'01_高位换向'],[10,'02_下沉'],[17,'03_低头'],[18,'04_接触前'],
  [19,'05_接触'],[23,'06_压实'],[24,'07_展宽'],[27,'08_回弹'],[30,'09_抬起'],
  [36,'10_回升'],[49,'11_接近高位'],[53,'12_接下轮']]);

export const poses=Array.from({length:count},(_,i)=>{
  const n=i+1;
  const [lift]=pelvis(n),[shoulder,elbow,knee,sway]=torso(n);
  const [dx,dy,angle,pitch,hair]=head(n),[blink,breath,warmth]=reaction(n);
  const [flat,compression,spread]=pads(n);
  return {n,ms,startMs:i*ms,key:keys.get(n),file:String(n).padStart(2,'0')+'.png',
    lift,shoulder,elbow,knee,sway,dx,dy,angle,pitch,hair,center:425+dx,eyeY:296+dy,
    blink,breath,warmth,flat,compression,spread,press:bound((-lift-27)/29),
    contactTint:ramp(27,43,-lift)};
});
