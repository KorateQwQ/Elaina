// 纯 Node 导出。固定调色板中 0 为透明色，放大只做整数复制。
import { crc32, deflateSync } from 'node:zlib';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const join = parts => Buffer.concat(parts);
const byte = (...n) => Buffer.from(n);
const le = n => byte(n, n >> 8);
const be = n => byte(n >>> 24, n >>> 16, n >>> 8, n);
const rgb = hex => Buffer.from(hex, 'hex');
export function save(path, data) {
    mkdirSync(dirname(path), {recursive:true});
    writeFileSync(path, data);
}
export function png(width, height, pixels, colors) {
    if (pixels.length !== width * height) throw Error('像素数不匹配');
    const chunk = (id, body) => {
        const data = join([Buffer.from(id), body]);
        return join([be(body.length), data, be(crc32(data))]);
    };
    const raw = Buffer.alloc((width + 1) * height);
    for (let y=0; y<height; y++) raw.set(pixels.subarray(y*width,(y+1)*width), y*(width+1)+1);
    return join([Buffer.from('89504e470d0a1a0a','hex'),
        chunk('IHDR',join([be(width),be(height),byte(8,3,0,0,0)])),
        chunk('PLTE',join(colors.map(rgb))), chunk('tRNS',byte(0)),
        chunk('IDAT',deflateSync(raw,{level:9})), chunk('IEND',byte())]);
}
export function enlarge(pixels,w,h,scale) {
    const out = Buffer.alloc(w*h*scale*scale);
    for (let y=0; y<h*scale; y++) for(let x=0; x<w; x++) {
        let p=(y*w+x)*scale;
        out.fill(pixels[Math.floor(y/scale)*w+x],p,p+scale);
    }
    return out;
}
// 为每帧独立建立 LZW 字典。在字长要增长之前重置，避免解码器的边界差异。
function lzw(pixels) {
    const table = new Map(), bytes=[];
    let value=0, n=0;
    function emit(code) {
        value |= code << n;
        n+=9;
        while(n>=8) {bytes.push(value & 255); value >>>=8; n-=8;}
    }
    emit(256);
    let prefix=pixels[0];
    for (let i=1;i<pixels.length;i++) {
        const c=pixels[i], key=(prefix << 8) | c;
        if (table.has(key)) {prefix=table.get(key); continue;}
        emit(prefix);
        if (table.size===248) {emit(256); table.clear();}
        else table.set(key,258+table.size);
        prefix=c;
    }
    emit(prefix);emit(257);
    if(n) bytes.push(value);
    const data=[byte(8)];
    for(let off=0;off<bytes.length;off+=255){
        const part=bytes.slice(off,off+255);
        data.push(byte(part.length),Buffer.from(part));
    }
    data.push(byte(0));return join(data);
}
export function gif(w,h,frames,colors,delays) {
    const table=Buffer.alloc(768);
    colors.forEach((c,i)=>table.set(rgb(c),3*i));
    const header=join([Buffer.from('GIF89a'),le(w),le(h),byte(247,0,0),table,
        byte(33,255,11),Buffer.from('NETSCAPE2.0'),byte(3,1,0,0,0)]);
    const descriptor=delay=>join([byte(33,249,4,9),le(delay),byte(0,0,44,0,0,0,0),le(w),le(h),byte(0)]);
    return join([header,...frames.flatMap((f,i)=>[descriptor(delays[i]),lzw(f)]),byte(59)]);
}
