import {W, dot, line, stroke, patch, place, step, male} from './ink.mjs';

// 侧身稿的脚底不动。膝弯和髋部分别跟随受力，颈背接到延迟转动的头部。
function section(dest,id,joints,trim=0) {
    const src=male[id-1];
    for(let k=1;k<joints.length;k++) {
        const [r0,x0,d0]=joints[k-1],[r1,x1,d1]=joints[k];
        for(let j=r0+d0+(k>1?1:0);j<=r1+d1;j++) {
            const t=(j-r0-d0)/(r1+d1-r0-d0),r=step(r0,r1,t),x=step(x0,x1,t);
            for(let i=0;i<W;i++) {
                const color=src[r*W+i];
                if(!color)continue;
                const front=trim&&i>18?Math.min(trim,Math.round((i-18)/4)):0;
                // 用原背部阴影重新收窄侧腰，给脚尖留出空隙。
                const back=id===3?Math.round(6*Math.max(0,Math.min(1,(18-i)/9,(r-14)/7,(38-r)/7))):0;
                dot(dest,x+i+back-front,j,color);
            }
        }
    }
}
function mass(p,a) {
    const sx=2+a.maleShoulder, sy=a.maleY, hip=2+a.mx;
    const hx=a.maleHead,hy=a.maleNod;
    place(p.profile,male[3],hx,hy);
    const waist=step(sx,hip,.72);
    section(p.body,3,[[14,hx,hy],[20,sx,sy],[25,sx,sy],[31,waist,a.my],[36,hip,a.my],[42,hip,a.my]],2);
    section(p.belly,5,[[26,sx,sy],[30,waist,a.my],[36,hip,a.my]],2);
    for(const near of [false,true]) {
        // 近腿在左，后脚从右侧露出。双膝各自折向脚踝，保持三格以上的脚尖间距。
        const anchor=hip+(near?-4:5), knee=(near?-1:9)+a.bend;
        const foot=near?0:12;
        section(near?p.nearLeg:p.farLeg,near?7:2,[[35,anchor,a.my],[39,anchor,a.my],[45,knee,0],
            [48,step(knee,foot,.35),0],[52,foot,0],[55,foot,0]]);
    }
}
function support(p,a) {
    // 远臂在长发与躯干后面。指尖在上臂外缘单独收口，随肩移动。
    const sx=18+a.maleShoulder, sy=21+a.maleY, hand=a.chestX+7, shoulder=a.chestY+2;
    for(let x=sx;x<=hand+1;x++){
        const t=(x-sx)/(hand+1-sx);
        const y=step(sy,shoulder,t)+Math.round(2*Math.sin(Math.PI*t));
        stroke(p.farArm,x,y-1,t>.65?'RSST':'RRSSS');
    }
    patch(p.onShoulder,hand,shoulder-1,[[0,'PQ'],[0,'QRS'],[1,'SR'],[0,'RRS'],[1,'S']]);
    // 近臂绕到抬腿下方，上臂在胫骨之后，前臂在大腿之前。
    const {kx,ky,elbowX:ex,elbowY:ey}=a;
    const top=19+a.maleY, start=15+a.maleShoulder;
    for(let y=top;y<=ey;y++){
        const x=step(start,ex,(y-top)/(ey-top));
        const s=y===top?'RQQR':y===top+1?'RQPPQR':y<top+5?'RQQPQQS':y<ey-1?'RQQQRS':'RQQRS';
        line(p.upperArm,x-Math.floor(s.length/2),y,s);
    }
    for(let x=ex-1;x<=kx+2;x++){
        const t=(x-ex)/(kx+2-ex);
        const c=step(ey,ky+3,t)+Math.round(Math.sin(t*Math.PI)*.75);
        const s=t<.1?'QQRS':t<.6?'QQQRS':t<.92?'QQRS':'QRS';
        stroke(p.forearm,x,c-1,s);
    }
    const finger=a.press?'SQR':'RQR';
    patch(p.grip,kx+1,ky-1,[[0,'QR'],[0,'RQQ'],[1,finger],[0,'SQRR'],[0,'QQS'],[-1,'QRS'],[-1,'RRS']]);
}
function overlap(p,a) {
    // 两侧的相对距离从 10 格收至 2 格。遮挡交给髋、大腿和前缘，不缩放图块。
    const {rootX:x,rootY:y,rimX:u,rimY:v}=a;
    patch(p.join,x,y-2,[[-2,'STU'],[-2,'STUS'],[-2,'TUVX'],[-1,'TRSX'],[0,'RST'],[1,'ST']]);
    line(p.join,x,y-2,'UTS');
    for(let j=x+1;j<=u+2;j++){
        const c=step(y,v,(j-x)/(u-x));
        const s=j===x+1?'VXV':j>=u-1?'XYV':'YZXS';
        stroke(p.join,j,c-1,s);
    }
    // 抬腿遮住上沿，左侧腰线与接触面之间仍有一条连续的前景色带。
    for(let j=x+1;j<u;j++) {
        const cy=step(y,v,(j-x)/(u-x));
        const s=j===x+1?'VXV':j>=u-1?'XYV':(j-x)%3===0?'ZYX':'YXS';
        stroke(p.rim,j,cy-1,s);
    }
    if(a.press)patch(p.rim,u-1,v-1,[[0,'dcb'],[0,'je'],[0,'dc']]);
    else patch(p.rim,u,v-1,[[0,'c'],[0,'jd'],[0,'dc']]);
}
export function drawPartner(p,a) {mass(p,a);support(p,a);overlap(p,a);}
