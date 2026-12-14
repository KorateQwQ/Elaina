import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve,join} from 'node:path';
import {art,once,loop} from './timing.mjs';
import {W,H,pose} from './pose.mjs';
import {project} from './projection.mjs';
import {compose} from './compose.mjs';
import {splitLayers} from './layers.mjs';
import {camera,stabilize} from './stable.mjs';
const sharp=createRequire(import.meta.url)('sharp');
const root=fileURLToPath(new URL('../',import.meta.url));
const hash=buf=>createHash('sha256').update(buf).digest('hex');
if(!process.argv[2])throw Error('需指定逐帧目录');
const target=resolve(process.argv[2]);
const stable=process.argv.includes('--stable');
mkdirSync(target,{recursive:true});
const plates=[];
for(const [name,digest] of art) {
  const buf=readFileSync(join(root,name));
  if(hash(buf)!==digest)throw Error('原稿已改动，须复查机位和截面 '+name);
  const {data,info}=await sharp(buf).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  if(info.width!==W||info.height!==H||info.channels!==4)throw Error('原始画幅不符');
  plates.push(data);
}
const layers=stable?await splitLayers(plates[0]):null;
if(stable)layers.base=camera(layers.back);
const frames=[];
let elapsed=0;
for(const [i,q] of loop.entries()) {
  const r=pose(q);
  let image;
  if(q.key!==undefined)image=plates[q.key];
  else if(r.t===0||r.t===1)image=project(plates,q.p,q,r);
  else image=compose(project(plates,r.a,q,r),project(plates,r.b,q,r),q,r);
  let view=r;
  if(stable)({image,view}=await stabilize(layers,image,q,r));
  const file=String(i+1).padStart(2,'0')+'.png';
  await sharp(image,{raw:{width:W,height:H,channels:4}}).png({compressionLevel:4,adaptiveFiltering:true}).toFile(join(target,file));
  const reference=stable?{sourceX:Math.round(r.axis),sourceY:Math.round(r.eye)}:{};
  frames.push({...q,...reference,file,startMs:elapsed,eyeY:view.eye,center:view.axis,edgeY:view.chin,foregroundY:view.near,
    topY:stable?view.top:r.rows[5].y,rgba:hash(image)});
  elapsed+=q.ms;
}
const doc={width:W,height:H,frameCount:frames.length,durationMs:elapsed,once:once.length,originals:art.map(p=>p[0]),frames};
writeFileSync(join(target,'frames.json'),JSON.stringify(doc,null,2));
console.log('逐帧稿',once.length,'/',frames.length,elapsed,'毫秒');
