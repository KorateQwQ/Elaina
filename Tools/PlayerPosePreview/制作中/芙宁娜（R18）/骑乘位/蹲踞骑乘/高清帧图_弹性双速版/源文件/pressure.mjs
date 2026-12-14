import {W,mix,ramp} from '../../高清帧图_落定版/源文件/plates.mjs';

// 以画稿 A 的两条弧为基准。压缩峰值在 16，横向展宽滞后一格，随后小幅回摆。
// 每格依次为消去的弧度比例、最低处上收量、向两边排开的量（后两项以 px 计）。
const impact=[
  [.82, 8,13], [1,14,22], [.96,13,24], [.72,10,17], [.43,7,6],
  [.27,5,-1], [.36,5,2], [.58,6,9], [.73,6.5,14], [.71,7,13],
  [.64,7,10], [.62,7,9], [.54,6,7], [.36,4,4], [.13,1.5,1]
];

// C 的底边也有一笔描线。A 压平后这笔会露出来，沿 B 的可见前景色过渡，
// 只让 A 保留一条接触线。两端收进手臂，中央和腕部不参与调整。
function contactPlate({front,nearTop},out,strength){
  for(let x=183;x<736;x++){
    const d=Math.abs(x-460),weight=strength*ramp(107,154,d)*ramp(275,242,d);
    if(!weight)continue;
    const start=Math.round(nearTop[x]);
    const rgb=[0,0,0];let count=0;
    for(let dx=-3;dx<=3;dx++)for(let dy=6;dy<=12;dy++){
      const j=4*((Math.round(nearTop[x+dx])+dy)*W+x+dx);
      if(front[j+3]<250||front[j+1]<104)continue;
      for(let k=0;k<3;k++)rgb[k]+=front[j+k];
      count++;
    }
    if(!count)throw Error('前景色取样失败 '+x);
    for(let y=start-29;y<Math.min(start+18,1112);y++){
      const j=4*(y*W+x);
      const t=weight*ramp(start-29,start-22,y)*ramp(1112,1107,y);
      const keep=ramp(start+3,start+11,y)*ramp(240,255,front[j+3]);
      for(let k=0;k<3;k++)out[j+k]=Math.round(mix(out[j+k],mix(rgb[k]/count,front[j+k],keep),t));
    }
  }
}

export function pressure(plates,q,out){
  const load=impact[q.n-15];
  if(!load)return;
  [q.flat,q.compression,q.spread]=load;
  return deformContact(plates,q,out,1);
}

export function deformContact(plates,{flat,compression,spread},out,strength){
  contactPlate(plates,out,strength);
  // 去掉逐列寻线产生的细小抖动，只抵消大弧度，原笔触和阴影留在同一张画稿上。
  const rim=plates.hem.map((_,x,hem)=>{
    let sum=0;
    for(let dx=-8;dx<=8;dx++)sum+=hem[Math.max(0,Math.min(hem.length-1,x+dx))]*(9-Math.abs(dx));
    return sum/81;
  });
  return (x,coreX,coreY,armDist)=>{
    const d=Math.abs(x-460);
    const free=ramp(60,187,d)*ramp(4,80,armDist);
    if(!free)return [coreX,coreY];
    const swell=free*ramp(800,933,coreY);
    const u=coreX-Math.sign(x-460)*spread*swell*(1-.37*ramp(962,1032,coreY));
    const i=Math.floor(u),edge=rim[i]+(rim[i+1]-rim[i])*(u-i);
    const contact=ramp(916,1014,coreY);
    const pad=ramp(60,97,d)*ramp(9,72,armDist);
    const local=x<460?x-307:x-612;
    // 轮廓向前景贴平，外端留一点曲率。上沿仍会继续下沉几像素。
    const press=pad*(compression+flat*(edge-1043+.00046*local*local));
    const v=coreY+contact*press-(1-contact)*.34*spread*swell;
    return [u,v];
  };
}
