import {resolve} from 'node:path';
import {render} from '../../高清帧图_落定版/源文件/render.mjs';
import {W,ramp,bound} from '../../高清帧图_落定版/源文件/plates.mjs';
import {expression} from '../../高清帧图_弹性双速版/源文件/expression.mjs';
import {deformContact} from '../../高清帧图_弹性双速版/源文件/pressure.mjs';
import {poses} from './motion.mjs';

// 原稿 B 腕内的两个抗锯齿边缘夹着稀疏的透明点。只在已知的前景内部用同列颜色接齐。
function prepareFront({front,nearTop}){
  const plate=Buffer.from(front);
  for(const [l,r] of [[211,218],[690,721]])for(let x=l;x<=r;x++){
    for(let y=1103;y>=Math.max(1086,Math.ceil(nearTop[x])+4);y--){
      const i=4*(y*W+x);
      if(plate[i+3]<245&&plate[i+4*W+3]>=245)plate.copy(plate,i,i+4*W,i+4*W+4);
    }
  }
  return plate;
}

let plate;
// 两侧沿前景原有弧线从内往外相接。中央硬边、下缘和腕部不随动。
// 以位移而非帧号求接触，进入和退出时经过同一条边界，避免露出一格切平的 C 稿。
function foreground(out,q,plates,paint){
  plate??=prepareFront(plates);
  plate.copy(out,4*1086*W,4*1086*W,4*1104*W);
  const weight=ramp(11,57,-q.lift);
  if(!weight)return;
  for(let x=174;x<743;x++){
    const lip=plates.nearTop[x];
    const d=Math.abs(x-460);
    const reach=x<460?ramp(289,254,d):ramp(268,229,d);
    const target=1067-(x<460?17:12)*ramp(160,247,d);
    const push=weight*ramp(68,170,d)*reach*Math.max(0,lip-target);
    if(!push)continue;
    const top=lip-push;
    for(let y=Math.floor(top)-8;y<1112;y++){
      const v=y+push*bound((1112-y)/(1110-top));
      const j=4*(y*W+x);
      out.writeUInt32LE(0,j);
      paint(plate,x,v,out,j);
    }
  }
}

function pressure(plates,q,out){
  if(q.press>0)return deformContact(plates,q,out,q.contactTint);
}
await render(resolve(process.argv[2]),poses,{
  expression,pressure,foreground,once:poses.length,partial:process.argv.includes('--keys')
});
