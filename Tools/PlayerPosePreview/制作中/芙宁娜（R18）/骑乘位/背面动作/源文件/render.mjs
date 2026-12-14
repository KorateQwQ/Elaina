import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {readFileSync,mkdirSync,writeFileSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {W,H,render,separate,registration} from './rig.mjs';
import {sequence,down,hashes,originals} from './timing.mjs';
const require=createRequire(import.meta.url);
const sharp=require('sharp');
const root=fileURLToPath(new URL('../',import.meta.url));
if(!process.argv[2])throw Error('缺少输出目录');
const path=resolve(process.argv[2]);
mkdirSync(path,{recursive:true});
const planes=[];
for(const [k,f] of originals.entries()){
  const buf=readFileSync(join(root,f));
  if(createHash('sha256').update(buf).digest('hex')!==hashes[k]) throw Error('原稿发生改动，先复查动作锚点 '+f);
  const {data:raw,info}=await sharp(buf).ensureAlpha().raw().toBuffer({resolveWithObject:true});
  if(info.width!==W||info.height!==H||info.channels!==4)throw Error('画幅改变 '+f);
  const layers=separate(raw,k);
  console.log(f,'独立点缀',layers.fx.length,'像素数',layers.fx.reduce((n,s)=>n+s.dots.length,0));
  planes.push({raw,...layers});
}
const log=[];
for(const [i,p] of sequence.entries()){
  const rgba=render(planes,p);
  const file=String(i+1).padStart(2,'0')+'.png';
  const reg=registration(p);
  const digest=createHash('sha256').update(rgba).digest('hex');
  log.push({...p,file,waist:reg.y[0],contact:reg.y[3],plate:reg.lower,torso:reg.upper,rgba:digest});
  await sharp(rgba,{raw:{width:W,height:H,channels:4}}).png({compressionLevel:4,adaptiveFiltering:true}).toFile(join(path,file));
}
writeFileSync(join(path,'frames.json'),JSON.stringify({width:W,height:H,once:down.length,originals,frames:log},null,2));
console.log('导出完成',down.length,'/',log.length);
