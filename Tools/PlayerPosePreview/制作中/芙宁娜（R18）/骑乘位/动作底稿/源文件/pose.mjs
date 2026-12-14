import {copy, plane, over, line} from './pixels.mjs';
import {head, curls, trunk} from './furina.mjs';
export const names=['00a_画面右长卷','00b_画面左长卷','00c_耳后短卷','01_远景','02_支撑腿','02b_画面右腿','03_前景','04_腰腹','04a_画面左臂','04b_画面右臂','05_胸肩','08_头部','09_刘海与侧卷','10_环形呆毛','11_飞溅'];
// 以百分之一秒标记曝光时长。肩、头与两侧发梢有不同的落点，动作在高位仍保持接触。
//    时间  髋  肩  头  头偏 眼  转肩   左卷    右卷     水滴
const keys=[
    [ 9,   0,  1,  1,  1, 0,  0, [0,1], [0, 0], -1], // 提起后收住
    [11,   0,  0,  0,  1, 0,  0, [0,0], [0, 1], -1], // 预备
    [ 3,   3,  2,  1,  0, 1,  0, [1,-1],[0,-1], -1], // 唯一下行中间帧
    [ 4,   7,  6,  4, -1, 2, -1, [1,-2],[1,-2],  0], // 髋先落定
    [ 5,   7,  7,  7, -1, 2, -1, [1,-2],[1,-1],  1],
    [ 5,   7,  7,  8, -1, 2,  0, [2,-1],[2,-2],  2], // 低头压住
    [ 6,   6,  6,  7, -1, 1,  0, [1,0], [2,-1],  3], // 一格回弹
    [ 7,   7,  6,  6,  0, 1,  0, [1,1], [1, 0],  4],
    [ 9,   7,  7,  7,  0, 0,  0, [0,0], [0, 1],  5], // 稳住再起身
    [ 5,   6,  7,  7,  0, 0,  0, [0,0], [1, 0], -1],
    [ 6,   5,  6,  6,  0, 0,  1, [1,1], [1, 0], -1],
    [ 6,   4,  5,  6,  1, 0,  1, [1,1], [0, 1], -1],
    [ 7,   3,  4,  5,  1, 0,  1, [1,0], [1, 1], -1],
    [ 7,   2,  3,  4,  1, 0,  0, [0,1], [1, 1], -1],
    [ 8,   1,  2,  2,  1, 0,  0, [0,1], [0, 1], -1]
];
export const count=keys.length;
export const delays=keys.map(k=>k[0]);
export const keyFrame=1;
export function pose(i){
    i%=count;
    const [delay,hip,shoulder,head,tilt,lid,turn,left,right,spray]=keys[i];
    return {i,delay,hip,shoulder,head,tilt,lid,turn,left,right,handY:34+hip,spray};
}

// 所有手绘行从画面左侧开始。另一侧沿 x=20 转向，受光面稍收窄。
function half(dst,side,x,y,colors){
    if(side>0)line(dst,40-x,y,colors,-1);
    else line(dst,x,y,colors);
}
// 屈膝逐格画稿。每档都重新定大腿内外轮廓。膝盖在 y=46，最下沿在 y=48。
const thighs=[
    [[15,'baba'],[13,'baaaab'],[12,'baaaaab'],[11,'baaaaaab'],[10,'baaaaaabc'],[9,'baaaaabc'],[8,'baaaaabc'],[7,'baaaaabc'],[6,'baaaaabc'],[5,'baaaaabc'],[4,'baaaaabc'],[4,'baaaaac'],[4,'baaabc'],[5,'bbbc']],
    [[15,'baba'],[13,'baaaab'],[11,'baaaaaab'],[10,'baaaaaaab'],[9,'baaaaaaabc'],[8,'baaaaaabc'],[7,'baaaaaabc'],[6,'baaaaaabc'],[5,'baaaaaabc'],[4,'baaaaabc'],[4,'baaaaac'],[4,'baaabc'],[5,'bbbc']],
    [[15,'baba'],[12,'baaaaab'],[10,'baaaaaaab'],[9,'baaaaaaaab'],[8,'baaaaaaaabc'],[7,'baaaaaaabc'],[6,'baaaaaaabc'],[5,'baaaaaaabc'],[4,'baaaaaabc'],[4,'baaaabc'],[4,'baaabc'],[5,'bbbc']],
    [[15,'baba'],[12,'baaaaab'],[10,'baaaaaaab'],[8,'baaaaaaaaab'],[7,'baaaaaaaaabc'],[6,'baaaaaaaabc'],[5,'baaaaaaabc'],[4,'baaaaaaabc'],[4,'baaaaabc'],[4,'baaabc'],[5,'bbbc']],
    [[14,'baaba'],[11,'baaaaaab'],[9,'baaaaaaaab'],[7,'baaaaaaaaaab'],[6,'baaaaaaaaabbc'],[5,'baaaaaaaaabc'],[4,'baaaaaaaabc'],[4,'baaaaabbc'],[4,'baaabc'],[5,'bbbc']],
    [[14,'baaba'],[10,'baaaaaaab'],[8,'baaaaaaaaab'],[6,'baaaaaaaaaaab'],[5,'baaaaaaaaaabbc'],[4,'baaaaaaaaabbc'],[4,'baaaaaabccc'],[4,'baaabbc'],[5,'bbbc']],
    [[14,'baaba'],[10,'baaaaaaab'],[7,'baaaaaaaaaab'],[5,'baaaaaaaaaaaab'],[4,'baaaaaaaaaaabbc'],[4,'baaaaaaaabbbc'],[4,'baaabbbccc'],[5,'bbbc']],
    [[14,'baaba'],[9,'baaaaaaaab'],[6,'baaaaaaaaaaab'],[4,'baaaaaaaaaaaaab'],[4,'baaaaaaaaaaabbc'],[4,'baaabbbbbbbcc'],[5,'bbbc']]
];
function leg(dst,side,m){
    const part=side<0?6:5;
    // 保留被躯干挡住的腿根，关掉上层仍是整条腿。
    copy(dst,part,-1,m.hip,36,38);
    thighs[m.hip].forEach(([x,colors],j)=>{
        const y=35+m.hip+j;
        const lit=side>0?colors.replace(/^ba/,'cb'):colors;
        half(dst,side,x,y,lit);
    });
    half(dst,side,6,45,side<0?'faa':'aaa');
    half(dst,side,5,47,side<0?'aab':'bab');
    half(dst,side,6,48,'bc');
    if(m.i===13 && side>0)half(dst,side,9,39,'b');
}

// 肘贴身，腕沿腰侧自然垂下。手臂在腰腹之前、胸肩之后，指尖向内收一格。
function arm(dst,side,m){
    const far=side>0;
    const y=25+m.shoulder;
    const shift=m.turn*side;
    const row=(x,v,live,shadow)=>half(dst,side,x,v,far?shadow:live);
    row(15-shift,y,  'baa','bcb');
    row(14-shift,y+1,'baab','cbbc');
    row(14-shift,y+2,'aab','bbc');
    row(14-shift,y+3,'aab','bbc');
    if(m.i===3&&side<0)row(12,y+3,'b','c');
    row(13-shift,y+4,'baac','cbbd');
    row(13-shift,y+5,'bac','bbc');
    row(13,y+6,'bac','bbd');
    const palm=m.handY;
    for(let v=y+7;v<palm-1;v++)row(13,v,'bac','bcd');
    row(13,palm-1,'bac','bbc');
    row(13,palm,  'aabc','babd');
    row(13,palm+1,'aac','abd');
    row(14,palm+2,'bc','cc');
}

// 前景沿用双人侧身稿的暖色，避免与芙宁娜的主肤色连成一块。
function partner(base,near,m){
    const abdomen=[[12,'SSSTTUUUT'],[11,'SRRSSTTTTT'],[10,'SRRRRSSSTTT'],[9,'SRRQQRRRSSST'],[8,'SRQQQQQRRRSSS'],[7,'SRQQQQQQQQRRRR'],[6,'SRQQQQQPPPPQQQQ'],[6,'RQQQQPPPPPPPPPP'],[5,'RQQQQPPPPPPPPPPP'],[5,'RQQQPPPPPPPPPPPP']];
    for(const side of [-1,1]){
        abdomen.forEach(([x,colors],j)=>half(base,side,x,46+j,colors));
        half(base,side,11,44,'SST');half(base,side,10,45,'RSSST');
        half(base,side,11,46,'RRSSS');half(base,side,12,47,'RRSS');
        half(base,side,10,47,'S');half(base,side,9,48,'S');
        half(base,side,15,45,'STTT');
    }
    line(base,19,54,'RSQ');line(base,20,55,'Q');
    // 高位直接相接，向下时被遮住的部分逐行增加。前景底部随承重收缩一格。
    const contact=40+m.hip;
    line(near,19,40,'XYV');line(near,19,41,'YZX');line(near,19,42,'VXU');
    for(let y=43;y<=48;y++)line(near,19,y,y<46?'RQS':'RRS');
    line(near,18,49,'TSRST');line(near,18,50,'STRSS');
    line(near,19,contact+1,m.hip===0?'YXV':'VXV');
    if(m.hip>=5)line(near,19,contact+2,'RSS');
    if(m.spray===0||m.spray===1){
        line(base,16,50,'SSRRRRRSS');line(base,17,51,'RRQQQRR');
        line(base,19,54,'PQP');line(base,19,55,'RSQ');
    }
}
// 两条主弧在落点左右分开，短支流比主滴迟一格离开。透明层可独立关闭。
const splash=[
    [[17,46,'ns'],[22,46,'sn'],[16,47,'s'],[24,47,'s'],[18,47,'o'],[22,47,'o']],
    [[14,44,'no'],[15,45,'sn'],[17,46,'s'],[23,46,'ns'],[25,45,'n'],[26,44,'s'],[22,48,'s']],
    [[11,42,'n'],[12,43,'so'],[14,46,'s'],[15,47,'n'],[27,43,'s'],[28,42,'no'],[25,46,'n'],[29,45,'s']],
    [[8,42,'n'],[8,43,'so'],[12,47,'n'],[13,48,'s'],[30,43,'sn'],[31,44,'o'],[27,47,'s'],[33,45,'n']],
    [[5,46,'n'],[5,47,'o'],[10,49,'s'],[33,46,'n'],[33,47,'so'],[29,49,'s'],[36,47,'n']],
    [[3,50,'s'],[8,52,'n'],[35,50,'s'],[31,52,'n']]
];
function droplets(dst,m){
    if(m.spray<0)return;
    for(const [x,y,marks] of splash[m.spray])line(dst,x,y,marks);
}

export function frame(i){
    const m=pose(i),layers=names.map(plane);
    const [right,left,back,base,legL,legR,near,waist,armL,armR,upper,face,fringe,tuft,fx]=layers;
    curls(right,left,m);head(back,face,fringe,tuft,m);
    partner(base,near,m);leg(legL,-1,m);leg(legR,1,m);trunk(waist,upper,m);
    arm(armL,-1,m);arm(armR,1,m);droplets(fx,m);
    return {m,layers,pixels:over(layers)};
}
