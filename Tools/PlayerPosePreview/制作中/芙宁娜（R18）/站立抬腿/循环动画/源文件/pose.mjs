import {plane,over,line} from './ink.mjs';
import {pose,hit} from './timing.mjs';
import {drawFurina} from './furina.mjs';
import {drawPartner} from './partner.mjs';

// 从后至前。以独立英文键控制显隐，显示名和排序都写进 ORA。
export const parts={
    farArm:'男_远臂',left:'芙_画面左长卷',right:'芙_画面右长卷',farLeg:'男_远腿',
    body:'男_颈背',profile:'男_侧脸',belly:'男_腹部',join:'男_下身',nearLeg:'男_近腿',
    upperArm:'男_上臂',back:'芙_耳后短卷',standing:'芙_支撑腿',waist:'芙_腰髋',
    reach:'芙_扶胸手臂',free:'芙_垂手',chest:'芙_胸肩',onShoulder:'男_扶肩手',
    rim:'接触_前缘',thigh:'芙_抬腿大腿',forearm:'男_托膝前臂',shin:'芙_小腿与脚',
    grip:'男_托膝手',face:'芙_面部',fringe:'芙_刘海侧卷',loop:'芙_环形呆毛',spray:'特效_飞溅'
};
export const keys=Object.keys(parts);
export const label=i=>String(i).padStart(2,'0');
export const name=k=>label(keys.indexOf(k)+1)+'_'+parts[k];
export const soloKeys=keys.filter(k=>parts[k].startsWith('芙_'));
export const merge=(p,order=keys)=>over(order.map(k=>p[k]));

// 以落定那一刻的坐标发出，两组液滴随后脱离人物独立下落。
const droplets=[
    [[-2,0,'sn'],[-1,1,'os'],[1,1,'s']],
    [[-4,-1,'ns'],[-3,0,'o'],[-2,2,'sn'],[1,2,'ns'],[2,3,'s']],
    [[-6,-1,'sn'],[-5,0,'o'],[-3,3,'n'],[-2,4,'s'],[3,3,'ns'],[4,4,'o']],
    [[-8,0,'n'],[-8,1,'o'],[-4,5,'sn'],[5,5,'n'],[5,6,'o'],[0,4,'s']],
    [[-10,2,'sn'],[-5,7,'o'],[6,7,'s'],[0,6,'n'],[0,7,'o']],
    [[-12,6,'s'],[-6,10,'s'],[7,10,'o'],[-1,9,'s']],
    [[-2,12,'o']]
];
const origin=pose(hit);
// 斜线交汇处的手绘补格，落在对应的实际部件上，单人稿也沿用。
function finishEdges(p,a){
    if(a.i===5)line(p.farLeg,28,44,'S');
    if(a.i===8||a.i===9){
        line(p.reach,26,23,'b');line(p.reach,27,24,'b');
    }
    if(a.i===11)line(p.farArm,26,23,'R');
    if(a.i===15){line(p.belly,24,36,'T');line(p.join,25,37,'S');}
}
export function frame(i){
    const a=pose(i),p=Object.fromEntries(keys.map(k=>[k,plane()]));
    drawFurina(p,a); drawPartner(p,a); finishEdges(p,a);
    const base=merge(p),solo=merge(p,soloKeys);
    if(a.splash>=0&&a.splash<droplets.length){
        for(const [x,y,c] of droplets[a.splash])line(p.spray,origin.rimX+x,origin.rimY+1+y,c);
    }
    return {a,p,base,solo,im:merge(p)};
}
