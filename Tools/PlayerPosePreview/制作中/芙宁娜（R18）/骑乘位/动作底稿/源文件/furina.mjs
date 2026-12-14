import {copy, line} from './pixels.mjs';

// 直接复用立绘 10 的发冠与呆毛、03 耳后短卷。左右鬓发在颧骨旁各收一格。
export function head(back,face,fringe,tuft,m){
    const dy=m.head;
    copy(tuft,10,0,dy,4,9);
    copy(back,3,0,dy);
    copy(fringe,10,0,dy,10,17);
    for(const y of [18,19]){
        copy(fringe,10,0,dy,y,y,0,19);
        copy(fringe,10,-1,dy,y,y,20,22);
        copy(fringe,10,0,dy,y,y,23,29);
    }
    copy(fringe,10,0,dy,20,27);
    line(fringe,25,19+dy,'C');line(fringe,25,20+dy,'C');line(fringe,25,21+dy,'B');
    line(fringe,15,20+dy,'B');
    // 向右站姿转正，保留额前暖影与下颌轮廓。眼白落在虹膜两侧，嘴部沿用肤色。
    copy(face,9,-1,dy);
    const row=(x,y,p)=>line(face,x,y+dy,p);
    row(20,16,'d');
    row(17,17,'aabcbaa');
    row(15,18,'cbcdedccbc');
    row(15,19,'cdkkkbbkkk');
    row(16,20,'blwvaazwb');
    row(16,21,'gbulaalwg');
    row(16,22,'bgaaaaagb');
    if(m.lid===1){
        row(16,19,'dcbdcbccd');row(16,20,'dkkkabkkk');row(16,21,'gbulaalwg');
    }else if(m.lid===2){
        row(16,19,'bccbabcbb');row(16,20,'bkcaaback');
        row(16,21,'ggkkabkkg');row(16,22,'bggaaaggb');
    }
    // 中心线只偏移一格，不旋转或缩放头部像素。
    if(m.tilt)for(const layer of [back,face,fringe,tuft]) {
        if(m.tilt>0)layer.copyWithin(1,0,layer.length-1);
        else layer.copyWithin(0,1);
    }
}

// 逐行沿用两束原画。两端保留原画，贴近屈膝时在长卷的中段收拢。
export function curls(right,left,m){
    for(const [dst,id,side,phase] of [[right,1,1,m.right],[left,2,-1,m.left]]){
        const far=id===1;
        const base=far?-1:0;
        const first=far?22:21, last=far?42:43;
        const [out,drop]=phase;
        const fold=Math.max(0,last+m.head+drop-47);
        const pleats=[32,29,35,30,34].slice(0,fold);
        if(drop===-2)pleats.push(31);
        copy(dst,id,base+m.tilt,m.head,first,26);
        copy(dst,id,base,m.head,27,27);
        for(let y=28;y<=last;y++){
            if ((y===33 && drop<0)||pleats.includes(y))continue;
            const dx=base+side*Math.min(out,Math.max(0,y-29));
            const dy=m.head+(y>=34?Math.max(-1,drop):0)-pleats.filter(v=>y>v).length;
            copy(dst,id,dx,dy,y,y);
            if(y===33 && drop===1)copy(dst,id,dx,dy+1,y,y);
        }

    }
}

// 站姿从侧面转为正面，保留立绘第 07 层亮肤块。腰两侧各加一格，逐行接入髋部。
export function trunk(waist,upper,m){
    const {shoulder:s,hip:h,head:t}=m;
    for(let y=32+s;y<35+h;y++){
        copy(waist,7,-1,y-33,33,33);
        line(waist,16,y,'ba');line(waist,23,y,'ab');
        if(y===32+s)line(waist,24,y,'c');
    }
    copy(waist,7,-1,h,35,38);
    line(waist,15,35+h,'ba');line(waist,23,35+h,'abc');
    line(waist,15,36+h,'ba');line(waist,23,36+h,'aab');
    line(waist,14,37+h,'ba');line(waist,24,37+h,'aab');
    line(waist,14,38+h,'bbaaaabaaaabb');
    line(waist,15,39+h,'cbaabjbaabc');
    line(waist,19,40+h,'cec');
    if(h>=1){
        line(waist,19,39+h,'djd');line(waist,18,40+h,'cdedc');
        if(h===4)line(waist,17,40+h,'bcdedcb');
        if(h>=5)line(waist,18,40+h,'cejed');
    }
    // 胸部只保留立绘的两格点色和断开的浅投影。第 29 行从 13 格收回 9 格。
    const x=16+m.turn;
    for(let y=24+t;y<=25+s;y++)line(upper,18+m.turn,y,'bcdbb');
    line(upper,x-1,25+s,'cbbbaababbc');
    line(upper,x-1,26+s,'baaaaaaaaab');
    line(upper,x-1,27+s,'baaaaaaaaab');
    line(upper,x-1,28+s,'cbaaaaaaabb');
    line(upper,x,29+s,'ahgaaaaha');
    line(upper,x,30+s,'baaaaaaab');
    line(upper,16,31+s,'bbcaaacbb');
    line(upper,18+m.tilt,24+t,'ceedb');
    if(s>t)line(upper,18+m.turn,25+t,'bddbb');
    if(m.turn)line(upper,20+m.turn*4,31+s,'c');
}
