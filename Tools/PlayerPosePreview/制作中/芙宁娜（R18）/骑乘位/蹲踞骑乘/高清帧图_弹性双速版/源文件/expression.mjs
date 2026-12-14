import {W,bound,ramp,mix} from '../../高清帧图_落定版/源文件/plates.mjs';

// 画稿 A 的头部局部坐标。两眼的透视、遮挡和睫毛厚度都不同。
// X、上睑外沿、睫毛内沿、下睑外沿、闭合线中轴、闭合线宽。
const left=[
  [294,326,330,343,330,1], [300,322,332,344,333,6], [308,317,330,345,334,10],
  [315,311,325,346,334,10.5], [322,304,319,347,333.5,10], [330,300,315,344,332,9.5],
  [338,298,311,341,330,8.8], [346,297,308,337,328,8.1], [354,297,307,331,325.5,7.2],
  [362,297,307,325,322,6.4], [370,296,306,323,318.5,5.5], [375,298,307,321,316,4.2],
  [380,303,307,320,313,3], [385,305,308,315,310,2], [394,307,308,309,307,0]
];
const right=[
  [460,294,295,296,295,0], [467,288,291,293,292,1.9], [474,274,286,293,290.9,3.2],
  [481,271,284,299,290.4,4.4], [488,267,280,297,290,5.4], [495,264,277,295,289.8,6.6],
  [503,269,278,296,290.8,7.3], [510,272,278,297,291.4,7.9], [519,274,279,299,292,8.1],
  [527,275,279,300,292,8.8], [534,277,280,300,291.4,9.2], [542,278,280,301,290,9.5],
  [550,280,282,299,288,8.6], [556,281,284,294,286,6.5], [564,283,285,292,285,1]
];

// 分段三次，避免闭眼时的线稿在控制点处出现折角。
function sections(points){
  const result=[];
  for(let i=1;i<points.length;i++){
    const a=points[i-1],b=points[i],p=points[Math.max(0,i-2)],q=points[Math.min(i+1,points.length-1)];
    const width=b[0]-a[0];
    for(let x=a[0];x<b[0];x++){
      const t=(x-a[0])/width;
      result.push([x,...a.slice(1).map((v,k)=>{
        const j=k+1,da=(b[j]-p[j])/(b[0]-p[0]),db=(q[j]-v)/(q[0]-a[0]);
        return mix(v,b[j],t*t*(3-2*t))+t*(1-t)*width*((1-t)*da-t*db);
      })]);
    }
  }
  return result;
}
const eyes=[sections(left),sections(right)];
const at=(x,y,pad)=>4*((y+pad)*W+x);
const bell=(x,y)=>Math.exp(-x*x-y*y);
function tint(buf,j,color,opacity){
  for(let c=0;c<3;c++)buf[j+c]=Math.round(mix(buf[j+c],color[c],opacity));
}

function brows({data,pad},buf,paint,t){
  for(const [cx,cy,span] of [[346,262,22],[477,240,12]]){
    for(let x=cx-span;x<=cx+span;x++)for(let y=cy-18;y<=cy+22;y++){
      const u=(x-cx)/span;
      const angle=(cx<400?u:-u)*6-1;
      const weight=ramp(1,.46,Math.abs(u))*ramp(18,6,Math.abs(y-cy));
      paint(data,x,y+t*angle*weight,buf,at(x,y,pad),pad);
    }
  }
}

// 外眼角小圆点原来连在眼线上。把这束睫毛单独提起，露出的部分接回眼窝阴影和双眼皮。
function outerLash({pad},buf,t){
  const opacity=ramp(.01,.22,t);
  const ink=[21,17,29];
  const dx=304-3*t,dy=300+21*t;
  for(let y=295;y<=334;y++)for(let x=296;x<=329;x++){
    const j=at(x,y,pad);
    const edge=314.3-.63*(y-302);
    const shadow=ramp(edge+1.5,edge-1.5,x);
    const clear=ramp(298,301,x)*ramp(329,321,x)*ramp(295,298,y)*ramp(311,305,y);
    if(clear){
      const strength=clear*opacity;
      tint(buf,j,[254-27*shadow,241-69*shadow,229-62*shadow],strength);
      const fold=315-1.17*(x-303)+.011*(x-303)**2;
      tint(buf,j,ink,strength*bound(1.55-Math.abs(y-fold)));
    }
    const u=bound((x-dx)/(321-dx));
    const stem=dy+(5+4*t)*u+1.4*u*(1-u);
    const stroke=ramp(dx-1,dx+1,x)*ramp(324,320,x)*bound(1.65+u*1.5-Math.abs(y-stem));
    const dot=bound(3.75-Math.hypot(x-dx,(y-dy)*1.18));
    tint(buf,j,ink,opacity*Math.max(stroke,dot));
  }
}

// 眼珠始终按原尺寸藏在眼睑后面。仅移动上眼线和下睑末端的笔触。
function eyelids(crown,buf,paint,amount,squeeze,far){
  const {data,pad}=crown;
  for(const [x,top,inside,bottom,closed,widthAtRest] of eyes[Number(far)]){
    const side=far?ramp(460,471,x)*ramp(564,554,x):ramp(294,307,x)*ramp(394,381,x);
    const t=amount*side;
    if(t<=0)continue;
    const tension=squeeze*side*Math.exp(-(((x-(far?510:344))/30)**2));
    const line=closed-3.3*tension,thickness=widthAtRest+1.25*tension;
    const upper=mix(top,line-thickness/2,t),lower=mix(bottom,line+thickness*.25,t);
    const lash=mix(inside,line+thickness/2,t);
    const crease=far?ramp(486,495,x):0; // 画面右眼上方有一绺白发。
    const ink=[13,10,21],tight=ramp(.53,.97,t);
    const cover=ramp(0,.17,t),finish=ramp(.64,.98,t);
    const sample=(y,v)=>{
      const j=at(x,y,pad);
      paint(data,x,v,buf,j,pad);
    };
    for(let y=Math.floor(top-6);y<bottom+18;y++){
      const j=at(x,y,pad);
      // 下眼睑上提，面颊的颜色跟着移动，闭合时完全消去眼白与下方虹膜边线。
      if(y>=lower-2){
        const v=y+(bottom-lower)*(1-ramp(lower+2,bottom+18,y));
        sample(y,v);
        if(finish&&y<bottom+6){
          const edge=at(x,Math.ceil(bottom+4),pad);
          const skin=[data[edge],data[edge+1],data[edge+2]];
          if(skin[0]>206&&skin[1]<221)tint(buf,j,skin,finish*ramp(bottom+6,lower+2,y));
        }
      }
      if(y<top-2.5||y>lash+1.5)continue;
      const reveal=cover*ramp(top-2.5+1.6*crease,top+.4+1.6*crease,y)*ramp(upper+1,upper-1,y);
      if(reveal>0){
        const z=bound((y-top)/Math.max(1,upper-top));
        const shadow=12*crease+6*t+9*z*z+13*Math.exp(-.24*(upper-2-y)**2);
        // 上睑从原有眼窝的浅色过渡到睫毛根的暖色，刘海边缘单独保留。
        tint(buf,j,[254-shadow*.27,239-shadow,229-shadow*.92],reveal);
      }
      if(y>=upper-1&&y<=lash+1){
        const v=top+(y-upper)*(inside-top)/Math.max(.5,lash-upper);
        const w=ramp(upper-1,upper+.7,y)*ramp(lash+1,lash-.5,y);
        const old=[buf[j],buf[j+1],buf[j+2]];
        sample(y,v);
        const stroke=bound(Math.min(y-upper,lash-y)-.3);
        const navy=[13+18*stroke,10+18*stroke,21+40*stroke];
        tint(buf,j,navy,Math.max(tight,.86*t,far?ramp(500,528,x)*ramp(0,.48,t):0));
        tint(buf,j,old,1-w);
      }
    }
    // 收拢时出现的细睫毛与主线相接，左右相位相同，外眼角方向独立。
    const outer=far?x-540:321-x;
    if(outer>0&&outer<21){
      const s=outer/21;
      for(const [h,reach] of [[2,9],[5,16]]){
        const v=line+thickness*.12+h*(1-s)-s*reach*.44;
        const width=(1-s)*(h===2?2.5:1.5);
        for(let y=Math.floor(v-width-1);y<=v+width+1;y++){
          const alpha=ramp(.56,.96,amount)*ramp(0,.24,s)*bound(.5+width-Math.abs(y-v));
          tint(buf,at(x,y,pad),ink,alpha);
        }
      }
    }
  }
}

// 嘴沿用高清稿中的轮廓和内部明暗。上唇抬起少，下唇晚半拍落下。
function mouth(crown,buf,paint,breath){
  const {data,pad}=crown;
  for(let y=369;y<=420;y++)for(let x=411;x<=469;x++){
    const dx=x-439.5,dy=y-392.2;
    const k=breath*ramp(28,18,Math.abs(dx))*ramp(25,19,Math.abs(dy));
    if(!k)continue;
    const u=dx/(1+.45*k),arch=1-(u/11)**2;
    const d=dy-k*(3.2+.5*arch-.20*dx);
    // 保留唇缘的笔宽，展开时把间距主要分给中间的浅色区。
    const s=k*(1.03+.34*bound(arch));
    const v=d/(1+s);
    const corrected=mix(v,d-Math.sign(d)*3.1*s,ramp(2.8,5,Math.abs(v))*.60);
    const j=at(x,y,pad);
    paint(data,439.5+u,392.2+corrected,buf,j,pad);
    if(k>0&&buf[j]>161&&buf[j+1]<199){
      tint(buf,j,[130,53,80],k*.53*ramp(2,-2,v)*ramp(199,160,buf[j+1]));
    }
  }
  // 张口时仅收紧原本的深色边线，内部色块和肤色保持连续。
  if(breath>.08){
    const copy=buf.subarray(at(0,370,pad),at(0,419,pad));
    const ref=Buffer.from(copy);
    for(let y=379;y<=413;y++)for(let x=420;x<=459;x++){
      const i=at(x,y,pad),p=i-at(0,370,pad);
      const strength=.81*breath*ramp(217,154,ref[p+1]);
      for(let c=0;c<3;c++){
        const v=p+c;
        const avg=(ref[v-4]+ref[v+4]+ref[v-4*W]+ref[v+4*W])*.25;
        buf[i+c]=Math.round(bound(ref[v]+strength*(ref[v]-avg),0,255));
      }
    }
  }
}

export function expression(crown,q,paint){
  if(!q.blink&&!q.breath&&!q.warmth)return crown;
  const data=Buffer.from(crown.data);
  if(q.blink>0){
    const squeeze=ramp(.50,1,q.breath)*ramp(.83,1,q.blink);
    brows(crown,data,paint,q.blink+.33*squeeze);
    eyelids(crown,data,paint,q.blink,squeeze,false);
    eyelids(crown,data,paint,q.blink,squeeze,true);
    outerLash(crown,data,q.blink);
  }
  mouth(crown,data,paint,q.breath);
  for(const [cx,cy] of [[355,350],[514,318]]){
    for(let y=cy-42;y<=cy+52;y++)for(let x=cx-64;x<=cx+64;x++){
      const i=at(x,y,crown.pad);
      const skin=ramp(185,227,data[i])*ramp(6,34,data[i]-data[i+1]);
      const w=skin*q.warmth*bell((x-cx)/38,(y-cy+.18*(x-cx))/21);
      if(w>0)tint(data,i,[250,102,121],w*.15);
    }
  }
  return {data,pad:crown.pad};
}
