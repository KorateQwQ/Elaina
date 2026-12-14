import {head as frontHead} from '../../../骑乘位/动作底稿/源文件/furina.mjs';
import {line,stroke,patch,place,step,portrait,PW,layers} from './ink.mjs';

// 沿用用户原图的环形呆毛、后发和脸缘。额前不做角度采样，只在转头时错一格眼线。
function head(p,a) {
    const [back,face,fringe,tuft]=Array.from({length:4},portrait);
    frontHead(back,face,fringe,tuft,{head:0,tilt:0,lid:a.lid});
    const dx=a.headX-20,dy=a.headY;
    if(a.tilt && a.lid){
        for(let y=17;y<=21;y++)for(let x=21;x<=24;x++)face[y*PW+x]=face[(y+1)*PW+x];
    }
    place(p.back,back,dx,dy,PW);
    place(p.face,face,dx,dy,PW);
    place(p.fringe,fringe,dx,dy,PW);
    const spring=a.spring || (a.i===3?1:0);
    place(p.loop,tuft,dx+spring,dy,PW);
    if(spring)line(p.loop,dx+18,dy+9,'BC');
    if(a.lid) {
        line(p.face,dx+16,21+dy,'g');line(p.face,dx+23,22+dy-a.tilt,'g');
        if(a.lid===2)line(p.face,dx+16,22+dy,'gg');
    }
}

function lock(dest,a,right) {
    const hair=layers[right?0:1];
    const first=right?22:21,end=right?42:43;
    // 中段从肩后绕过，左束卷尖落在两人间，右束从手腕外侧回卷。
    const origin=a.headX-20, offset=right?a.right:a.left;
    const middle=right?15+offset:20+offset;
    const tip=(right?15:22)+offset;
    const rootY=first+a.headY, tipY=end+(right?1:3)+a.lagY;
    for(let y=rootY;y<=tipY;y++) {
        let sy;
        if(y<=rootY+5)sy=first+y-rootY;
        else if(y>=tipY-6)sy=end+y-tipY;
        else sy=step(first+5,end-6,(y-rootY-5)/(tipY-6-rootY-5));
        const dx=sy<33?step(origin,middle,(sy-first-3)/(30-first-3)):step(middle,tip,(sy-33)/5);
        place(dest,hair,dx,y-sy,PW,sy,sy);
    }
}

// 颈部以脸缘定位。肩线正对观察者，腰部在肩和髋之间逐行过渡。
function trunk(p,a) {
    const {chestX:x,chestY:y,hipX:u,hipY:v,headX:h,chin}=a;
    for(let j=chin;j<=y+1;j++)line(p.chest,step(h,x,(j-chin)/(y-chin+1))-2,j,j===chin+1?'ceedd':'bcdbb');
    patch(p.chest,x,y,[[-5,'cbbbaababbc'],[-5,'baaaaaaaaab'],[-5,'baaaaaaaaab'],[-5,'caaaaaaaaab'],
        [-5,'cbhgaaaahab'],[-5,'cbaaaaaaabb'],[-4,'bbcaaacbb']]);
    // 保留原正面腰宽。原立绘第七层的中心色块贯穿到骨盆。
    const middle=step(x,u,.45);
    for(let j=y+5;j<v-2;j++){
        const c=step(x,u,(j-y-4)/(v-y-6));
        place(p.waist,layers[6],c-21,j-33,PW,33,33);
        line(p.waist,c-4,j,'ba');line(p.waist,c+3,j,'ab');
        if(j===y+6)line(p.waist,c-4,j,'cb');
    }
    line(p.waist,middle-1,v-4,'b');
    line(p.chest,h-2,chin+1,'ceedd');
    patch(p.waist,u,v-3,[[-4,'baaaaaaab'],[-5,'baaaaaaaaab'],[-5,'baaaaaaaaab'],
        [-6,'cbbaaaaaaaaab'],[-5,'cbbaaaaaaabb'],[-4,'cbbaaaaabb'],[-2,'cbaaabb']]);
    line(p.waist,u-2,v+1,a.press===2?'dcb':'cba');
}
function supportingLeg(p,a) {
    const {hipX:x,hipY:y,kneeX:k,footX:f}=a;
    const root=x+3;
    for(let j=y-2;j<=46;j++){
        const t=(j-y-2)/(46-y-2);
        const c=step(root,k,t);
        const s=j<=y+2?'cbaaaab':j<44?'baaaab':j<46?'baaab':'baab';
        line(p.standing,c-Math.floor(s.length/2),j,s);
    }
    for(let j=47;j<=52;j++){
        const c=step(k,f,(j-47)/5);
        line(p.standing,c-1,j,['bab','baab','baab','baa','bab','ba'][j-47]);
    }
    patch(p.standing,f,53,[[-1,'ba'],[-1,'baa'],[-2,'cbaab']]);
}
function liftedLeg(p,a) {
    const {kx:x,ky:y,hipX:u,hipY:v}=a;
    // 大腿根在腹部之前。膝面和胫骨单独成层，让托膝的前臂穿在两者之间。
    const low=v;
    for(let j=y-1;j<=low;j++){
        const t=(j-y)/(low-y);
        const c=step(x,u-4,t);
        let s=t<0?'bab':t<.18?'baaab':t<.42?'cbaaab':t<.76?'cbaaaab':t<.94?'cbaaab':'cbbbc';
        if(j===y+4)s='dcbaab';
        if(j===y+5)s='cbaaaab';
        line(p.thigh,c-Math.floor(s.length/2),j,s);
    }
    const ax=a.ankleX, ay=a.ankleY;
    line(p.shin,x-2,y+2,'cbba');
    for(let j=ax;j<=x+1;j++){
        const t=(j-ax)/(x-ax);
        const c=step(ay,y,t);
        const s=t<.2?'ab':t<.4?'aab':t<.78?'baab':t<1?'baabc':'bab';
        stroke(p.shin,j,c-Math.floor(s.length/2),s);
    }
    line(p.shin,x-1,y-2,'bb');line(p.shin,x-1,y-1,'aa');
    patch(p.shin,ax,ay-3,[[-5,'b'],[-5,a.ankle<0?'cab':'ca'],[-4,'baab'],[-3,'baaab'],[-2,'cabb'],[-1,'cb']]);
}
function arms(p,a) {
    const {chestX:x,chestY:y,wristX:u,wristY:v}=a;
    // 右手搭在对方前胸，手背与指尖用亮肤色留在对方下颌下方。
    const px=20+a.maleShoulder,py=21+Math.min(0,a.maleY);
    for(let j=px+2;j<=x-4;j++){
        const t=(j-px-2)/(x-4-px-2);
        const h=step(py+2,y+2,t)+Math.round(Math.sin(t*Math.PI));
        stroke(p.reach,j,h-1,t>.65?'bbcd':'abc');
    }
    patch(p.reach,px,py,[[0,'ab'],[0,'baa'],[1,'aab'],[2,'bc']]);
    const elbow=x+6;
    for(let j=y;j<v;j++) {
        const c=j<=y+6?step(x+5,elbow,(j-y)/6):step(elbow,u,(j-y-6)/(v-y-6));
        const s=j===y?'bb':j<=y+2?'aab':j<=y+6?'bab':j===y+7?'cab':'ba';
        line(p.free,c-1,j,s);
    }
    if(a.i===4)line(p.free,42,28,'b');
    patch(p.free,u,v,[[-1,'baa'],[0,'aab'],[0,'cab'],[0,'bc']]);
}
export function drawFurina(p,a) {
    head(p,a); lock(p.left,a,false); lock(p.right,a,true);
    trunk(p,a); supportingLeg(p,a); liftedLeg(p,a); arms(p,a);
}
