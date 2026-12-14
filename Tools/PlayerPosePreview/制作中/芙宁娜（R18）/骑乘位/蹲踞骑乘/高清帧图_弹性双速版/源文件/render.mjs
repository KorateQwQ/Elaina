import {resolve} from 'node:path';
import {render} from '../../高清帧图_落定版/源文件/render.mjs';
import {frames} from '../../高清帧图_落定版/源文件/motion.mjs';
import {ramp,mix} from '../../高清帧图_落定版/源文件/plates.mjs';
import {expression} from './expression.mjs';
import {pressure} from './pressure.mjs';

// 眼睑先收，嘴形晚于落点。回升时从半睁到放松，最后两帧回到原稿。
// 帧号、闭眼程度、张口程度、颊部暖色强度。按曝光起点插值。
const reaction=[
  [1,0,0,0], [4,.09,-.1,.04], [7,0,-.27,0], [9,.05,-.13,.03],
  [11,.20,.03,.12], [12,.34,.08,.21], [13,.53,.12,.31], [14,.76,.19,.42],
  [15,.95,.38,.58], [16,1,.67,.80], [17,1,.88,.93], [18,1,1,1], [19,1,.97,1],
  [20,.94,.83,.96], [21,.81,.65,.91], [22,.63,.50,.85], [23,.50,.45,.79],
  [25,.38,.35,.68], [27,.37,.30,.58], [30,.24,.16,.41], [34,.06,-.10,.17],
  [37,0,-.16,.05], [40,0,0,0], [41,0,0,0]
];
const extraKeys=new Map([[20,'07b_回弹'],[23,'07c_缓睁']]);
// 透明版保留落点时刻，避免两个 10 ms 帧被播放器长时间停留。
const adjustment=new Map([[11,-1],[12,-1],[13,1],[14,1]]);
let startMs=0,gifStartMs=0;
const poses=frames.map(f=>{
  const n=f.n,ms=f.ms/2+(adjustment.get(n)??0);
  // GIF 每帧至少两厘秒，320 ms 第一次接触，420 ms 后按累计时间取整。
  const gifEnd=n<20?40+20*n:Math.round((startMs+ms)/10)*10;
  const row={...f,key:f.key??extraKeys.get(n),ms,startMs,gifMs:gifEnd-gifStartMs,gifStartMs};
  startMs+=ms;
  gifStartMs=gifEnd;
  return row;
});
for(const row of poses){
  const j=Math.max(1,reaction.findIndex(k=>k[0]>=row.n));
  const a=reaction[j-1],b=reaction[j];
  const t=ramp(poses[a[0]-1].startMs,poses[b[0]-1].startMs,row.startMs);
  [row.blink,row.breath,row.warmth]=[1,2,3].map(i=>mix(a[i],b[i],t));
}
await render(resolve(process.argv[2]),poses,{expression,pressure,partial:process.argv.includes('--keys')});
