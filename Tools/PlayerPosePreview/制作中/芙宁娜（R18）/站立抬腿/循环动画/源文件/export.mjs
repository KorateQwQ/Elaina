import {fileURLToPath} from 'node:url';
import {resolve,join} from 'node:path';
import {W,H,palette,color,gif,png,enlarge,save} from './ink.mjs';
import {count,delays} from './timing.mjs';
import {frame,keys,name,label,parts} from './pose.mjs';
import {check} from './check.mjs';

const dir=process.argv[2]?resolve(process.argv[2]):fileURLToPath(new URL('..',import.meta.url));
const saveAs=(file,content)=>save(join(dir,file),content);
const frames=Array.from({length:count},(_,i)=>frame(i));
check(frames);
const title='芙宁娜_站立抬腿';
const images=frames.map(f=>f.im);
const columns=4,rows=count/columns;
const width=W*columns,height=H*rows;
function tile(list){
    const bytes=Buffer.alloc(width*height);
    list.forEach((f,index)=>{
        const x=index%columns*W,y=Math.floor(index/columns)*H;
        for(let j=0;j<H;j++)f.copy(bytes,(y+j)*width+x,j*W,(j+1)*W);
    });
    return png(width,height,bytes,palette);
}
for(const {a,im} of frames)saveAs('逐帧/'+label(a.i+1)+'.png',png(W,H,im,palette));
saveAs('动作帧表.png',tile(images));
saveAs('单人/芙宁娜_单人帧表.png',tile(frames.map(f=>f.solo)));
const xml=[];
for(const k of keys){
    const filename=name(k)+'.png';
    saveAs('分层/'+filename,tile(frames.map(f=>f.p[k])));
    xml.unshift('    <layer name="'+name(k)+'" src="data/'+filename+'" visibility="visible" opacity="1.0" composite-op="svg:src-over" x="0" y="0"/>');
}
saveAs('源文件/stack.xml',['<?xml version="1.0" encoding="UTF-8"?>',
    '<image name="芙宁娜 · 站立抬腿" version="0.0.3" w="'+width+'" h="'+height+'">','  <stack>',...xml,'  </stack>','</image>',''].join('\n'));
let elapsed=0;
const indices=frames.map(({a})=>{
    const entry={frame:a.i+1,timeMs:elapsed,x:(a.i%columns)*W,y:Math.floor(a.i/columns)*H,...a};
    elapsed+=a.delayMs;
    return entry;
});
const board={width:W,height:H,columns,rows,frameCount:count,durationMs:elapsed,
    referenceFrames:[1,3,6],layers:keys.map(k=>({id:k,title:parts[k],file:name(k)+'.png'})),frames:indices};
saveAs('源文件/坐标.json',JSON.stringify(board,null,2)+'\n');
const sky=color('344660'),ground=color('23314a');
function matte(src){
    const out=Buffer.from(src);
    for(let i=0;i<out.length;i++)if(!out[i]){
        const x=i%W,y=Math.floor(i/W);
        out[i]=y===55&&((x>=8&&x<=26)||(x>=32&&x<=40))?ground:sky;
    }
    return out;
}
function animation(file,sequence,scale,background){
    const list=sequence.map(p=>enlarge(background?matte(p):p,W,H,scale));
    saveAs(file+'.gif',gif(W*scale,H*scale,list,palette,delays));
}
animation(title+'_原尺寸',images,1,false);
animation(title+'_六倍',images,6,false);
animation(title+'_10倍预览',images,10,true);
animation('单人/芙宁娜_单人_10倍预览',frames.map(f=>f.solo),10,false);
console.log('已导出',count,'帧',keys.length,'层',elapsed,'ms');
