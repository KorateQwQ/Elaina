// 复用 40 × 56 原立绘和正面动作的取色及眉眼，双人画布仅向两侧扩展。
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {palette as source, ink as originalInk, plane as portrait, copy, W as PW} from '../../../骑乘位/动作底稿/源文件/pixels.mjs';
export {png, gif, enlarge, save} from '../../../骑乘位/动作底稿/源文件/formats.mjs';
export const W=56,H=56,N=W*H,plane=()=>Buffer.alloc(N);
export const palette=source.slice(), ink={...originalInk};
export function color(hex) {
    const c=palette.indexOf(hex);
    if(c>=0)return c;
    assert(palette.length<256);
    palette.push(hex);
    return palette.length-1;
}
export function over(images) {
    const p=plane();
    for (const layer of images) {
        assert.equal(layer.length,N);
        for(let i=0;i<N;i++) if(layer[i])p[i]=layer[i];
    }
    return p;
}
export function dot(p,x,y,v) {
    assert(Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&x<W&&y>=0&&y<H,'越界 '+[x,y]);
    assert(Number.isInteger(v)&&v>=0&&v<palette.length,'色号 '+v);
    p[x+y*W]=v;
}
export function line(p,x,y,s) {
    for (const c of s) { if(c!=='.')dot(p,x,y,ink[c]);x++; }
}
export function stroke(p,x,y,s) {
    for (const c of s) { if(c!=='.')dot(p,x,y,ink[c]);y++; }
}
export function patch(p,x,y,rows) {
    rows.forEach(([dx,s],i)=>line(p,x+dx,y+i,s));
}
export function mix(a,b,t) {return a+(b-a)*Math.max(0,Math.min(1,t));}
export const step=(a,b,t)=>Math.round(mix(a,b,t));
export function place(dst,src,dx,dy,width=W,y0=0,y1=H-1) {
    for(let y=y0;y<=y1;y++) for(let x=0;x<width;x++) {
        const c=src[y*width+x];if(c)dot(dst,x+dx,y+dy,c);
    }
}
export const layers=Array.from({length:10},(_,i)=>{const p=portrait();copy(p,i+1,0,0);return p;});
export {portrait,PW};
// 确认双人原稿的 20 层与合成图一致，只读入男方的 7 个原始部件。
const bytes=execFileSync('python',['-X','utf8',fileURLToPath(new URL('./verify.py',import.meta.url)),'--read-partner'],{windowsHide:true});
assert.equal(bytes.length,7*N*4);
export const male=Array.from({length:7},(_,i)=>{
    const p=plane();
    for(let j=0;j<N;j++){
        const off=4*(i*N+j);
        if(bytes[off+3])p[j]=color(bytes.toString('hex',off,off+3));
    }
    return p;
});
