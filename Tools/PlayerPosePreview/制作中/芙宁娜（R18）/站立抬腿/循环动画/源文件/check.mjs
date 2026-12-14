import assert from 'node:assert/strict';
import {W,H,N,ink,layers,PW} from './ink.mjs';
import {keys,soloKeys,frame,merge} from './pose.mjs';
import {count,delays,hit} from './timing.mjs';

const opaque=p=>[...p.keys()].filter(i=>p[i]);
const extent=p=>opaque(p).length;
const difference=(p,q)=>p.reduce((acc,c,i)=>acc+Number(c!==q[i]),0);
const row=(p,y)=>opaque(p).filter(i=>Math.floor(i/W)===y).map(i=>i%W);
const touch=(p,q)=>opaque(p).filter(i=>q[i]).length;
function connected(p,label) {
    const mask=new Set(opaque(p));
    assert(mask.size>0,label+' 空图层');
    const q=[mask.values().next().value];mask.delete(q[0]);
    for(const i of q)for(const d of [-W-1,-W,1-W,-1,1,W-1,W,W+1]){
        if(Math.abs(i%W-(i+d)%W)<=1&&mask.delete(i+d))q.push(i+d);
    }
    assert.equal(mask.size,0,label+' 部件断开');
}
function shell(p,label) {
    connected(p,label);
    for(let i=0;i<N;i++){
        if(p[i])assert(i%W>0&&i%W<W-1&&i>=W,label+' 非脚底越界');
        if(!p[i]&&p[i-W]&&p[i+W]&&p[i-1]&&p[i+1])throw Error(label+' 单格透底 '+[i%W,Math.floor(i/W)]);
    }
}
function face(p,a,im) {
    const dx=a.headX-20,dy=a.headY;
    for(let y=10;y<17;y++)for(let x=0;x<PW;x++){
        const px=layers[9][y*PW+x];
        if(px)assert.equal(im[(y+dy)*W+x+dx],px,'发冠变化');
    }
    for(let y=0;y<H;y++){
        const male=row(p.profile,y),female=row(p.fringe,y);
        if(male.length&&female.length)assert(male.at(-1)+1<female[0],'侧脸与前发相撞');
    }
    for(const c of [ink.u,ink.w])assert.equal(opaque(p.face).some(i=>im[i]===c),a.lid!==2,'睁眼时保留双瞳');
    for(let x=a.headX-1;x<=a.headX+2;x++)assert([ink.a,ink.b].includes(im[a.chin*W+x]),'下巴点色');
    assert.equal(im[(a.chin+1)*W+a.headX],ink.e,'颈部暖影');
    assert(a.chestY-a.chin>=1&&a.chestY-a.chin<=3);
}
function legLength(p,a) {
    // 两条腿都从髋内同一排量到踝部，脚尖不计入腿长。
    const y=a.hipY-2;
    const length=([x0,y0],[x1,y1],[x2,y2])=>Math.hypot(x0-x1,y0-y1)+Math.hypot(x1-x2,y1-y2);
    const lifted=[[a.hipX-4,y],[a.kx,a.ky],[a.ankleX,a.ankleY]];
    const planted=[[a.hipX+3,y],[a.kneeX,46],[a.footX,53]];
    for(const [joints,keys] of [[lifted,['thigh','shin','shin']],[planted,['standing','standing','standing']]]){
        for(const [j,[x,jy]] of joints.entries())assert(p[keys[j]][jy*W+x],'关节偏离轮廓 '+[a.i+1,x,jy]);
    }
    const d=length(...lifted)-length(...planted);
    assert(Math.abs(d)<1.5,'两腿长度不符 '+[a.i+1,d]);
    const tip=a.ankleY-3;
    assert(row(p.shin,tip)[0]<row(merge(p,['body','upperArm']),tip)[0],'抬脚轮廓消失');
}
function hands(p,a,im,solo) {
    const armKeys=['reach','free','onShoulder','grip','forearm'];
    const noArms=merge(p,keys.filter(k=>!armKeys.includes(k)));
    const noSolo=merge(p,soloKeys.filter(k=>!armKeys.includes(k)));
    const visible=(key,i)=>im[i]===p[key][i]&&im[i]!==noArms[i];
    const support=opaque(p.reach).filter(i=>i%W<=22+a.maleShoulder&&Math.floor(i/W)<24);
    assert(support.filter(i=>visible('reach',i)&&solo[i]!==noSolo[i]&&im[i]===solo[i]).length>=6,'扶胸手消失');
    for(let y=a.wristY-1;y<=a.wristY+3;y++){
        const palm=row(p.free,y);assert(palm.length>=2);
        for(const x of palm){
            const i=y*W+x;
            assert(visible('free',i)&&solo[i]!==noSolo[i]&&im[i]===solo[i],'垂手被遮挡');
        }
    }
    for(const [k,min] of [['grip',12],['onShoulder',8]]){
        assert(opaque(p[k]).filter(i=>visible(k,i)).length>=min,k+' 掌形丢失');
    }
    assert(touch(p.farArm,p.onShoulder)>=6&&touch(p.onShoulder,p.free)>0);
    assert(touch(p.grip,p.forearm)>=6&&touch(p.thigh,p.grip)>=12&&touch(p.shin,p.grip)>=3);
    assert(touch(p.free,p.chest)>0&&touch(p.reach,p.chest)>0);
    for(const k of armKeys)assert.equal(touch(p.spray,p[k]),0,'飞溅遮手');
    for(const i of opaque(p.spray))for(const [x,y] of [[a.kneeX,46],[a.kx,a.ky],[a.elbowX,a.elbowY]]){
        assert(Math.hypot(x-i%W,y-Math.floor(i/W))>2,'飞溅压住关节');
    }
}
export function check(frames){
    assert.equal(count,16);assert.equal(delays.reduce((s,t)=>s+t)*10,1000);
    assert.equal(new Set(frames.map(f=>f.im.toString('base64'))).size,count);
    assert(frame(count).im.equals(frames[0].im)&&frame(-1).im.equals(frames.at(-1).im));
    const changes=[],gaps=[],areas=[];
    for(const {p,a,base,solo,im} of frames){
        const n=a.i+1,next=frames[n%count];
        const gap=a.rimX-a.rootX;gaps.push(gap);
        assert(gap>0 && touch(p.join,p.rim)>0);
        for(let x=a.rootX;x<=a.rimX;x++)assert(base[a.rimY*W+x],'接触线断开 '+n);
        assert.equal(p.spray.some(Boolean),a.i>=hit&&a.i<=hit+6);
        for(const k of keys.slice(0,-1))connected(p[k],n+' '+k);
        shell(base,n+' 合成');shell(solo,n+' 单人');
        for(const k of ['standing','nearLeg','farLeg']){
            const feet=p[k].subarray(52*W);
            assert(feet.some(Boolean)&&feet.equals(frames[0].p[k].subarray(52*W)),k+' 脚底滑动');
        }
        const nearToe=row(p.nearLeg,55).at(-1), farToe=row(p.farLeg,55).at(-1);
        assert(farToe-nearToe>=3&&farToe<row(p.standing,55)[0],'后脚被挡住');
        connected(merge(p,['standing','thigh','shin','waist','chest','reach','free','face']),n+' 去发后单人');
        assert(touch(p.waist,p.standing)>25&&touch(p.thigh,p.shin)>0&&touch(p.waist,p.thigh)>0);
        assert.equal(row(p.waist,a.hipY).length,13);
        assert.equal(row(p.waist,a.hipY-4).length,9);
        assert(a.hipY-a.chestY>=12&&a.hipY-a.chestY<=14);
        assert.equal(row(p.chest,a.chestY+4).filter(x=>p.chest[(a.chestY+4)*W+x]===ink.h).length,2);
        legLength(p,a);face(p,a,im);hands(p,a,im,solo);
        const d=difference(base,next.base); changes.push(d);
        areas.push(extent(solo));
        if(n>=10&&n<count)assert(Math.abs(next.a.kx-a.kx)<=1&&Math.abs(next.a.ky-a.ky)<=1);
    }
    assert.deepEqual(gaps.slice(0,6),[10,10,7,2,2,2]);
    assert(gaps.slice(8).every((v,i)=>v>=gaps[7+i]));
    assert(changes.at(-1)<60&&changes[hit-1]===Math.max(...changes));
    assert.deepEqual(frames.slice(3,6).map(f=>f.a.headY),[-1,0,2]);
    console.log('单人像素数',Math.min(...areas),Math.max(...areas),'首尾变化',changes.at(-1),'快速段变化',changes[hit-1]);
}
