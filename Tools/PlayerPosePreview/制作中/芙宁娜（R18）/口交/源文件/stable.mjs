import {createRequire} from 'node:module';
import {W,H,ease,mix,eyeShift,source} from './pose.mjs';
import {pad,raw} from './layers.mjs';
import {pixel} from './projection.mjs';
const sharp=createRequire(import.meta.url)('sharp');
const byte=n=>Math.max(0,Math.min(255,Math.round(n)));
const foregroundLift=72;
const tint=[.105,.184,.154];

// 近景在所有曝光使用完全相同的屏幕坐标。保留原指尖轮廓和腹部笔触，
// 在手腕以上调整透视，画框下方只用首稿已有底色。
export function camera(back) {
  const out=Buffer.alloc(back.length);
  for(let y=555;y<H;y++) {
    const shift=y<980?ease(704,897,y):(H-1-y)/(H-1-980);
    const v=y+foregroundLift*shift;
    for(let x=0,j=4*y*W;x<W;x++,j+=4) {
      pixel(out,j,back,x,v);
      // 抠图稿内的个别半透明点在深色底上会透出，限定在躯干内部补足覆盖率。
      if(y>704&&x>=270&&x<602&&out[j+3])out[j+3]=254;
    }
  }
  return out;
}

export function framing(q,r) {
  const phase=(r.eye-q.head-source[0][15].y)/(source[2][15].y-source[0][15].y);
  const eye=Math.round(r.eye)+Math.round(78*phase);
  const axis=Math.round(mix(437+q.x,r.axis,.53));
  const chin=r.chin+88*phase;
  const top=r.rows[5].y+42*phase;
  return {axis,eye,chin,top,phase,near:source[0][27].y-foregroundLift};
}

function headLayer(head,q,r,view) {
  const {axis,eye,chin,top,phase}=view;
  const out=Buffer.alloc(W*H*4);
  const roll=q.tilt*Math.PI/180;
  const bottom=chin-eye,stretch=(eye-top)/491;
  const lean=phase*7;
  for(let y=0;y<Math.min(H,chin+136);y++) {
    const h=y-eye;
    const crown=1-ease(top,eye-170,y);
    const lower=ease(26,bottom,h);
    const turn=1-ease(0,bottom,h);
    const center=mix(axis,435,lower)+lean*crown;
    for(let x=0,j=y*W*4;x<W;x++,j+=4) {
      const dx=x-center,d=Math.abs(dx);
      const side=ease(116,238,d),curl=side*ease(-158,80,h);
      const u=437+(dx+roll*h*turn)/(1+.01*phase)+
        q.locks*curl*(dx<0?.41:-.49)-q.tuft*crown*(1-ease(180,372,x));
      const lift=mix(eyeShift(r.a,x,y,eye),eyeShift(r.b,x,y,eye),r.t)-eyeShift(0,u,511+h,511);
      const local=h-dx*roll*turn-lift-q.tuft*.74*crown*(1-ease(178,355,x))-
        curl*(q.locks*(dx<0?.82:1.06)-phase*8);
      const upper=local<0?local/stretch:local;
      const v=511+mix(upper,local*188/bottom,ease(-15,74,local));
      // 续画的发旋保持原尺寸，弯曲从发根消退到发尖。
      const vy=v<0?v*stretch:v;
      if(vy+pad<0||vy>=799)continue;
      pixel(out,j,head,u,vy+pad);
    }
  }
  return out;
}

// 双眼取自同一张原动画曝光，保留原分辨率和整数坐标。只在框外的肤色与
// 发色上收边，不把两套虹膜、眼线或反光叠在一起。
function expression(out,original,r,view) {
  const cx=Math.round(r.axis),cy=Math.round(r.eye);
  const down=r.a===1&&r.t>=.67;
  const middle=!down&&r.a+r.t>=.56;
  for(let dy=-166;dy<=109;dy++)for(let dx=-218;dx<=199;dx++) {
    const left=dx<0;
    const outer=ease(-215,-190,dx),corner=ease(-10,21,dy);
    const fx=left?mix(outer,ease(-179,-158,dx),corner)*(1-ease(-33,-15,dx)):
      ease(42,57,dx)*(1-ease(157,177,dx));
    const brow=down?-166:middle?-84:-80;
    const top=left?brow+ease(-158,-201,dx)*21:mix(-48,-25,ease(50,135,dx));
    const bottom=left?(middle?82:68):mix(48,down?56:74,ease(64,92,dx));
    const fy=ease(top,top+(down&&left?35:11),dy)*(1-ease(bottom,bottom+13,dy));
    // 蒙版上沿落在同一束刘海内，去掉后稿透过来的第二条发梢。
    const w=fx*fy*(left?1:1-ease(139,158,dx)*(1-ease(-12,0,dy)));
    if(!w)continue;
    const from=4*((cy+dy)*W+cx+dx),to=4*((view.eye+dy)*W+view.axis+dx);
    if(w===1)out.writeUInt32LE(original.readUInt32LE(from),to);
    else for(let k=0;k<3;k++)out[to+k]=byte(mix(out[to+k],original[from+k],w));
  }
}

export async function stabilize(layers,original,q,r) {
  const view=framing(q,r);
  const head=headLayer(layers.head,q,r,view);
  const {axis,eye,chin,phase}=view;
  const shadow=await sharp(head,{raw}).extractChannel(3).blur(6).raw().toBuffer();
  const image=Buffer.from(layers.base);
  for(let y=0;y<Math.min(H,chin+135);y++) {
    const shoulder=(q.shoulder*.58+phase*12)*ease(538,702,y)*(1-ease(738,904,y));
    for(let x=0,i=y*W;x<W;x++,i++) {
      const j=4*i,d=Math.abs(x-axis);
      const shift=shoulder*ease(112,213,d)*(1-ease(266,345,d));
      if(shift)pixel(image,j,layers.base,x,y-shift);
      const a=head[j+3]/255,b=image[j+3]/255;
      if(!b){image.writeUInt32LE(head.readUInt32LE(j),j);continue;}
      const alpha=a+(1-a)*b;
      const shade=y>eye-90&&x>11?shadow[i-16*W-11]/255*(1-ease(922,996,y))*(1-ease(360,398,d)):0;
      for(let k=0;k<3;k++) {
        const below=image[j+k]*(1-shade*tint[k]);
        image[j+k]=byte((head[j+k]*a+below*b*(1-a))/alpha);
      }
      image[j+3]=byte(alpha*255);
    }
  }
  expression(image,original,r,view);
  return {image,view};
}
