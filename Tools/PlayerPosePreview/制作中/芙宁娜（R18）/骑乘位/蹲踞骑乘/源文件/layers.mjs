import {W,H,clamp,ramp,mix} from './anchors.mjs';

// 02 上散开的笔触独立曝光。先找不透明核心，再带走同一笔的低覆盖率像素。
// 01 和 03 的贴边发束即使被画框切断也保留在原图中。
export function extract(raw,id) {
  const base=Buffer.from(raw),marks=[];
  if(id!==1)return {raw,base,marks};
  const seen=new Uint8Array(W*H),queue=new Int32Array(W*H);
  for(let root=0;root<seen.length;root++) {
    if(seen[root]||raw[root*4+3]<50)continue;
    let n=1,l=W,t=H,r=0,b=0; queue[0]=root; seen[root]=1;
    for(let k=0;k<n;k++) {
      const i=queue[k],x=i%W,y=i/W|0;
      l=Math.min(l,x);t=Math.min(t,y);r=Math.max(r,x);b=Math.max(b,y);
      for(let v=Math.max(0,y-1);v<=Math.min(H-1,y+1);v++){
        for(let u=Math.max(0,x-1);u<=Math.min(W-1,x+1);u++){
          const j=v*W+u;
          if(!seen[j]&&raw[4*j+3]>=50){seen[j]=1;queue[n++]=j;}
        }
      }
    }
    if(n>5000||t>=800||(l>265&&r<583))continue;
    const core=n;
    for(let k=0;k<core;k++) {
      const i=queue[k],x=i%W,y=i/W|0;
      for(let v=Math.max(0,y-3);v<=Math.min(H-1,y+3);v++){
        for(let u=Math.max(0,x-3);u<=Math.min(W-1,x+3);u++){
          const j=v*W+u;
          if(!seen[j]&&raw[4*j+3]>0&&raw[4*j+3]<50){seen[j]=1;queue[n++]=j;}
        }
      }
    }
    for(let k=0;k<n;k++)base.writeUInt32LE(0,4*queue[k]);
    if(core>=3)marks.push({x:(l+r)/2,y:(t+b)/2,ids:queue.slice(0,n)});
  }
  return {raw,base,marks};
}

export function accents(out,mid,q) {
  if(!q.marks)return 0;
  let count=0;
  for(const {x,y,ids} of mid.marks) {
    const flight=q.from===1?q.hip:-(1-q.hip);
    const dx=Math.round(Math.sign(x-448)*flight*13+q.sway);
    const dy=Math.round((y<480?q.head:q.shoulder)*.6-14*flight);
    for(const i of ids) {
      const tx=i%W+dx,ty=(i/W|0)+dy;
      if(tx<0||ty<0||tx>=W||ty>=H)continue;
      const k=(tx+ty*W)*4;
      if(out[k+3])continue;
      out.writeUInt32LE(mid.raw.readUInt32LE(4*i),k);
      out[k+3]=Math.round(mid.raw[4*i+3]*q.marks);count++;
    }
  }
  return count;
}

// 在预乘空间插值，透明像素的隐藏 RGB 不进入轮廓。
export function sample(src,out,j,u,v) {
  if(u<0||u>=W||v<0||v>=H)return;
  const x=Math.min(W-2,u|0),y=Math.min(H-2,v|0),i=(y*W+x)*4;
  const fx=Math.min(1,u-x),fy=Math.min(1,v-y);
  const a=(1-fx)*(1-fy)*src[i+3], b=fx*(1-fy)*src[i+7];
  const c=(1-fx)*fy*src[i+W*4+3], d=fx*fy*src[i+W*4+7];
  const weight=a+b+c+d;
  if(weight<.5)return;
  for(let k=0;k<3;k++) {
    const p=i+k;
    out[j+k]=Math.round((a*src[p]+b*src[p+4]+c*src[p+W*4]+d*src[p+W*4+4])/weight);
  }
  out[j+3]=Math.round(weight);
}

// 以 01 的暗部与 02 / 03 的固有色为两端。只改变选中原画的光照，保留单条描线。
// 蓝色发尾、眼线、白色高光与前景均有各自的权重。
export function light(p,j,x,y,source,brightness,grid) {
  if(p[j+3]<1)return;
  const f=brightness-(source===0?0:1);
  if(Math.abs(f)<.001)return;
  const r=p[j],g=p[j+1],b=p[j+2];
  const mid=grid[14].x[6],d=Math.abs(x-mid);
  const hair=(1-ramp(460,590,y))*ramp(-15,4,b-r)*(1-ramp(30,61,b-r));
  const skin=ramp(12,38,r-b)*ramp(115,163,g);
  const arm=ramp(556,798,y)*(ramp(grid[14].x[3]-26,grid[14].x[3]+20,x)*(1-ramp(grid[14].x[4]-18,grid[14].x[4]+26,x))+
    ramp(grid[14].x[8]-25,grid[14].x[8]+15,x)*(1-ramp(grid[14].x[9]-20,grid[14].x[9]+24,x)));
  const upper=1-ramp(grid[10].y-5,grid[11].y+12,y);
  const mantle=clamp(upper+arm)*(1-ramp(900,1055,y));
  const lum=source===0?1-ramp(177,232,g):ramp(149,224,g);
  const h=hair*ramp(97,153,g)*(source===0?1-ramp(172,230,g):ramp(166,224,g));
  const fill=skin*mantle*lum;
  const shadow=skin*(1-mantle)*(1-ramp(175,213,g))*(1-ramp(1010,1070,y)*ramp(220,310,d));
  const write=value=>Math.min(255,Math.max(0,Math.round(value)));
  p[j]=write(r+f*(75*h+20*fill-11*shadow));
  p[j+1]=write(g+f*(73*h+58*fill-12*shadow));
  p[j+2]=write(b+f*(52*h+58*fill-6*shadow));
}

// 由遮挡边界的有向距离让两条近邻轮廓对齐。内部的眼线和大块颜色不参与这一步。
function distance(p) {
  const s=new Float32Array(W*H),inside=i=>p[i*4+3]>=128;
  for(let i=0;i<s.length;i++) {
    const a=inside(i),x=i%W;
    const edge=(x>0&&a!==inside(i-1))||(x<W-1&&a!==inside(i+1))||
      (i>=W&&a!==inside(i-W))||(i<s.length-W&&a!==inside(i+W));
    s[i]=edge?Math.abs(p[4*i+3]/255-.5):192;
  }
  for(let inc of [1,-1]) {
    for(let i=inc===1?W:s.length-W-1; i>=0&&i<s.length; i+=inc) {
      const x=i%W;
      let d=Math.min(s[i],s[i-W*inc]+1);
      if(x>0&&x<W-1)d=Math.min(d,s[i-inc]+1,s[i-W*inc-1]+1.4142,s[i-W*inc+1]+1.4142);
      s[i]=d;
    }
  }
  for(let i=0;i<s.length;i++)if(!inside(i))s[i]=-s[i];
  return s;
}

// 限定在真实缺口附近，移到源图同一侧的轮廓采样。远处分离的发梢由摆动轨迹决定。
function trace(src,s,i,x,y,delta,out,j) {
  const gx=s[i+1]-s[i-1],gy=s[i+W]-s[i-W],len=Math.sqrt(gx*gx+gy*gy);
  if(len<.38)return false;
  const u=x+gx/len*delta,v=y+gy/len*delta;
  if(u<0||u>W-1||v<0||v>H-1)return false;
  sample(src,out,j,u,v);return out[j+3]>0;
}
export function combine(a,b,q,grid) {
  const nearA=distance(a),nearB=distance(b),out=Buffer.alloc(W*H*4);
  const bright=mix(Number(q.from!==0),Number(q.to!==0),.46*q.face+.54*q.hip);
  const chin=grid[7].y+q.head,belly=grid[12].y,contact=grid[17].y+q.load;
  for(let y=0;y<H;y++) {
    const torso=ramp(chin+14,chin+92,y),pelvis=ramp(belly-60,belly+40,y);
    const base=mix(q.face,mix(q.arm,q.hip,pelvis),torso);
    const row=ramp(belly,1040,y);
    for(let x=0,i=y*W;x<W;x++,i++) {
      const j=i*4,da=nearA[i],db=nearB[i];
      if(da<-.5&&db<-.5)continue;
      const side=Math.abs(x-452),arm=ramp(104,185,side)*torso;
      const amount=mix(base,q.arm,arm*(1-ramp(974,1090,y)));
      const hard=side<92&&y>=contact-12&&y<1072;
      // 下缘只从同一份带遮挡的原稿取样，表情在完整的眼部区域一起切换。
      const threshold=hard ? .5 : y<chin+24 ? .52 :
        .51+.07*Math.sin(3.3*row+1.2*x/W)-.085*ramp(75,235,side)-.05*torso;
      // 让 03 的发束顺着上臂外缘收拢后再换层，02 到 03 则先露出卷尖。
      const outerLock=y>562&&y<784&&(x<grid[10].x[3]+9||x>grid[10].x[9]-9);
      const second=amount>=(outerLock&&q.from===2?.65:outerLock&&q.to===2?.27:threshold);
      const src=second?b:a,dist=second?db:da;
      let selected=second?q.to:q.from;
      if(hard){out.writeUInt32LE(src.readUInt32LE(j),j);continue;}
      const delta=Math.abs(da-db),limit=y>825?230:38;
      const silhouette=da*db<=0;
      if(y>825&&silhouette&&delta>=15&&amount>.001&&amount<.999) {
        // 两帧在画框边缘的可见范围相差很大，沿轮廓本身铺开，不能全段换层。
        const desired=mix(da,db,amount);
        if(desired<=-.5)continue;
        const visible=da>0?a:b;
        selected=da>0?q.from:q.to;
        out.writeUInt32LE(visible.readUInt32LE(j),j);
        const rim=1-ramp(.35,2.4,desired);
        for(let c=0;c<3;c++)out[j+c]=Math.round(out[j+c]*(1-.84*rim));
        out[j+3]=Math.round(254*clamp(desired+.5));
      } else if(y>110&&amount>.001&&amount<.999&&delta>.65&&Math.min(Math.abs(da),Math.abs(db))<22&&delta<limit&&i>W&&i<W*H-W-1&&x>0&&x<W-1) {
        const desired=mix(da,db,amount);
        if(desired<=-.5)continue;
        const adjust=(desired-dist)*(1-ramp(10,23,Math.max(0,desired)));
        if(!trace(src,second?nearB:nearA,i,x,y,adjust,out,j)) {
          const alt=second?a:b;
          if(alt[j+3]>0) {out.writeUInt32LE(alt.readUInt32LE(j),j);selected=second?q.from:q.to;}
        }
        if(out[j+3])out[j+3]=Math.round(254*clamp(desired+.5));
      }else out.writeUInt32LE(src.readUInt32LE(j),j);
      light(out,j,x,y,selected,bright,grid);
    }
  }
  return out;
}
