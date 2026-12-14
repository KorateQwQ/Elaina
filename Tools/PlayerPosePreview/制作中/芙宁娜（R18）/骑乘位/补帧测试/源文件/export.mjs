import {fileURLToPath} from 'node:url';
import {join,resolve} from 'node:path';
import {strict as assert} from 'node:assert';
import {W,H,palette,over} from '../../动作底稿/源文件/pixels.mjs';
import {save,png,gif,enlarge} from '../../动作底稿/源文件/formats.mjs';
import {count,frame,names} from './pose.mjs';
const root=process.argv[2]?resolve(process.argv[2]):fileURLToPath(new URL('../',import.meta.url));
const write=(p,b)=>save(join(root,p),b);
const list=Array.from({length:count},(_,i)=>frame(i));
const frames=list.map(f=>f.pixels),times=list.map(f=>f.m.delayMs/10);
const board=parts=>png(W,H*parts.length,Buffer.concat(parts),palette);
const zoom=(p,n)=>png(W*n,H*n,enlarge(p,W,H,n),palette);
const run=(parts,timing,n=10)=>gif(W*n,H*n,parts.map(p=>enlarge(p,W,H,n)),palette,timing);
const once=(parts,timing)=>{
  const buf=run(parts,timing);
  const start=buf.indexOf('NETSCAPE2.0')-3;
  assert.equal(start,13+768);
  return Buffer.concat([buf.subarray(0,start),buf.subarray(start+19)]);
};
const nofx=list.map(f=>over(f.layers.slice(0,12)));
assert.equal(new Set(frames.map(x=>x.toString('hex'))).size,count);
assert(frame(count).pixels.equals(frames[0]));
write('01_背面动作_10倍预览.gif',run(frames,times));
write('02_单次动作_10倍.gif',once(frames.slice(0,9),times.slice(0,9)));
write('03_去特效_10倍.gif',run(nofx,times));
write('04_原尺寸.gif',run(frames,times,1));
write('动作帧表.png',board(frames));
write('对照/单人帧表.png',board(list.map(f=>f.hero)));
write('对照/无特效帧表.png',board(nofx));
write('对照/半速慢放.gif',run(frames,times.map(t=>t*2)));
const xml=[];
for(const [k,name] of names.entries()){
  write('分层/'+name+'.png',board(list.map(f=>f.layers[k])));
  xml.unshift('    <layer name="'+name+'" x="0" y="0" opacity="1.0" visibility="visible" composite-op="svg:src-over" src="data/'+name+'.png"/>');
}
write('源文件/stack.xml',['<?xml version="1.0" encoding="UTF-8"?>','<image version="0.0.3" w="'+W+'" h="'+(H*count)+'" name="背面动作">','  <stack>',...xml,'  </stack>','</image>',''].join('\n'));
const samples=[1,2,3,5,7,11];
for(const [k,title] of ['起势','中间','落定'].entries()){
  const f=list[k+1];
  write('关键帧/0'+(k+1)+'_'+title+'.png',zoom(f.pixels,1));
  write('关键帧/0'+(k+1)+'_'+title+'_10倍.png',zoom(f.pixels,10));
}
const width=3*W+8,height=H*2+6,grid=Buffer.alloc(width*height);
for(const [n,i] of samples.entries()){
  const dx=2+(n%3)*(W+2),dy=2+Math.floor(n/3)*(H+2);
  for(let y=0;y<H;y++)frames[i].copy(grid,(y+dy)*width+dx,y*W,(y+1)*W);
}
write('05_关键姿势_10倍.png',png(width*10,height*10,enlarge(grid,width,height,10),palette));
let ms=0;
const entries=list.map(({m},k)=>{
  const e={...m,ms,x:0,y:k*H,contactY:m.hipY+1};
  ms+=m.delayMs;return e;
});
write('源文件/坐标.json',JSON.stringify({width:W,height:H,frameCount:count,columns:1,rows:count,durationMs:ms,frames:entries},null,2)+'\n');
console.log(count+' 帧，'+ms+' ms，'+names.length+' 层');
