import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {W,H,layout,levels,mix,ramp,clamp} from './anchors.mjs';
import {originals,once,sequence} from './timing.mjs';
import {extract,accents,sample,combine} from './layers.mjs';
const sharp=createRequire(import.meta.url)('sharp');
const root=fileURLToPath(new URL('../',import.meta.url));
const hash=b=>createHash('sha256').update(b).digest('hex');
if(!process.argv[2])throw Error('需要指定逐帧目录');
const output=resolve(process.argv[2]);
mkdirSync(output,{recursive:true});
const plates=[];
for(const [id,[name,digest]] of originals.entries()) {
  const buf=readFileSync(join(root,name));
  if(hash(buf)!==digest)throw Error('原画已更换，须复测锚点 '+name);
  const {data,info}=await sharp(buf).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  if(info.width!==W||info.height!==H||info.channels!==4)throw Error('画幅不符');
  plates.push(extract(data,id));
}
console.log('独立笔触数',plates.map(p=>p.marks.length));

// 从成像平面倒查每张原稿的坐标。转头绕双眼之间的点，颈段约束到肩，
// 臂弯随重心外摆，膝面保留独立的行程。前景下端不受惯性偏移影响。
function mapPose(id,q,target) {
  const out=Buffer.alloc(W*H*4),src=plates[id].base,orig=levels[id];
  const angle=q.angle*Math.PI/180,co=Math.cos(angle),si=Math.sin(angle);
  const pivot=target[5].x[6],eye=target[5].y,chin=target[7].y;
  const curlWidth=id!==2||q.from===q.to?1:q.from===2?
    1-.94*ramp(.015,.68,q.arm):.06+.94*ramp(.02,.98,q.hip);
  const stroke=target[17].y,ground=target[21].y;
  const xrow=new Float64Array(13),srow=new Float64Array(13);
  for(let y=0;y<H;y++) {
    const torso=ramp(chin-32,chin+112,y),center=ramp(chin+98,stroke-18,y);
    const fixed=1-ramp(stroke,ground,y),free=1-torso;
    const top=ramp(0,125,y),arm=ramp(chin+38,chin+245,y)*(1-ramp(865,1098,y));
    const leftCurl=ramp(561,705,y)*(1-ramp(740,810,y));
    const rightCurl=ramp(558,720,y)*(1-ramp(747,822,y));
    const headDrift=free*(q.sway+q.hair*(1-ramp(11,236,y))*.86);
    const roll=(y-eye)*si*free,side=free*ramp(224,414,y);
    const lift=mix(q.head,mix(q.shoulder,q.load,center),torso)*top*fixed;
    // 先解析身高对应的区间，运动不足一个区间的局部旋转可复用该行。
    const baseY=y-lift;
    let line=0;
    while(line<target.length-2&&target[line+1].y<baseY)line++;
    const dst0=target[line],dst1=target[line+1],src0=orig[line],src1=orig[line+1];
    const t=clamp((baseY-dst0.y)/(dst1.y-dst0.y));
    for(let k=0;k<13;k++){
      xrow[k]=mix(dst0.x[k],dst1.x[k],t);srow[k]=mix(src0.x[k],src1.x[k],t);
    }
    for(let x=0,j=y*W*4;x<W;x++,j+=4) {
      const d=x-pivot,ax=Math.abs(d),sign=Math.sign(d);
      const hair=side*ramp(85,161,ax),curl=(x<pivot?leftCurl:rightCurl)*ramp(209,301,ax);
      const edge=ramp(0,96,Math.min(x,W-1-x));
      const hinge=arm*ramp(49,167,ax),knee=arm*ramp(222,352,ax);
      const dx=(roll-headDrift+(co-1)*d*free-q.sway*.49*torso*(1-center)
        -q.hair*(sign*hair*.38+curl*(sign*.64+.11))-q.load*hinge*sign*.48)*edge;
      const dy=((co-1)*(y-eye)-si*d)*free*top-q.hair*(hair*(sign<0?.69:.86)+curl*.79)
        +(q.shoulder-q.load)*hinge*.13+(lift-q.load*.26)*knee;
      let px=x+dx;
      const py=baseY+dy;
      // 第三张才显露的长卷在手臂后方收放。根部固定，发尾在两侧有不同的收束弧度。
      const spread=ramp(557,624,baseY)*(1-ramp(750,792,baseY));
      if(curlWidth<1&&spread>0) {
        const anchor=sign<0?xrow[3]-2:xrow[9]+2;
        const reach=sign*(px-anchor);
        if(reach>0) {
          px=anchor+sign*reach/mix(1,curlWidth,spread);
          if(px<0||px>=W-1)continue;
        }
      }
      let u,v;
      if(Math.abs(dy)<.001) {
        let part=0;while(part<11&&px>xrow[part+1])part++;
        u=mix(srow[part],srow[part+1],(px-xrow[part])/(xrow[part+1]-xrow[part]));
        v=mix(src0.y,src1.y,t);
      } else {
        let k=line;
        while(k>0&&py<target[k].y)k--;
        while(k<target.length-2&&py>target[k+1].y)k++;
        const lo=target[k],hi=target[k+1],a=orig[k],b=orig[k+1];
        const f=clamp((py-lo.y)/(hi.y-lo.y));
        let part=0,x0=0,x1=mix(lo.x[1],hi.x[1],f);
        while(part<11&&px>x1) {part++;x0=x1;x1=mix(lo.x[part+1],hi.x[part+1],f);}
        const n=(px-x0)/(x1-x0);
        u=mix(mix(a.x[part],a.x[part+1],n),mix(b.x[part],b.x[part+1],n),f);
        v=mix(a.y,b.y,f);
      }
      if(!Number.isFinite(u+v)||u<-.01||u>W-.99)throw Error('超出原稿采样区 '+[x,y,u,v]);
      u=Math.max(0,Math.min(W-1,u));
      // 中央遮挡区总是直接采样一张原稿，原始块面与硬边随边界变换。
      if(Math.abs(x-454)<90&&y>=stroke+q.load-14&&y<=1074) {
        out.writeUInt32LE(src.readUInt32LE(4*(Math.round(v)*W+Math.round(u))),j);
      }else sample(src,out,j,u,v);
    }
  }
  return out;
}
const records=[];
let elapsed=0;
for(const [i,q] of sequence.entries()) {
  const grid=layout(q);
  let image,decoration=0;
  if(q.key!==undefined)image=plates[q.key].raw;
  else {
    const a=mapPose(q.from,q,grid);
    image=q.from===q.to?a:combine(a,mapPose(q.to,q,grid),q,grid);
    decoration=accents(image,plates[1],q);
  }
  const file=String(i+1).padStart(2,'0')+'.png';
  const row={...q,file,startMs:elapsed,contact:grid[17].y+q.load,foreground:grid[21].y,
    eyeY:grid[5].y+q.head,armLeft:grid[14].x[3],armRight:grid[14].x[9],decoration,rgba:hash(image)};
  records.push(row);elapsed+=q.ms;
  await sharp(image,{raw:{width:W,height:H,channels:4}}).png({compressionLevel:4,adaptiveFiltering:true}).toFile(join(output,file));
}
writeFileSync(join(output,'frames.json'),JSON.stringify({width:W,height:H,durationMs:elapsed,once:once.length,
  originals:originals.map(x=>x[0]),frames:records},null,2));
console.log('已导出',records.length,'帧',elapsed,'毫秒');
