import {W,H,source,eyeShift,ease,mix} from './pose.mjs';

// 在线性覆盖率上做预乘采样，透明区的隐藏色不会渗入轮廓。
export function pixel(dst,j,src,u,v) {
  if(u<0||u>W-1||v<0||v>H-1)return;
  const x=Math.min(W-2,u|0),y=Math.min(H-2,v|0),i=(x+y*W)*4;
  const f=u-x,g=v-y;
  const a=(1-f)*(1-g)*src[i+3],b=f*(1-g)*src[i+7];
  const c=(1-f)*g*src[i+W*4+3],d=f*g*src[i+W*4+7];
  const weight=a+b+c+d;
  if(weight<.5)return;
  for(let k=0;k<3;k++){
    const h=i+k;
    dst[j+k]=Math.round((a*src[h]+b*src[h+4]+c*src[h+W*4]+d*src[h+W*4+4])/weight);
  }
  dst[j+3]=Math.round(weight);
}

// 原画 01 和 02 的呆毛被画框裁掉，沿原有弧度将相邻画稿的可见弧段接上去。
// 取样时按根部曲率对应两支的轮廓，先补齐缺失的区域再随头部运动裁出画面。
function uncropped(out,j,plates,id,u,v) {
  if(id===0) {
    if(v<-70) {uncropped(out,j,plates,1,u-11,v+70);return;}
    const s=ease(-70,0,v),x=u<218?mix(u-11,82+(u-116)*1.48,s):mix(u-11,235+(u-279)*.96,s);
    pixel(out,j,plates[1],x,v+70);
  } else if(id===1) {
    const t=ease(-75,0,v);
    const x=u<210?mix(u+54,129+(u-80)*.85,t):mix(u+54,297+(u-253)*.97,t);
    pixel(out,j,plates[2],x,v+75);
  }
}

// 大部分前景在画框底部。在两侧分别测量它和透明背景相交的边缘。
const bank=[
  [[0,939],[54,965],[104,982],[160,1006],[202,1021],[670,1016],[730,990],[781,961],[836,934],[895,900]],
  [[0,922],[54,917],[104,922],[148,959],[202,985],[670,992],[730,939],[781,931],[836,915],[895,919]],
  [[0,845],[54,885],[104,906],[160,946],[202,967],[670,944],[730,897],[781,860],[836,824],[895,774]],
];
function boundary(pts,x){
  let i=0;while(i<pts.length-2&&x>pts[i+1][0])i++;
  const [l,t]=pts[i],[r,b]=pts[i+1];return mix(t,b,(x-l)/(r-l));
}
const contour=bank.map(pts=>Float32Array.from({length:W},(_,x)=>boundary(pts,x)));

// 以眼睛之间的点为旋转支点，转角在下颌收住。发冠和两鬓单独跟随，
// 投影到画面两侧的肩线与手臂沿自己的纵轴运动。下缘轮廓锁在前景上。
export function project(plates,id,q,reg) {
  const {rows,axis,eye,a,b,t,chin,near}=reg;
  const src=plates[id],orig=source[id],out=Buffer.alloc(W*H*4);
  const rot=q.tilt*Math.PI/180,cs=Math.cos(rot),sn=Math.sin(rot);
  const rowA=new Float64Array(13),rowB=new Float64Array(13);
  const refEye=orig[15].y;
  // 同一眼线截面内，左上睑的墨迹重心在三张原稿中分别约为 -4、-7、+1。
  // 把差额分配给两边稿件，换稿时维持瞳孔与上睑的相对位置。
  const lid=[-4,-7,1];
  const arc=mix(lid[a],lid[b],t)-lid[id];
  const aperture=a===1?(id===1?t:-(1-t)):0;
  const brow=rows[5].y;
  const far=new Float64Array(W);
  for(let x=0;x<W;x++)far[x]=mix(contour[a][x],contour[b][x],t)+q.base;
  for(let y=0;y<H;y++) {
    const below=ease(eye+46,chin,y),free=1-below;
    const long= ease(eye-178,eye+50,y)*(1-ease(eye+65,eye+252,y));
    const arm=ease(eye+27,eye+184,y)*(1-ease(near,1151,y));
    const crown=1-ease(brow+52,eye-160,y);
    const height=y-eye;
    const lidZone=ease(-81,-24,height)*(1-ease(21,78,height));
    const close=ease(0,34,height)*(1-ease(34,88,height));
    const lose=ease(eye+31,chin+38,y);
    let line=0;
    while(line<rows.length-2&&rows[line+1].y<y) line++;
    const y0=rows[line].y,y1=rows[line+1].y;
    const factor=(y-y0)/(y1-y0);
    const v0=mix(orig[line].y,orig[line+1].y,factor);
    for(let i=0;i<13;i++) {
      rowA[i]=mix(rows[line].x[i],rows[line+1].x[i],factor);
      rowB[i]=mix(orig[line].x[i],orig[line+1].x[i],factor);
    }
    for(let x=0,j=y*W*4;x<W;x++,j+=4) {
      const d=x-axis,side=Math.abs(d),direction=d<0?-1:1;
      const edges=ease(0,92,Math.min(x,W-1-x));
      const curl=ease(164,293,side)*long;
      const swing=q.locks*curl*(direction<0?.86:1.09);
      const dx=((cs-1)*d+sn*(y-eye))*free-swing*direction*.55+q.shoulder*arm*direction*.2;
      const dy=((cs-1)*(y-eye)-sn*d)*free-swing-q.tuft*.35*crown*(1-ease(130,355,x))
        -q.shoulder*ease(135,263,side)*arm;
      // 透视改变时，同一截面的两眼高度也会变化。
      const eyes=y>eye-160&&y<eye+130&&x>358&&x<717;
      const bias=eyes?mix(eyeShift(a,x,y,eye),eyeShift(b,x,y,eye),t):0;
      const eyelid=ease(-205,-160,d)*(1-ease(-54,-20,d));
      const correction=eyelid*(arc*lidZone-aperture*10*close);
      const px=x+dx*edges,py=y+dy-bias-correction;
      let k=line;
      while(k>0&&py<rows[k].y)k--;
      while(k<rows.length-2&&py>rows[k+1].y)k++;
      let u,v;
      if(Math.abs(py-y)<.003) {
        let n=0;while(n<11&&px>rowA[n+1])n++;
        u=mix(rowB[n],rowB[n+1],(px-rowA[n])/(rowA[n+1]-rowA[n]));
        v=v0;
      } else {
        const low=rows[k],high=rows[k+1],sa=orig[k],sb=orig[k+1];
        const f=(py-low.y)/(high.y-low.y);
        let n=0,x0=0,x1=mix(low.x[1],high.x[1],f);
        while(n<11&&px>x1){n++;x0=x1;x1=mix(low.x[n+1],high.x[n+1],f);}
        const ratio=(px-x0)/(x1-x0);
        u=mix(mix(sa.x[n],sa.x[n+1],ratio),mix(sb.x[n],sb.x[n+1],ratio),f);
        v=mix(sa.y,sb.y,f);
      }
      if(eyes)v+=eyeShift(id,u,v,refEye);
      // 当手与前景交叠时按可见边缘移动，画框底部保持原有尺度。
      const edge=ease(235,352,Math.abs(x-448))*lose*ease(far[x]-96,far[x]-5,y);
      if(edge>0) {
        const z=contour[id][x];
        const frontV=y<far[x]?z+y-far[x]:mix(z,H-1,(y-far[x])/(H-1-far[x]));
        u=mix(u,x,edge);v=mix(v,frontV,edge);
      }
      if(!Number.isFinite(u+v))throw Error('投影坐标无效');
      if(v<0) {uncropped(out,j,plates,id,u,v);continue;}
      if(v>H-1||u<-.001||u>W-.999)throw Error('原稿采样越界 '+[id,x,y,u,v]);
      u=Math.max(0,Math.min(W-1,u));
      if(Math.abs(x-449)<102&&y>=chin-12&&y<=near+5) {
        out.writeUInt32LE(src.readUInt32LE(4*(Math.round(v)*W+Math.round(u))),j);
      }else pixel(out,j,src,u,v);
    }
  }
  return out;
}
