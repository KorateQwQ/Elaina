// 原画分区与姿势。采样坐标与投影坐标的单位均为原图像素。
export const W=896,H=1152;
const clamp=(x,l=0,r=1)=>x<l?l:x>r?r:x;
const mix=(a,b,k)=>a+k*(b-a);
const smooth=t=>t<=0?0:t>=1?1:t*t*(3-2*t);
const rad=Math.PI/180;
// 起势、中间、落定三套截面。按腰线、上缘、转折、接触点、腿根、膝侧和前景登记。
// 横向数值为中轴到轮廓的投影距离。屏幕边缘之外也保留关节宽度。
const poses=[
  {xc:455, y:[371,430,506,567,628,703,827,925,1015,1151], r:[171,248,325,355,372,392,427,452,456,456]},
  {xc:447, y:[536,610,753,805,850,897,943,963,1015,1151], r:[170,288,417,454,468,484,470,458,456,456]},
  {xc:450, y:[589,669,831,909,930,948,960,983,1015,1151], r:[166,308,380,361,349,336,320,276,456,456]},
];
export function registration(pose) {
  const {p,spread,squash}=pose;
  const i=p<1?0:1, a=poses[i], b=poses[i+1], t=p-i;
  const lower=p<.485?0:p<1.57?1:2;
  const upper=p<.20?0:p>=1.57?2:1;
  const y=a.y.map((v,k)=>mix(v,b.y[k],t)+squash*[1.23,1.12,1,.84,.67,.48,.34,.16,0,0][k]);
  const r=a.r.map((v,k)=>{
    // 以膝为支点转动大腿。腿根靠近画面时先向外打开，落下后接触面变宽。
    const z=[0,18,46,61,55,40,15,0,0,0][k]*Math.sin(t*Math.PI);
    const projection=1250/(1250-z);
    return mix(v,b.r[k],t)*projection + spread*[.22,.63,1,.98,.87,.61,.37,.1,0,0][k];
  });
  for(let j=1;j<y.length;j++) if(y[j]-y[j-1]<5)throw Error('截面相交');
  return {lower,upper,xc:mix(a.xc,b.xc,t),y,r};
}

// 把透明区中独立的震动线与装饰取出。接在原画轮廓上的手绘线保留在对应曝光里。
export function separate(data,key) {
  const base=Buffer.from(data),fx=[];
  if(key===0)return {base,fx};
  const seen=new Uint8Array(W*H),todo=new Int32Array(W*H);
  for(let at=0;at<W*H;at++){
    if(seen[at]||data[4*at+3]<52)continue;
    let n=1,left=W,right=0,top=H,bottom=0;
    todo[0]=at;seen[at]=1;
    for(let k=0;k<n;k++){
      const j=todo[k],x=j%W,y=(j/W)|0;
      left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);
      for(let v=Math.max(0,y-1);v<=Math.min(H-1,y+1);v++){
        for(let u=Math.max(0,x-1);u<=Math.min(W-1,x+1);u++){
          const m=v*W+u;
          if(!seen[m]&&data[m*4+3]>=52){seen[m]=1;todo[n++]=m;}
        }
      }
    }
    if(n>W*H*.25 || top>903 || (top>350 && left>320 && right<580) || n<6)continue;
    // 边缘的低覆盖率像素要跟着线条一起动，不能靠极淡的相接处把线连到主轮廓。
    const core=n;
    for(let k=0;k<core;k++){
      const j=todo[k],x=j%W,y=j/W|0;
      for(let v=Math.max(0,y-2);v<=Math.min(H-1,y+2);v++)for(let u=Math.max(0,x-2);u<=Math.min(W-1,x+2);u++){
        const m=v*W+u;
        if(!seen[m]&&data[m*4+3]>0&&data[m*4+3]<52){seen[m]=1;todo[n++]=m;}
      }
    }
    const dots=todo.slice(0,n);
    for(const j of dots) base.fill(0,4*j,4*j+4);
    fx.push({dots,x:(left+right)/2,y:(top+bottom)/2});
  }
  return {base,fx};
}

function marks(out,plate,pose,rig){
  if(!pose.fx)return;
  for(const item of plate.fx){
    const high=item.y<245,sign=item.x<448?-1:1;
    const dx=Math.round((high?pose.headX:0)+pose.step*sign*(high?.53:.28));
    const dy=Math.round(high?pose.headY*.55-pose.step*.55:(rig.y[0]-poses[rig.lower].y[0])*.8-pose.step*.18);
    for(const j of item.dots){
      const x=(j%W)+dx,y=(j/W|0)+dy;
      if(x<0||x>=W||y<0||y>=H)continue;
      const i=j*4,k=(y*W+x)*4;
      if(out[k+3]!==0)continue;
      out[k]=plate.raw[i];out[k+1]=plate.raw[i+1];out[k+2]=plate.raw[i+2];out[k+3]=Math.round(plate.raw[i+3]*pose.fx);
    }
  }
}
// 原画第一档的遮挡边缘。当前倾身体逐渐展开，中间原画的上背从后方显露出来。
const rim=[ [0,470],[195,443],[240,402],[265,386],[280,378],[300,370],[328,361],[345,356],[368,352],[388,354],[409,360],[436,369],[462,375],[482,374],[510,367],[531,360],[553,355],[575,356],[598,365],[623,374],[645,382],[675,397],[708,425],[895,490] ];
function curve(pts,x){let k=0;while(k<pts.length-2&&x>pts[k+1][0])k++;const a=pts[k],b=pts[k+1];return mix(a[1],b[1],clamp((x-a[0])/(b[0]-a[0])));}
const edge=Float64Array.from({length:W},(_,x)=>curve(rim,x)-1.65);

// 按预乘透明度采样，保留细发丝与轮廓的半透明边缘。
function sample(src,out,j,u,v,shade){
  if(v<-.99||v>=H||u<-.99||u>=W)return;
  const x=clamp(Math.floor(u),0,W-2),y=clamp(Math.floor(v),0,H-2),i=4*(x+W*y);
  const f=clamp(u-x),g=clamp(v-y);
  const a=(1-g)*(1-f)*src[i+3],b=(1-g)*f*src[i+7],c=g*(1-f)*src[i+4*W+3],d=g*f*src[i+4*W+7],alpha=a+b+c+d;
  if(alpha<.5)return;
  const inv=shade/alpha;
  for(let k=0;k<3;k++){
    const m=i+k;
    out[j+k]=Math.min(255,Math.round((a*src[m]+b*src[m+4]+c*src[m+4*W]+d*src[m+4*W+4])*inv));
  }
  out[j+3]=Math.round(alpha);
}

export function render(plates,pose){
  if(pose.key!==undefined)return Buffer.from(plates[pose.key].raw);
  const out=Buffer.alloc(W*H*4), r=registration(pose), lo=poses[r.lower], hi=poses[r.upper];
  const low=plates[r.lower].base, top=plates[r.upper].base;
  const {headX,headY,hair,roll,tilt}=pose;
  const rot=tilt*rad,ca=Math.cos(rot),sa=Math.sin(rot),slope=Math.tan(roll*rad);
  const backY=[304,325,360][r.upper], start=backY+headY;
  const seam=r.y[0], upperEnd=hi.y[0];
  const clip=r.upper!==r.lower;
  const sleeve=(r.upper===0 ? .73 : 1);
  const topY=clip?Math.min(upperEnd-29,seam-headY+13):upperEnd;
  const coverEnd=[867,924,955][r.lower];
  const coverWidth=[75,82,80][r.lower];
  const sideScale=[1,.98,.97][r.lower];
  // 腰线压到肩后时自然遮挡后背，保持肩的体积。冲击后的回弹向两边传递。
  for(let y=0;y<H;y++){
    const neutral=1-smooth((y-805)/211);
    const hinge=smooth((y-467)/296)*(1-smooth((y-847)/201));
    const neck=smooth((y-start+52)/Math.max(57,seam-start+44));
    const free=1-neck;
    const topUpright=(topY-backY)/Math.max(32,seam-start);
    const small=clamp((y-start)/Math.max(1,seam-start));
    const hx=448+headX;
    const drift=hair*(.88*(1-smooth((y-38)/102))+.28*smooth((y-164)/126));
    const ty=y-190-headY;
    // 下半身的纹理截面随受力转动，两侧膝部和最底部的前景锁定。
    for(let x=0,j=y*W*4;x<W;x++,j+=4){
      const delta=x-r.xc;
      const rollY=slope*delta*neutral;
      const py=y-rollY;
      const torso=py<seam;
      const pos=(py-seam)+lo.y[0];
      const highCut=clip && r.lower===0 ? pos < edge[x] : torso;
      if(highCut){
        const px=x-hx;
        const curl=smooth((Math.abs(px)-55)/145)*smooth((y-156)/115)*free;
        const topMotion=hi===poses[0]?1:smooth(y/98);
        const U=(ca*px+sa*ty+448-x+drift+hair*curl*(px<0?.69:-.53))*free;
        const V=(-sa*px+(ca-1)*ty-headY)*topMotion;
        let u=x+U, v=y+V-(hair*curl)*sleeve;
        if(y>start-14){
          // 头层在肩点收住，转腰的位移在背部延续。分区交接保持单一轮廓。
          const t=smooth((y-start+14)/36);
          const back=backY+(y-start)*topUpright-rollY*small*topUpright;
          v=mix(v,back,t);u-=(r.xc-hi.xc)*neck;
        }
        if(clip&&r.lower===0) v=Math.min(upperEnd-32,v);
        if(!clip && y>seam-20){
          const t=smooth((py-seam+21)/21);
          const tu=lo.xc+delta*lo.r[0]/r.r[0];
          const tv=lo.y[0]+(py-seam)*(lo.y[1]-lo.y[0])/(r.y[1]-r.y[0]);
          u=mix(u,tu,t);v=mix(v,tv,t);
        }
        // 只在腰线后方加窄接触阴影，避免原图锚点发生颜色漂移。
        const gap=seam-py;
        const shade=clip && gap<55 && Math.abs(delta)<184?1-.055*smooth((52-gap)/45):1;
        sample(top,out,j,u,v,shade);
        continue;
      }
      let k=0;
      while(k<r.y.length-2 && py>r.y[k+1])k++;
      const t=(py-r.y[k])/(r.y[k+1]-r.y[k]);
      const sv=mix(lo.y[k],lo.y[k+1],t);
      const radial=mix(lo.r[k],lo.r[k+1],clamp(t))/mix(r.r[k],r.r[k+1],clamp(t));
      const ax=Math.abs(delta);
      const side=smooth((ax-54)/125);
      const sideRatio=1+(radial-1)*side*sideScale;
      const fixation=1-(1-neutral)*(.88+.12*smooth(ax/300));
      const toEdge=Math.min(x,895-x);
      let u=x+((lo.xc-r.xc)+delta*(sideRatio-1))*fixation;
      // 遮挡到画框外时，不拉伸最后一列；保留画幅内的原描线。
      if(u<0||u>895||toEdge<94){
        const amount=clamp(toEdge/94);
        if((x<448 && u<x)||(x>=448 && u>x))u=mix(x,u,amount);
      }
      const verticalFade=smooth((ax-110)/318)*hinge*.35;
      const v=mix(sv,y,verticalFade);
      const isCover= Math.abs(u-lo.xc)<coverWidth && sv>=lo.y[3]-1 && sv<coverEnd;
      // 复用原图已有的遮挡色块，保持硬边。
      if(isCover){
        const i=4*(Math.round(v)*W+Math.round(u));out[j]=low[i];out[j+1]=low[i+1];out[j+2]=low[i+2];out[j+3]=low[i+3];
      }else sample(low,out,j,u,v,1);
    }
  }
  marks(out,plates[r.lower],pose,r);
  return out;
}
