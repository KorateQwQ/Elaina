import {createRequire} from 'node:module';
import {writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {prepare,W,H,bound,ramp,mix} from './plates.mjs';
import {frames} from './motion.mjs';
const sharp=createRequire(import.meta.url)('sharp');
const root=fileURLToPath(new URL('./',import.meta.url));
const hash=data=>createHash('sha256').update(data).digest('hex');
async function read(name,expected){
  const {data,info}=await sharp(join(root,'画稿',name+'.png')).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  if(info.width!==W||info.height!==H||hash(data)!==expected)throw Error('画稿不符，须重测轮廓 '+name);
  return data;
}
const P=prepare(await read('A','9fbdc8fa0ca6b14cd51cee1149de4963d4fe140e09ad3638713050d0e9ebb1d7'),
                await read('B','c55f0fc6a3fff7220027edd5809290ef8f9170b19a8a6bd79f577fb8f98a1202'),
                await read('C','289e2a01dab7200dcbee949be1aad53dc0c16da36089f7b844f73ed2a476ae94'));
// 预乘双三次采样。原始轮廓外没有可用颜色，包含透明像素时限制过冲。
const kernel=new Float64Array(1025*4);
for(let i=0;i<=1024;i++){
  const f=i/1024,g=1-f;
  kernel.set([-.5*f*g*g,g*(1+f*(1-1.5*f)),f*(1+g*(1-1.5*g)),-.5*g*f*f],4*i);
}
function paint(src,u,v,out,j,pad=0){
  if(!Number.isFinite(u+v))throw Error('采样点无效');
  if(u<-.5||u>W-.5||v<-pad||v>H-.5)return;
  u=bound(u,0,W-1);v=bound(v+pad,0,H+pad-1);
  const ix=u|0,iy=v|0,xw=Math.round((u-ix)*1024)*4,yw=Math.round((v-iy)*1024)*4;
  let a=0,r=0,g=0,b=0;
  for(let k=0;k<4;k++){
    const line=bound(iy+k-1,0,H+pad-1)*W,wy=kernel[yw+k];
    if(!wy)continue;
    for(let l=0;l<4;l++){
      const p=4*(line+bound(ix+l-1,0,W-1)),w=wy*kernel[xw+l]*src[p+3];
      a+=w;r+=src[p]*w;g+=src[p+1]*w;b+=src[p+2]*w;
    }
  }
  if(a<.5)return;
  const f=(1-bound(a/255))*out[j+3],opacity=a+f;
  out[j]=Math.round(bound((r+out[j]*f)/opacity,0,255));
  out[j+1]=Math.round(bound((g+out[j+1]*f)/opacity,0,255));
  out[j+2]=Math.round(bound((b+out[j+2]*f)/opacity,0,255));
  out[j+3]=Math.round(Math.min(255,opacity));
}
function sampleAt(a,y){const i=bound(y|0,0,H-2);return mix(a[i],a[i+1],bound(y-i));}
// C 的内侧交叠区位于两臂之后。下落只切进一次，前景的下边不动。
// 先在不动的前景上铺出接触弧，再以 A 的承重轮廓遮住逐渐消失的部分。
function contact(out,q){
  if(q.press<=0)return;
  const crush=bound((-q.lift-52)/12);
  for(let x=154;x<=777;x++){
    const d=Math.abs(x-461),side=ramp(72,222,d);
    const u=bound(Math.round(449+(x-461)*(1-.04*crush)),145,773);
    const edge=P.nearTop[x]+2;
    const delta=P.loaded[u]-edge;
    const coverage=edge-q.press*(33+side*51);
    const stop=Math.min(1111,edge+16);
    for(let y=Math.floor(coverage);y<stop;y++){
      const j=4*(y*W+x),v=Math.round(y+delta);
      const p=4*(v*W+u);
      const amount=bound(y-coverage+.75)*(1-ramp(edge+3,stop,y));
      const fg=amount*P.c[p+3],bg=(1-fg/255)*out[j+3],total=fg+bg;
      if(fg<=0)continue;
      const shade=1-.10*ramp(edge-20,edge,y)*(1-ramp(edge,edge+9,y));
      for(let channel=0;channel<3;channel++)out[j+channel]=Math.round((P.c[p+channel]*fg*shade+out[j+channel]*bg)/total);
      out[j+3]=Math.round(total);
    }
  }
}
function draw(q,{expression,pressure,foreground=contact}){
  const out=Buffer.from(P.front),crown=expression?expression(P.crown,q,paint):P.crown;
  foreground(out,q,P,paint);
  const deform=pressure?.(P,q,out);
  const theta=q.angle*Math.PI/180,sn=Math.sin(theta),cs=Math.cos(theta);
  const pitch=q.pitch,scale=1+.019*pitch;
  for(let y=0;y<H;y++){
    const neck=ramp(445+q.dy,663+q.shoulder,y);
    const hip=ramp(571+q.shoulder,898-q.lift,y);
    const tiltWeight=1-ramp(390+q.dy,619+q.shoulder,y);
    const shoulderShift=q.shoulder*(1-ramp(588+q.shoulder,916,y));
    const elbow=q.elbow*ramp(464+q.shoulder,780,y)*(1-ramp(800,1082,y));
    const upperY=y-shoulderShift;
    const coreY=y-mix(q.shoulder,-q.lift,hip);
    const left=sampleAt(P.left,upperY)-elbow,right=sampleAt(P.right,upperY)+elbow;
    const ax=sampleAt(P.left,coreY),bx=sampleAt(P.right,coreY);
    const tx=425+q.dx,ty=296+q.dy;
    for(let x=0,j=y*W*4;x<W;x++,j+=4){
      const off=x-460,dist=Math.abs(off),sign=off<0?-1:1;
      const armDist=Math.min(x-left,right-x);
      const armWeight=ramp(25,-17,armDist)*ramp(522,763,y);
      const kneeWeight=ramp(249,403,dist)*ramp(694,777,y)*(1-ramp(845,1065,y));
      const edgeFade=ramp(0,85,Math.min(x,W-1-x));
      // 关节内侧的前臂只跟自身移动。膝顶在前臂后面，不能把色块带进手臂。
      const separate=ramp(600+q.shoulder,755,y);
      const shift=sign*elbow*mix(ramp(75,202,dist),ramp(38,118,dist),separate)+q.sway*(1-ramp(590,747,y));
      const knee=kneeWeight*ramp(54,135,-armDist);
      const armX=x-(shift+q.knee*sign*knee*.65)*edgeFade;
      const armY=upperY+(q.knee*.64+shoulderShift*.56)*knee;
      const travel=ramp(10,110,armDist);
      const match=mix(ax+(x-left),bx+(x-right),ramp(335,582,x));
      const waist=ramp(645,849,y)*(1-ramp(927,1001,y));
      const centerX=x-q.sway*(1-ramp(825,957,y))-(.035*Math.max(q.lift,0)+q.press*8)*Math.sin((x-460)/124)*waist;
      const coreX=mix(armX,mix(match,centerX,travel),separate);
      const warpY=mix(coreY,armY,armWeight*(1-ramp(749,823,y)));
      // 头以双眼中点转动。俯仰时五官与下颌投影缩短，前额露出增加。
      if(y<663+q.shoulder){
        const vx=x-tx,vy=y-ty;
        const side=ramp(115,219,Math.abs(vx))*ramp(274,440,y-q.dy);
        const crownTip=(1-ramp(5,153,y-q.dy))*ramp(350,252,x);
        const px=(vx*cs+vy*sn)/scale,py=(vy*cs-vx*sn)/scale;
        const hx=425+px-q.hair*(crownTip*.93+Math.sign(vx)*side*.37);
        const hy=296+py+pitch*(ramp(-80,155,py)*8+ramp(-68,-256,py)*12-1.9)-q.hair*(side*.74+crownTip*.42);
        const headX=mix(hx,coreX,1-tiltWeight);
        const headY=mix(hy,warpY,neck);
        paint(crown.data,headX,headY,out,j,crown.pad);
        continue;
      }
      // 两侧分别解前臂和腰线。前臂压在腿前，腰腿轮廓沿臂内缘向后滑过。
      // 前臂在这一行之前仍与躯干留有自然间隙。
      if(y<825&&armDist<=0){paint(P.a,armX,armY,out,j);continue;}
      if(y<825){
        paint(P.body,coreX,warpY,out,j);continue;
      }
      if(armDist>-2.5&&coreY<1051){
        // 先在主体坐标内调整轮廓，前臂仍由下面独立的一层覆盖。
        let u=coreX,v=coreY;
        if(deform&&coreY>800&&dist>60){
          [u,v]=deform(x,coreX,coreY,armDist);
        }
        // 留住遮挡边缘的方块硬度，原有纹理只随上层移动。
        if(x>=422&&x<=509&&coreY>=1007&&coreY<=1024){
          const p=4*(Math.round(coreY)*W+Math.round(coreX));
          if(P.body[p+3]>=235)out.writeUInt32LE(P.body.readUInt32LE(p),j);
          else paint(P.body,coreX,coreY,out,j);
        }else paint(P.body,u,v,out,j);
        // 落点两边压实，保留单层边线。中央硬边始终由原来的遮挡稿盖住。
        if(q.press>0&&v>968){
          const depth=P.hem[bound(Math.round(u),0,W-1)]-v;
          const weight=q.press*ramp(1,8,armDist)*ramp(-2,1,depth)*(1-ramp(1,28,depth))*ramp(36,78,dist);
          if(weight>0){
            out[j]=Math.round(out[j]*(1-weight*.12));
            out[j+1]=Math.round(out[j+1]*(1-weight*.18));
            out[j+2]=Math.round(out[j+2]*(1-weight*.16));
          }
          if(deform&&depth<0&&depth>-8){
            const shadow=q.press*ramp(72,112,dist)*ramp(8,40,armDist)*ramp(-8,-1,depth);
            for(let k=0;k<3;k++)out[j+k]=Math.round(out[j+k]*(1-.18*shadow));
          }
        }
      }
      if(armDist<=5){
        if(armDist<-3)paint(P.a,armX,armY,out,j);
        else paint(P.arms,armX,armY,out,j);
      }
    }
  }
  return out;
}
export async function render(output,poses,{partial=false,once=26,...layers}={}){
  const png=join(output,'逐帧'),keys=join(output,'关键帧');
  for(const dir of [png,keys])mkdirSync(dir,{recursive:true});
  for(const q of poses){
    if(partial&&!q.key)continue;
    const pixels=draw(q,layers);
    q.rgba=hash(pixels);
    const file=join(png,q.file);
    await sharp(pixels,{raw:{width:W,height:H,channels:4}}).png({compressionLevel:5,adaptiveFiltering:true}).toFile(file);
    if(q.key)copyFileSync(file,join(keys,q.key+'.png'));
  }
  if(!partial){
    const timeline={width:W,height:H,once,frameCount:poses.length,durationMs:poses.at(-1).startMs+poses.at(-1).ms,frames:poses};
    writeFileSync(join(png,'frames.json'),JSON.stringify(timeline,null,2));
  }
  console.log('渲染完成',partial?'关键帧':poses.length+' 帧');
}
if(import.meta.main)await render(resolve(process.argv[2]),frames,{partial:process.argv.includes('--keys')});
