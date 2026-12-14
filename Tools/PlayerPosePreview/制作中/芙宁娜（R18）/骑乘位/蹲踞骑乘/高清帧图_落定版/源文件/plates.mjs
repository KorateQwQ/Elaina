// 两幅画稿只取各自的可见区。A 的双臂在体侧之前，B 提供保持不动的近景。
// 仅在原画已有的边界内分层，不还原被遮挡区域。
export const W=896,H=1152;
export const bound=(x,lo=0,hi=1)=>Math.max(lo,Math.min(hi,x));
export const ramp=(a,b,x)=>{const t=bound((x-a)/(b-a));return t*t*(3-2*t)};
export const mix=(a,b,t)=>a+t*(b-a);
const pos=(x,y)=>4*(y*W+x);
function curve(points,n){
  const a=new Float64Array(n);
  for(let v=0,i=0;v<n;v++){
    while(i<points.length-2&&points[i+1][0]<v)i++;
    const [x,y]=points[i],[xx,yy]=points[i+1];
    a[v]=mix(y,yy,bound((v-x)/(xx-x)));
  }
  return a;
}
// 内侧手臂轮廓按 Y 跟踪，取到画面下缘。腕端保持原点。
const innerL=curve([[650,300],[720,291],[780,275],[815,267],[842,264],[872,260],[902,258],[924,254],[947,243],[973,227],[1000,210],[1025,196],[1054,183],[1084,170],[1115,158],[1138,151],[1151,148]],H);
const innerR=curve([[650,622],[720,630],[780,645],[818,656],[840,659],[880,661],[904,665],[923,674],[946,686],[970,697],[998,709],[1027,721],[1050,731],[1078,744],[1108,758],[1138,772],[1151,775]],H);
const rim=curve([[186,1005],[211,1013],[238,1024],[268,1034],[293,1041],[310,1043],[325,1043],[345,1040],[370,1035],[392,1030],[420,1026],[430,1023],[455,1024],[486,1024],[507,1023],[526,1028],[550,1035],[575,1041],[600,1044],[620,1041],[644,1037],[670,1029],[693,1021],[719,1013],[742,1008]],W);
function snapEdge(a,approx,horizontal){
  return approx.map((v,k)=>{
    if(horizontal?(k<190||k>735||k>405&&k<520):k<840)return v;
    let best=Infinity,idx=v;
    for(let i=Math.round(v)-3;i<=Math.round(v)+3;i++){
      const j=horizontal?pos(k,i):pos(i,k),score=a[j+1]+13*Math.abs(i-v)+255-a[j+3];
      if(score<best){best=score;idx=i;}
    }
    return best<148?idx:v;
  });
}
// 固定近景的外界，原有的硬边与方块不缩放。浅透明散点不并入主层。
const nearTop=curve([[174,1067],[184,1061],[192,1073],[211,1093],[238,1097],[259,1097],[292,1090],[325,1078],[369,1070],[397,1066],[413,1064],[510,1064],[538,1066],[574,1072],[612,1085],[640,1091],[682,1088],[699,1081],[716,1062],[726,1049],[735,1068]],W);
function foreground(a,b){
  const fore=Buffer.alloc(b.length);
  for(let y=939;y<H;y++)for(let x=138;x<786;x++){
    const i=pos(x,y);
    if(x<innerL[y]-6||x>innerR[y]+6)continue;
    const middle=y>=946&&x>=414&&x<=501;
    if(!middle&&y<nearTop[x]-8)continue;
    if(middle&&y<1064&&b[i+3]<80)continue;
    if(!middle&&y<nearTop[x]&&b[i+3]<60)continue;
    b.copy(fore,i,i,i+4);
    // 腕内的空处全程由 B 的前景填充。只让靠近腕边的一小条暗面沿用 A。
    const d=Math.min(x-innerL[y],innerR[y]-x);
    if(y>=1102&&d<20){
      const t=ramp(20,2,d)*ramp(1102,1116,y);
      for(let c=0;c<4;c++)fore[i+c]=Math.round(mix(b[i+c],a[i+c],t));
    }
    if(middle&&x>=420&&x<=484&&y<1068)fore[i+3]=255;
    if(y>1104&&x>=175&&x<=731)fore[i+3]=255;
    // B 左腕内侧有一条窄孔。用 A 同位置已有的前景补齐。
    if(x>=176&&x<=211&&y>=1094&&y<=1103&&fore[i+3]<250){
      a.copy(fore,i,i,i+4);
    }
  }
  return fore;
}
// 闭合稿 C 的承重轮廓。两侧弧线在正中会合，保留它自己的不透明交叠面。
const touch=curve([[175,1020],[210,1018],[240,1029],[258,1038],[280,1048],[304,1061],[316,1066],[339,1061],[366,1054],[385,1049],[405,1046],[425,1045],[490,1045],[519,1051],[551,1056],[577,1062],[592,1067],[615,1059],[642,1047],[663,1039],[690,1027],[716,1016],[760,1015]],W);
export function prepare(a,b,c){
  const left=snapEdge(a,innerL,false),right=snapEdge(a,innerR,false),hem=snapEdge(a,rim,true);
  const front=foreground(a,b),arms=Buffer.alloc(a.length),body=Buffer.from(a);
  for(let y=776;y<H;y++)for(let x=0;x<W;x++){
    const i=pos(x,y),ink=a[i+1];
    // 先保留完整的内轮廓。深色边缘像素只由最前面的手臂负责。
    const reach=Math.min(x-left[y],right[y]-x);
    if(reach<4){
      const coverage=bound(1.5-reach+(ink<103?.75:0));
      a.copy(arms,i,i,i+4); arms[i+3]=Math.round(a[i+3]*coverage);
    }
    if(y>hem[x]+2.25){body.writeUInt32LE(0,i);continue;}
    if(y>=hem[x]){
      const opacity=bound(hem[x]+(ink<110?1.8:1.15)-y);
      body[i+3]=Math.round(body[i+3]*opacity);
    }
  }
  // 画面上边这一笔在 A 中两端都越出画框。俯身时按切线接出弧段。
  const crown=makeCrown(a);
  const loaded=snapEdge(c,touch,true);
  return {a,arms,body,front,left,right,crown,c,loaded,hem,nearTop};
}
// 以 A 顶边的四个交点和切线补足画外的呆毛。沿同一条曲线算内外缘，避免端帽切进原稿。
function makeCrown(a){
  const pad=64,data=Buffer.alloc(W*(H+pad)*4);
  a.copy(data,W*pad*4);
  function span(k,h,l,r,dl,dr){
    const u=.5-.5*Math.sqrt(1-bound(k/h));
    const x=t=>l*(1-t)**3+(3*l+4*h*dl)*(1-t)**2*t+(3*r+4*h*dr)*(1-t)*t*t+r*t**3;
    return [x(u),x(1-u)];
  }
  for(let k=1;k<=60;k++){
    const [a0,b1]=span(k,60,149.5,303.8,.41,.85);
    const [a1,b0]=span(k,34,186.7,279.8,1.0,.94);
    for(let x=Math.floor(a0);x<=Math.ceil(b1);x++){
      const j=pos(x,pad-k),dist=Math.min(x-a0,b1-x,k>=34?100:Math.max(a1-x,x-b0));
      if(dist<=-.65)continue;
      const line=1-ramp(0,2,dist);
      const stripe=ramp(230,277,x)*(1-ramp(.18,.62,(x-b0)/Math.max(1,b1-b0)));
      data[j]=Math.round(mix(237-75*stripe,121,line));
      data[j+1]=Math.round(mix(241-25*stripe,151,line));
      data[j+2]=Math.round(mix(237+6*stripe,182,line));data[j+3]=Math.round(255*bound(dist+.6));
    }
  }
  return {data,pad};
}
