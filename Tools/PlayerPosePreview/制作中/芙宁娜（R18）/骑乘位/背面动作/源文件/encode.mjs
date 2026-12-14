// 保留两个透明母版。单次 APNG 写整幅替换帧，循环 WebP 用无损 VP8L。
import {createRequire} from 'node:module';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {crc32} from 'node:zlib';
import {createHash} from 'node:crypto';
import {gif} from '../../动作底稿/源文件/formats.mjs';
const sharp=createRequire(import.meta.url)('sharp');
const [framesPath,outPath]=process.argv.slice(2).map(x=>resolve(x));
const {width:W,height:H,frames,once}=JSON.parse(readFileSync(join(framesPath,'frames.json')));
mkdirSync(outPath,{recursive:true});
const cat=parts=>Buffer.concat(parts);
const save=(file,b)=>{writeFileSync(join(outPath,file),b);console.log(file,b.length);};
const be=(x,n=4)=>{const b=Buffer.alloc(n);b.writeUIntBE(x,0,n);return b;};
const le=(x,n=4)=>{const b=Buffer.alloc(n);b.writeUIntLE(x,0,n);return b;};
const pngChunk=(type,payload)=>{
  const bytes=cat([Buffer.from(type),payload]);
  return cat([be(payload.length),bytes,be(crc32(bytes))]);
};
function encodeOnce(){
  const data=[];let seq=0;
  for(let i=0;i<once;i++){
    const entry=frames[i],file=readFileSync(join(framesPath,entry.file));
    if(i===0)data.push(file.subarray(0,33),pngChunk('acTL',cat([be(once),be(1)])));
    data.push(pngChunk('fcTL',cat([be(seq++),be(W),be(H),be(0),be(0),be(entry.ms,2),be(1000,2),Buffer.from([0,0])])));
    for(let j=8;j<file.length;){
      const size=file.readUInt32BE(j);
      if(file.toString('ascii',j+4,j+8)==='IDAT'){
        data.push(i?pngChunk('fdAT',cat([be(seq++),file.subarray(j+8,j+8+size)])):file.subarray(j,j+12+size));
      }
      j+=12+size;
    }
  }
  data.push(pngChunk('IEND',Buffer.alloc(0)));
  save('单次_透明.apng',cat(data));
}
const riff=(type,data)=>cat([Buffer.from(type),le(data.length),data,Buffer.alloc(data.length%2)]);
async function encodeCycle(){
  const data=[Buffer.from('WEBP'),riff('VP8X',cat([le(18),le(W-1,3),le(H-1,3)])),riff('ANIM',Buffer.alloc(6))];
  for(const frame of frames){
    const f=await sharp(join(framesPath,frame.file)).webp({lossless:true,effort:3}).toBuffer();
    if(f.toString('ascii',12,16)!=='VP8L')throw Error('WebP 编码不符');
    data.push(riff('ANMF',cat([le(0,3),le(0,3),le(W-1,3),le(H-1,3),le(frame.ms,3),le(2,1),f.subarray(12)])));
  }
  save('循环_透明.webp',riff('RIFF',cat(data)));
}

// 同一调色板覆盖所有曝光，避免在相邻帧重新选色。预览使用不透明深蓝灰衬底。
const matte=[33,35,51];
function flatten(a){
  const out=Buffer.allocUnsafe(W*H*3);
  for(let i=0,p=0;i<a.length;i+=4){
    for(let k=0;k<3;k++)out[p++]=Math.round((a[i+k]*a[i+3]+matte[k]*(255-a[i+3]))/255);
  }
  return out;
}
const cell=(r,g,b)=>((r>>2)<<12)|((g>>2)<<6)|(b>>2);
const bins=1<<18;
function palette(rgb){
  const freq=new Float64Array(bins),r=new Float64Array(bins),g=new Float64Array(bins),b=new Float64Array(bins);
  for(const a of rgb){
    for(let i=0;i<a.length;i+=3){
      const k=cell(a[i],a[i+1],a[i+2]);freq[k]++;r[k]+=a[i];g[k]+=a[i+1];b[k]+=a[i+2];
    }
  }
  const values=[];
  for(let i=0;i<bins;i++)if(freq[i]>0)values.push([r[i]/freq[i],g[i]/freq[i],b[i]/freq[i],Math.pow(freq[i],.78),i]);
  function group(vs){
    const sum=[0,0,0],sq=[0,0,0];let count=0;
    for(const v of vs){count+=v[3];for(let j=0;j<3;j++){sum[j]+=v[j]*v[3];sq[j]+=v[j]*v[j]*v[3];}}
    const mean=sum.map(v=>v/count);
    const varc=sq.map((v,i)=>Math.max(0,v-sum[i]*mean[i])*[.9,1.25,.91][i]);
    const variance=Math.max(...varc);
    return {vs,count,mean,variance,channel:varc.indexOf(variance)};
  }
  const groups=[group(values)];
  while(groups.length<254){
    groups.sort((a,b)=>b.variance-a.variance);
    const {vs,count,channel}=groups.shift();
    if(vs.length<2)throw Error('调色板无法继续细分');
    vs.sort((a,b)=>a[channel]-b[channel]);
    let n=0,i=0;while(i<vs.length-1&&n<count*.5)n+=vs[i++][3];
    groups.push(group(vs.slice(0,i)),group(vs.slice(i)));
  }
  const centers=[matte,...groups.map(g=>g.mean)];
  const index=new Uint8Array(bins);
  for(let iter=0;iter<5;iter++){
    const clusters=centers.map(()=>[0,0,0,0]);
    for(const v of values){
      let best=Infinity,slot=0;
      for(let i=0;i<centers.length;i++){
        const a=centers[i],dr=a[0]-v[0],dg=a[1]-v[1],db=a[2]-v[2];
        const diff=.9*dr*dr+1.25*dg*dg+.91*db*db;
        if(diff<best){best=diff;slot=i;}
      }
      index[v[4]]=slot+1;
      const m=clusters[slot];for(let k=0;k<3;k++)m[k]+=v[k]*v[3];m[3]+=v[3];
    }
    if(iter!==4)for(let i=1;i<centers.length;i++){
      const s=clusters[i];if(s[3])centers[i]=s.slice(0,3).map(x=>x/s[3]);
    }
  }
  return {index,colors:['000000',...centers.map(c=>Buffer.from(c.map(Math.round)).toString('hex'))]};
}
async function preview(){
  const rgb=[];
  for(const f of frames)rgb.push(flatten(await sharp(join(framesPath,f.file)).raw().toBuffer()));
  const {index,colors}=palette(rgb),indexed=rgb.map(a=>{
    const ix=Buffer.allocUnsafe(W*H);
    for(let i=0,j=0;i<a.length;i+=3)ix[j++]=index[cell(a[i],a[i+1],a[i+2])];
    return ix;
  });
  const delays=frames.map(f=>(f.gifMs??f.ms)/10);
  if(delays.some(cs=>!Number.isInteger(cs)||cs<1||cs>65535))throw Error('GIF 需按整厘秒安排每帧时长');
  save('循环预览.gif',gif(W,H,indexed,colors,delays));
  if(!process.argv.includes('--no-cache')){
    for(let i=0;i<frames.length;i++){
      frames[i].gifIndex=createHash('sha256').update(indexed[i]).digest('hex');
      writeFileSync(join(framesPath,'idx-'+frames[i].file.slice(0,2)),indexed[i]);
    }
    writeFileSync(join(framesPath,'gif.json'),JSON.stringify({colors,indices:frames.map(f=>f.gifIndex)}));
  }
}
encodeOnce();
await Promise.all([encodeCycle(),preview()]);
