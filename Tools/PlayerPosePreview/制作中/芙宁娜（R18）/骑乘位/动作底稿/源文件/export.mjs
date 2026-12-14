import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {strict as assert} from 'node:assert';
import {frame,names,count,delays,keyFrame} from './pose.mjs';
import {W,H,over,palette} from './pixels.mjs';
import {save,gif,png,enlarge} from './formats.mjs';
const dir=fileURLToPath(new URL('../',import.meta.url));
const out=(name,b)=>save(join(dir,name),b);
const frames=Array.from({length:count},(_,i)=>frame(i));
const images=frames.map(f=>f.pixels);
const coords=[];
let elapsedMs=0;
for (let i=0;i<count;i++) {
    const {m,layers,pixels}=frames[i],n=frames[(i+1)%count].m;
    const body=over(layers.slice(0,-1));
    assert(Math.abs(n.hip-m.hip)<=(i===1||i===2?4:1));
    for (let j=W;j<W*(H-1);j++) {
        if (!body[j]&&body[j-W]&&body[j+W]&&body[j-1]&&body[j+1])throw Error('出现单像素透明孔 '+[i,j%W,Math.floor(j/W)]);
    }
    for(const [x,y] of [[6,46],[34,46]]) {
        const at=W*y+x;
        assert(body[at]&&body[at]===images[0][W*y+x]);
    }
    assert(layers.slice(0,-1).every(layer=>layer.some(Boolean)));
    assert(layers.at(-1).some(Boolean)===(m.spray>=0));
    coords.push({frame:i+1,ms:elapsedMs,delayMs:m.delay*10,x:0,y:i*H,headTop:4+m.head,headX:20+m.tilt,eyeLine:19+m.head,lid:m.lid,turn:m.turn,spray:m.spray,
        shoulderY:25+m.shoulder,hipY:39+m.hip,kneeY:46,handY:m.handY,reference:m.hip<=1?2:m.hip>=6?4:3});
    elapsedMs+=m.delay*10;
}
assert.equal(new Set(images.map(p=>p.toString('base64'))).size,count);
assert(frame(0).pixels.equals(frame(count).pixels));
// 与项目既有动作帧条同向，每 56 行一格。
const strip=list=>png(W,H*count,Buffer.concat(list),palette);
out('动作帧表.png',strip(images));
for(const [scale,label] of [[1,'原尺寸'],[6,'六倍'],[10,'10倍预览']]){
    const list=scale===1?images:images.map(p=>enlarge(p,W,H,scale));
    out('正面动作_'+label+'.gif',gif(W*scale,H*scale,list,palette,delays));
}
const key=keyFrame;
const single=over(frames[key].layers.filter((_,i)=>!['01_远景','03_前景','11_飞溅'].includes(names[i])));
out('芙宁娜_正面单人.png',png(W,H,single,palette));
out('芙宁娜_正面.png',png(W,H,images[key],palette));
out('芙宁娜_正面_10倍预览.png',png(W*10,H*10,enlarge(images[key],W,H,10),palette));
const xml=[];
names.forEach((name,i)=>{
    const f=name+'.png';
    out('分层/'+f,strip(frames.map(v=>v.layers[i])));
    xml.unshift('    <layer name="'+name+'" x="0" y="0" opacity="1.0" visibility="visible" composite-op="svg:src-over" src="data/'+f+'"/>');
});
out('源文件/stack.xml',['<?xml version="1.0" encoding="UTF-8"?>','<image version="0.0.3" w="'+W+'" h="'+H*count+'" name="芙宁娜正面动画">',
    '  <stack>',...xml,'  </stack>','</image>',''].join('\n'));
const data={width:W,height:H,columns:1,rows:count,frameCount:count,keyFrame:key+1,durationMs:elapsedMs,frames:coords};
out('源文件/坐标.json',JSON.stringify(data,null,2)+'\n');
console.log('Generated '+count+' unique frames with '+names.length+' layers at '+W+' x '+H);
