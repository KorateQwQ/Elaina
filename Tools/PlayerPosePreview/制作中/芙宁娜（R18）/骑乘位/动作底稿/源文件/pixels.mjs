// 每行的 x、y 都是 40 × 56 立绘原坐标。调色板头 24 色取自芙宁娜立绘，余下用同组双人侧身稿的颜色。
import { strict as assert } from 'node:assert';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
export const W=40, H=56;
const colors={
    '.':'000000', a:'ffebdf', b:'f7cebf', c:'e9aa9e', d:'d78c82', e:'b56969', f:'fff6ed',
    g:'fabbaf', h:'d7707c', j:'b7666a', k:'302940', l:'fffdf6', u:'51ceff', v:'187dbf',
    w:'6a84f1', z:'3044a5', A:'f5f7fc', B:'dce7f4', C:'bacce5', D:'8ea7ca', E:'647fa8',
    F:'4a5986', G:'bdeffa', H:'7accf4', I:'498fd9',
    P:'f2cdbb', Q:'e8bbac', R:'d59f93', S:'be877e', T:'a36c69', U:'825258',
    V:'8e4d59', X:'b5666e', Y:'d78583', Z:'f9af9e', J:'ab515d',
    n:'ffffff', s:'c6e7f0', o:'94b6d2'
};
export const palette=Object.values(colors);
export const ink=Object.fromEntries(Object.keys(colors).map((key,id)=>[key,id]));
export const plane=()=>Buffer.alloc(W*H);
export function over(layers){
    const image=plane();
    for(const layer of layers)for(let at=0;at<image.length;at++)if(layer[at])image[at]=layer[at];
    return image;
}
const src=execFileSync('python',[fileURLToPath(new URL('verify.py',import.meta.url)),'--read-source'],{windowsHide:true});
assert.equal(src.length,10*W*H*4);
const parts=Array.from({length:10},(_,index)=>{
    const part=plane();
    for(let i=0;i<part.length;i++){
        const at=4*(index*W*H+i);
        if(!src[at+3])continue;
        const id=palette.indexOf(src.toString('hex',at,at+3));
        assert(id>0,'立绘出现未登记的颜色');
        part[i]=id;
    }
    return part;
});
export function put(dst,x,y,value){
    assert(Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&x<W&&y>=0&&y<H,'画布越界 '+[x,y]);
    assert(value!==undefined,'缺少调色板索引');
    dst[y*W+x]=value;
}
export function line(dst,x,y,pattern,direction=1){
    for(const ch of pattern){put(dst,x,y,ink[ch]);x+=direction;}
}
// 原始画稿按完整行或局部色块取用，不缩放、不滤波。
export function copy(dst,part,dx,dy,y0=0,y1=H-1,x0=0,x1=W-1){
    const src=parts[part-1];
    for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
        const id=src[y*W+x];
        if(id)put(dst,x+dx,y+dy,id);
    }
}
