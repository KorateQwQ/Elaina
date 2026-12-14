import {W,H,unit,mix,ease} from './pose.mjs';

// 对齐后的两幅稿子只交换局部色调。用透明度作权重，将线条与底色分开。
// 格子只存统计量，绘制仍按原分辨率取样。每个输出像素只取一幅稿子的笔触。
const cell=17,stride=Math.ceil(W/cell)+2,height=Math.ceil(H/cell)+2;
function toneMap(buf) {
  const map=new Float64Array(stride*height*4);
  for(let y=0;y<H;y++)for(let x=0,j=y*W*4;x<W;x++,j+=4) {
    const z=((1+Math.floor(y/cell))*stride+1+Math.floor(x/cell))*4;
    const r=buf[j],g=buf[j+1],b=buf[j+2];
    const w=buf[j+3]*ease(54,125,g);
    map[z]+=w*r;map[z+1]+=w*g;map[z+2]+=w*b;map[z+3]+=w;
  }
  const avg=new Float32Array(map.length);
  for(let y=1;y<height-1;y++)for(let x=1;x<stride-1;x++) {
    const z=(y*stride+x)*4;
    for(let r=-1;r<=1;r++)for(let c=-1;c<=1;c++) {
      const offset=z+4*(c+r*stride),w=(r===0?2:1)*(c===0?2:1);
      for(let n=0;n<4;n++)avg[z+n]+=w*map[offset+n];
    }
    if(avg[z+3]>0)for(let n=0;n<3;n++)avg[z+n]/=avg[z+3];
    avg[z+3]=unit(avg[z+3]/(16*255*cell*cell*.38));
  }
  return avg;
}
function colorField(a,b) {
  const first=toneMap(a),second=toneMap(b);
  for(let i=0;i<first.length;i+=4) {
    const w=first[i+3]*second[i+3];
    for(let k=0;k<3;k++)first[i+k]=(second[i+k]-first[i+k])*w;
  }
  return first;
}

// 有向距离场只用于轮廓，避免底色透出。两趟分别从左上和右下传播。
function distance(buf) {
  const field=new Float32Array(W*H),solid=i=>buf[4*i+3]>=128;
  for(let i=0;i<field.length;i++) {
    const here=solid(i),x=i%W;
    const edge=(x>0&&here!==solid(i-1))||(x<W-1&&here!==solid(i+1))||
      (i>=W&&here!==solid(i-W))||(i<field.length-W&&here!==solid(i+W));
    field[i]=edge?Math.abs(buf[i*4+3]/255-.5):165;
  }
  for(const step of [1,-1]) {
    for(let i=step===1?0:field.length-1;i>=0&&i<field.length;i+=step){
      const x=i%W,j=i-step*W;
      let v=field[i];
      if(x!==(step===1?0:W-1))v=Math.min(v,field[i-step]+1);
      if(j>=0&&j<field.length){
        v=Math.min(v,field[j]+1);
        if(x>0)v=Math.min(v,field[j-1]+1.4142);
        if(x<W-1)v=Math.min(v,field[j+1]+1.4142);
      }
      field[i]=Math.max(.001,v);
    }
  }
  for(let i=0;i<field.length;i++)if(!solid(i))field[i]*=-1;
  return field;
}

function byte(v){return Math.min(255,Math.max(0,Math.round(v)))}
export function compose(a,b,q,reg) {
  const {t,eye,axis,chin,near,rows}=reg;
  const tint=colorField(a,b),da=distance(a),db=distance(b);
  const out=Buffer.alloc(W*H*4);
  const facePoint=reg.a===0 ? .56 : .67;
  const frontPoint=reg.a===0 ? .545 : .67;
  for(let y=0;y<H;y++) {
    const my=y/cell+.5,iy=my|0,v=my-iy;
    const cheek=ease(eye+60,chin-29,y),crown=1-ease(rows[8].y,rows[11].y,y);
    const protect=y>=chin-15&&y<=near+9;
    for(let i=y*W,x=0;x<W;x++,i++) {
      const j=i*4,d0=da[i],d1=db[i];
      if(d0<-.51&&d1<-.51)continue;
      const d=Math.abs(x-axis),outer=ease(155,253,d),left=x<axis;
      const hold=protect&&Math.abs(x-449)<104;
      // 两眼一起曝光。外发先后交接，中央的原有硬边遮挡随同一张原画取样。
      const sideCut=left ? .424 : .654;
      const threshold=hold ? frontPoint :
        mix(mix(mix(facePoint,frontPoint,cheek),sideCut,outer),.54,crown);
      let useB=t>=threshold;
      if(hold) {
        out.writeUInt32LE((useB?b:a).readUInt32LE(j),j);continue;
      }
      const tuft=y<rows[8].y+5&&x<355;
      const segment=d0*d1<0,delta=Math.abs(d0-d1);
      const amount=tuft?ease(.23,.75,t):t;
      const depth=mix(d0,d1,amount);
      if(depth<=-.5)continue;
      if(segment)useB=d1>d0;
      const src=useB?b:a;
      if(src[j+3]===0)continue;
      // 相邻原稿的明暗差依局部照度和当前相位渐变。避免压暗高光或抬亮轮廓。
      const mx=x/cell+.5,ix=mx|0,u=mx-ix,z=(iy*stride+ix)*4;
      const weight=(t-Number(useB))*ease(67,136,src[j+1]);
      const rim=segment?(1-ease(.1,2.05,depth))*ease(0,4,delta):0;
      for(let k=0;k<3;k++) {
        const p=z+k,r=p+stride*4;
        const change=mix(mix(tint[p],tint[p+4],u),mix(tint[r],tint[r+4],u),v);
        const c=src[j+k],corrected=c+weight*change;
        out[j+k]=byte(corrected*(1-rim*.79));
      }
      out[j+3]=segment||Math.min(d0,d1)<.5?byte(254*unit(depth+.5)):src[j+3];
    }
  }
  return out;
}
