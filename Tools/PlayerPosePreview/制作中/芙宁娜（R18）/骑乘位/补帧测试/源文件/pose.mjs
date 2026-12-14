import {copy,line,plane,over} from '../../动作底稿/源文件/pixels.mjs';
import {frame as facing} from '../../动作底稿/源文件/pose.mjs';

// 按第 1 帧起算。第 2、3、4 帧分别取起势、中间、落定的关键姿势。
// 停留(10ms)  髋  肩  头  头偏  腰偏  发梢偏移 左卷 右卷  受力  水滴  动势
const keys=[
  [10,0, 1, 1, 0, 0, 0,  0, 1, 0,-1,-1],
  [11,0, 0, 0, 0, 0, 1,  1, 0, 0,-1,-1],
  [ 3,5, 1, 0, 0, 1, 2, -1,-1, 0,-1, 0],
  [ 4,7, 2, 1,-1, 1, 2, -2,-2, 1, 0, 1],
  [ 5,7, 3, 3,-1, 0, 1, -2,-1, 2, 1, 2],
  [ 5,7, 4, 4, 0, 0, 0, -1, 0, 1, 2, 3],
  [ 6,6, 4, 4, 0, 0,-1,  0, 1, 0, 3, 4],
  [ 7,7, 3, 3, 0, 0,-1,  1, 1, 0, 4,-1],
  [ 8,7, 3, 3, 0, 0, 0,  1, 0, 0, 5,-1],
  [ 6,6, 3, 3, 0,-1, 1,  0, 1, 0,-1,-1],
  [ 5,5, 3, 2, 1,-1, 1,  0, 0, 0,-1,-1],
  [ 5,4, 2, 2, 1, 0, 2,  0, 1, 0,-1,-1],
  [ 6,3, 2, 1, 1, 0, 2,  1, 1, 0,-1,-1],
  [ 7,2, 1, 1, 0, 0, 1,  1, 0, 0,-1,-1],
  [ 8,1, 1, 1, 0, 0, 0,  1, 0, 0,-1,-1],
];
export const names=['01_左长卷','02_右长卷','03_远景','04_接触遮挡','05_左臂','06_右臂','07_肩背','08_左腿','09_右腿','10_后脑与短卷','11_呆毛','12_腰胯','13_飞溅','14_动势'];
export const single=[0,1,4,5,6,7,8,9,10,11];
export const count=keys.length;
function state(i){
  const [dt,h,s,t,dx,bend,loop,l,r,load,spray,accent]=keys[i%count];
  return {frame:i+1,delayMs:dt*10,hipY:39+h,waistY:30+h,shoulderY:25+s,headTop:4+t,
    kneeY:46,handY:36+Math.min(s,3),t,dx,bend,loop,l,r,load,spray,accent,h};
}
function stamp(dst,x,y,rows,step=1){rows.forEach((pat,k)=>line(dst,x,y+k,pat,step));}
function rearHead(dst,tuft,m){
  const {dx,t}=m;
  copy(dst,3,dx,t);
  copy(dst,10,dx,t,10,15);
  // 从发冠下面改画后脑。亮面连成整片，蓝灰卷梢在肩颈前后错开。
  const cap=[
    [12,'BAAAAAAABAAAAAABC'],[11,'CAAAAAAABAAAAAAABC'],[11,'BAAAAAABBAAAAAAABBC'],
    [10,'GBAAAAABAAAAAAAABBCH'],[11,'BBAAAABAAAAABAAAABG'],[11,'CBAAABBAAAAABBAABC'],
    [12,'CBAABCAAAAABBABCD'],[12,'DCBBCBAAABCCBBCHI'],[13,'EDBCCBAABCDCBCH'],
  ];
  cap.forEach(([x,p],j)=>line(dst,x+dx,16+j+t,p));
  line(dst,13+dx,25+t,'DCE');line(dst,17+dx,25+t,'DCBCE');line(dst,23+dx,25+t,'CDE');
  line(dst,19+dx,26+t,'DE');line(dst,24+dx,26+t,'D');
  line(dst,11+dx,19+t,'GA');line(dst,27+dx,21+t,'HG');
  if(m.load>0){line(dst,10+dx,21+t,'HG');line(dst,28+dx,20+t,'BI');}
  // 以发根为轴摆动，最后两行和发冠始终相接。
  for(let y=4;y<=9;y++)copy(tuft,10,dx+Math.round(m.loop*(9-y)/5),t,y,y);
  if(m.loop===2)line(tuft,18+dx,5+t,'A');
}
function curl(dst,side,m){
  const left=side<0,id=left?2:1,last=left?43:42;
  const dy=left?m.l:m.r;
  const swing=m.load>0?2:(m.h===5||m.spray===3||m.spray===4?1:0);
  const tips=Math.min(1,m.t)+dy;
  const fold=m.t-tips;
  // 折叠的行只从中段取，末端的卷曲空隙原样保留。
  const folds=[30,32,34,28,31];
  let remove=0;
  for(let y=left?21:22;y<=last;y++){
    if(fold>0&&folds.slice(0,fold).includes(y)){remove++;continue;}
    const out=Math.min(swing,Math.max(0,y-27));
    const dx=(left?0:-1)+(y<=25?m.dx:0)+side*out;
    copy(dst,id,dx,m.t-remove,y,y);
    if(fold<0&&y===32){copy(dst,id,dx,m.t-remove+1,y,y);remove--;}
  }
}
function back(dst,m){
  const x=20+m.bend,s=m.shoulderY;
  for(let y=24+m.t;y<=s+1;y++)line(dst,18+m.dx,y,'cdecb');
  line(dst,x-4,s,'cbbaaabbc');
  line(dst,x-5,s+1,'cbbabbababc');
  line(dst,x-5,s+2,'baaaabaaaab');
  line(dst,x-5,s+3,'bafaaaaaabc');
  for(let y=s+4;y<=m.waistY+2;y++){
    const lean=y<=s+5?m.bend:0;
    copy(dst,7,lean-1,y-33,33,33);
    line(dst,16+lean,y,y===m.waistY?'cbbbabbbc':y<s+7?'baaaaaabc':'baaaaaaab');
    if(y>s+4&&y<m.waistY-1)line(dst,20+lean,y,'b');
  }
  if(m.h>=4){line(dst,x-4,s+4,'ab');line(dst,x+3,s+4,'b');}
  if(m.bend)line(dst,20-4*m.bend,s+5,m.bend>0?'b':'c');
}
function arm(dst,side,m){
  const s=m.shoulderY,lit=side<0,hand=m.handY;
  const row=(u,y,a,b)=>line(dst,20+u*side,y,lit?a:b,-side);
  row(5+side*m.bend,s+1,'bb','bc');
  for(let y=s+2;y<hand;y++){
    const dx=y<s+5?m.bend*side:0;
    row((y<s+4?6:7)+dx,y,y<hand-3?'bac':'bbc',y<hand-3?'cbd':'bcd');
  }
  // 双掌在身体前侧承重。背面只见上臂，指尖随屈肘收拢，不能在腿间断续露出。
  row(6,hand,'abbc','bccd');row(6,hand+1,'bbc','bcd');row(6,hand+2,'cd','dd');
}
// 以画面左腿为基准逐行记录外沿和内沿，镜像时单独调整受光。
// 支点位于 (6,46) 与 (34,46)，腿根转动时小腿不随髋部滑动。
const outlines=[
  [[14,18],[13,18],[12,17],[11,16],[10,16],[9,15],[9,15],[8,14],[8,14],[7,13],[7,13],[6,12],[5,12],[5,11]],
  [[14,18],[13,18],[12,17],[11,16],[10,16],[9,15],[8,14],[8,14],[7,13],[6,13],[6,12],[5,12],[5,11]],
  [[14,18],[13,18],[12,17],[11,16],[10,16],[9,15],[8,14],[7,13],[6,13],[5,12],[5,12],[5,11]],
  [[14,18],[12,18],[11,17],[10,16],[9,15],[8,15],[7,14],[6,13],[5,12],[5,12],[5,11]],
  [[14,18],[12,18],[11,17],[10,16],[9,15],[8,14],[7,14],[6,13],[5,12],[5,11]],
  [[14,18],[12,18],[10,17],[9,16],[8,15],[7,14],[6,13],[5,12],[5,11]],
  [[14,18],[12,18],[10,17],[9,16],[7,15],[6,14],[5,13],[5,11]],
  [[14,18],[12,18],[10,17],[8,16],[6,15],[5,13],[5,11]],
];
function thigh(dst,side,m){
  const lit=side<0;
  const row=(left,y,p)=>line(dst,side<0?left:40-left,y,p,-side);
  for(const [j,[a,b]] of outlines[m.h].entries()){
    const y=m.waistY+3+j;
    const left=a-(m.load===2&&y===44?1:0);
    const n=b-left+1;
    const shadow=j>2&&m.h<4?'bc':'bb';
    const pat=lit?'b'+'a'.repeat(n-3)+shadow:'cb'+'a'.repeat(n-4)+'bc';
    row(left,y,pat);
  }
  row(5,46,lit?'baaaabc':'cbaaabc');
  row(5,47,lit?'baabbc':'cbaabc');row(6,48,lit?'bbcc':'bccd');
  if(m.h>4){row(9,46,lit?'bbc':'bcd');row(10,45,'bc');}
  if(!lit && m.h===0 && m.r===1)row(10,36,'b');
  if(!lit && m.spray===2)row(9,42,'c');
}
function hips(dst,m){
  const y=m.waistY,x=20;
  // 八档腿形之上单独塑造压低、展开、回弹三种承重轮廓。
  const settled=m.load>0;
  for(const side of [-1,1]){
    const row=(i,w,a,b)=>line(dst,x+side*w,y+i,side<0?a:b,-side);
    row(0,5,'bbbaac','bcbaac');row(1,6,'baaaaab','bbaaaab');
    row(2,7,'baafaaaa','cbaaaaaa');row(3,7,'baaaaaaa','bbaaaaaa');
    row(4,7,'aaaaaaab','baaaaaab');row(5,7,'aaaaaaab','baaaaaab');
    row(6,7,'baaaaaab','baaaaaab');row(7,6,'baaaabb','bbaaabb');
    row(8,5,'bbbbcd','bbcbcd');row(9,4,'bccdd','bccdd');
    if(m.h>=4){row(4,8,'baaa','cbaa');row(5,8,'baaa','cbaa');row(6,8,'bbaa','cbba');}
    if(settled){row(6,9,'bbaa','cbba');row(7,8,'bbaa','cbba');row(8,7,'cbbb','cbbb');}
  }
  line(dst,20+m.bend,y+1,'b');line(dst,20,y+6,'c');line(dst,19,y+8,'cdc');line(dst,19,y+9,'ded');
  if(m.load===2){line(dst,14,y+9,'ccb');line(dst,24,y+9,'bcc');}
}
function contact(dst){
  // 低分辨率实色遮挡。由腰胯层逐行遮住，图案固定到前景。
  stamp(dst,19,39,['SST','TTU','SST','TUS','STT','TSS','SSR','RSR','SRS','RRR']);
  line(dst,18,49,'SRRRS');
}
const water=[
 [[17,46,'ns'],[22,46,'sn'],[19,47,'s'],[21,47,'s']],
 [[15,44,'sn'],[16,45,'s'],[23,45,'ns'],[25,44,'s'],[18,47,'s']],
 [[12,42,'n'],[13,43,'so'],[15,46,'n'],[26,43,'s'],[27,42,'no'],[24,46,'s']],
 [[9,42,'sn'],[11,44,'o'],[13,48,'s'],[29,44,'sn'],[31,42,'s'],[27,48,'s']],
 [[6,46,'s'],[7,47,'o'],[11,50,'s'],[33,47,'sn'],[30,50,'s']],
 [[4,50,'s'],[9,52,'o'],[35,51,'s'],[33,52,'o']],
];
const impact=[
 [[5,28,'G'],[35,27,'G']],
 [[3,28,'B'],[4,29,'H'],[36,29,'H'],[37,28,'B'],[9,12,'b'],[30,9,'b']],
 [[3,30,'H'],[4,31,'I'],[36,30,'I'],[37,29,'H'],[8,10,'gbg'],[9,11,'b'],[29,6,'gbg'],[30,7,'b']],
 [[7,8,'gbg'],[8,9,'b'],[30,5,'gbg'],[31,6,'b'],[34,10,'b']],
 [[7,7,'b'],[32,4,'g']],
];
export function frame(i){
  const m=state(i),layers=names.map(plane);
  const [left,right,base,cover,la,ra,torso,legL,legR,head,tuft,pelvis,fx,marks]=layers;
  curl(left,-1,m);curl(right,1,m);
  base.set(facing(i%15).layers[3]);contact(cover);
  arm(la,-1,m);arm(ra,1,m);back(torso,m);
  if(m.load===1&&m.spray===0)line(ra,28,30,'c');
  thigh(legL,-1,m);thigh(legR,1,m);rearHead(head,tuft,m);hips(pelvis,m);
  if(m.spray>=0)for(const [x,y,p] of water[m.spray])line(fx,x,y,p);
  if(m.accent>=0)for(const [x,y,p] of impact[m.accent])line(marks,x,y,p);
  return {m,layers,pixels:over(layers),hero:over(single.map(j=>layers[j]))};
}
