'use strict';
// A pose is x, y, size, beat, opacity and three FNA orientation axes. Curves and material
// parameters are supplied by the C# renderer. Render the same tapered, projected ribbons.
function projectWings(data, first, last, shape, zoom, pathVisitor) {
  for(let n=first;n<last;n+=14){
    const size=data[n+2], beat=data[n+3], alpha=data[n+4];
    if(alpha<=0)continue;
    const centerX=300+data[n]*zoom, centerY=290+data[n+1]*zoom;
    if(centerX < -size*2*zoom-40 || centerX>600+size*2*zoom+40 || centerY < -size*2*zoom-40 || centerY>440+size*2*zoom+40)continue;
    function stroke(part,side,weight,fold){
      const path=shape.Paths[part];
      const points=shape.scratch;
      for(let i=0;i<path.length;i++){
        const [u,v]=path[i];
        const a=fold?shape.FoldBias+shape.FoldAmplitude*Math.sin(beat-shape.TipLag*u+shape.WingTwist*v):0;
        const across=side*Math.cos(a)*u, depth=Math.sin(a)*u;
        const z=size*(across*data[n+7]+v*data[n+10]+depth*data[n+13]);
        const scale=size*zoom*shape.PerspectiveDistance/(shape.PerspectiveDistance-z);
        points[2*i]=centerX+scale*(across*data[n+5]+v*data[n+8]+depth*data[n+11]);
        points[2*i+1]=centerY-scale*(across*data[n+6]+v*data[n+9]+depth*data[n+12]);
      }
      const radius=shape.PenRadius*shape.RimWidth*Math.sqrt(size/16)*weight;
      const width=part===2&&shape.Swallowtail?Math.max(shape.MinTailRadius,radius):radius;
      pathVisitor(points,path.length,width*zoom,alpha,part);
    }
    const far=data[n+7]>0?-1:1;
    for(const side of [far,-far]){
      stroke(0,side,1,true);stroke(1,side,.75,true);
      // 燕尾的第三条路径不是触角，必须与后翅一起折叠。
      stroke(2,side,shape.Swallowtail?shape.TailWidth:.60,shape.Swallowtail);
    }
    stroke(3,1,1,false);
  }
}

function tailDrop(p,count,shape){
  const end=2*(count-1),stem=end-6;
  return {x:(p[end]+p[stem])/2,y:(p[end+1]+p[stem+1])/2,
    dx:(p[end]-p[stem])*shape.DropSize[0],dy:(p[end+1]-p[stem+1])*shape.DropSize[0]};
}

// 化蝶播放器和无 WebGL 的调参页共用。用渐变近似 FNA 的分瓣顶点色。
function drawWingCanvas(ctx,data,first,last,shape,zoom){
  function css(c){
    const channel=i=>Math.min(255,Math.round(255*c[i]/c[3]));
    return `rgb(${channel(0)},${channel(1)},${channel(2)})`;
  }
  ctx.lineCap=ctx.lineJoin='round';
  projectWings(data,first,last,shape,zoom,(p,count,r,alpha,part)=>{
    ctx.beginPath();ctx.moveTo(p[0],p[1]);
    for(let i=1;i<count;i++)ctx.lineTo(p[2*i],p[2*i+1]);
    if(part===0){
      const tip=2*(shape.Paths[1].length-1);
      const fill=ctx.createLinearGradient(p[0],p[1],p[tip],p[tip+1]);
      fill.addColorStop(0,css(shape.Root));fill.addColorStop(.43,css(shape.Shade));fill.addColorStop(1,css(shape.Tip));
      ctx.fillStyle=fill;ctx.globalAlpha=alpha*shape.Tip[3];ctx.fill();
    }
    const color=part===3?shape.Core:shape.Rim;
    ctx.globalAlpha=alpha*color[3];ctx.lineWidth=r*1.6;ctx.strokeStyle=css(color);ctx.stroke();
    if(part===2&&shape.Swallowtail){
      const {x,y,dx,dy}=tailDrop(p,count,shape),length=Math.hypot(dx,dy);
      ctx.beginPath();ctx.ellipse(x,y,length,length*shape.DropSize[1],Math.atan2(dy,dx),0,Math.PI*2);
      ctx.globalAlpha=alpha*shape.Drop[3];ctx.fillStyle=css(shape.Drop);ctx.fill();
    }
  });
  ctx.globalAlpha=1;
}

function makeWingRenderer(canvas,{Wings:shape,WingRim,TailRim,FullRimOpacity},pen){
  shape.scratch=new Float32Array(2*Math.max(...shape.Paths.map(p=>p.length)));
  const gl=canvas.getContext('webgl',{alpha:false,antialias:false,depth:false,stencil:false,powerPreference:'high-performance'});
  if(!gl){
    const ctx=canvas.getContext('2d');
    return (data,first,last,zoom,light)=>{
      ctx.fillStyle=light?'#456069':'#151922';ctx.fillRect(0,0,600,440);
      drawWingCanvas(ctx,data,first,last,shape,zoom);
    };
  }
  function program(vs,fs){
    const pg=gl.createProgram();
    for(const [type,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
      const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
      if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(pg,sh);gl.deleteShader(sh);
    }
    gl.bindAttribLocation(pg,0,'vertex');gl.bindAttribLocation(pg,1,'tint');gl.linkProgram(pg);
    if(!gl.getProgramParameter(pg,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pg));
    const uniforms={};for(let i=0;i<gl.getProgramParameter(pg,gl.ACTIVE_UNIFORMS);i++){const name=gl.getActiveUniform(pg,i).name;uniforms[name]=gl.getUniformLocation(pg,name);}
    return {pg,...uniforms};
  }
  const screenVS='attribute vec2 vertex;varying vec2 uv;void main(){uv=vertex*.5+.5;gl_Position=vec4(vertex,0.,1.);}';
  const header='precision highp float; varying vec2 uv;uniform sampler2D src,extra;';
  // RGBA8 的红通道为 HDR 翼尖留出范围，其余两通道保留较高精度。覆盖率不参与编码。
  const range='vec3(8.,4.,4.)';
  const lines=program(`attribute vec4 vertex;attribute vec3 tint;varying vec4 color;varying float v;void main(){gl_Position=vec4(vertex.x/300.-1.,1.-vertex.y/220.,0.,1.);v=vertex.z;color=vec4(tint/${range},vertex.w);}`,
    'precision highp float;varying vec4 color;varying float v;uniform sampler2D pen;void main(){gl_FragColor=color*texture2D(pen,vec2(.5,v)).a;}');
  // 与 KL 一样对完整预乘颜色做 Bloom。
  const gaussian=program(screenVS,header+`uniform vec2 texel;uniform vec2 gain;
    void main(){vec2 a=texel*(1.+.0219/.1202),c=texel*(1.+.0133/.0729);vec3 s=texture2D(src,uv).rgb*.1621;
      s+=.1202*(texture2D(src,uv+vec2(a.x,0.)).rgb+texture2D(src,uv-vec2(a.x,0.)).rgb+texture2D(src,uv+vec2(0.,a.y)).rgb+texture2D(src,uv-vec2(0.,a.y)).rgb);
      s+=.0892*(texture2D(src,uv+c).rgb+texture2D(src,uv-c).rgb+texture2D(src,uv+vec2(c.x,-c.y)).rgb+texture2D(src,uv+vec2(-c.x,c.y)).rgb);
      gl_FragColor=vec4(s*gain.x+texture2D(extra,uv).rgb*gain.y,1.);}`);
  const composite=program(screenVS,header+`uniform vec3 bg;void main(){vec4 p=texture2D(src,uv);vec3 body=clamp(p.rgb*${range}+bg*(1.-p.a),0.,1.);vec3 glow=min(texture2D(extra,uv).rgb*${range},1.);gl_FragColor=vec4(body+(1.-body)*glow,1.);}`);
  function texture(){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);return t;}
  function target(w,h){const t=texture();gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return {w,h,t,fb};}
  const brush=texture();gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,pen);
  const body=target(600,440);
  const down=Array.from({length:5},(_,i)=>target(600>>i,440>>i));const up=down.slice(0,-1).map(s=>target(s.w,s.h));
  const quad=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
  const mesh=gl.createBuffer();gl.enableVertexAttribArray(0);
  let verts=new Float32Array(8192),used=0,left,top,right,bottom;
  const stride=7;
  function vertex(x,y,v,color,a,start){
    if(used+3*stride>verts.length){const bigger=new Float32Array(2*verts.length);bigger.set(verts);verts=bigger;}
    const join=start&&used>0;
    if(join){verts.copyWithin(used,used-stride,used);used+=2*stride;}
    verts[used++]=x;verts[used++]=y;verts[used++]=v;verts[used++]=a*color[3];
    for(let i=0;i<3;i++)verts[used++]=a*color[i];
    if(join)verts.copyWithin(used-2*stride,used-stride,used);
  }
  function membrane(p,count,a){
    const steps=shape.Paths[1].length-1,joint=3*steps;
    for(const step of [-1,1]){
      const mid=step<0?steps:4*steps;
      const x=.6*p[2*joint]+.4*p[2*mid],y=.6*p[2*joint+1]+.4*p[2*mid+1];
      function edge(px,py,c,start){vertex(px,py,.5,c,a,start);vertex(x,y,.5,shape.Shade,a,false);}
      for(let i=joint;i>=0&&i<count;i+=step){
        const color=i<=steps&&i>1?shape.Tip:shape.Root;
        edge(p[2*i],p[2*i+1],color,i===joint);
      }
      edge((p[0]+p[2*count-2])/2,(p[1]+p[2*count-1])/2,shape.Root,false);
      edge(p[2*joint],p[2*joint+1],shape.Root,false);
    }
  }
  const rimTint=shape.Rim.slice();
  function ribbon(p,count,r,a,part){
    if(part===0)membrane(p,count,a);
    const hdr=part===0?WingRim:part===2?TailRim:null;
    const t=Math.min(1,a/FullRimOpacity),light=t*t*(3-2*t);
    const tail=part===2&&shape.Swallowtail;
    if(tail){
      const {x,y,dx,dy}=tailDrop(p,count,shape),width=shape.DropSize[1];
      for(let i=0;i<=12;i++){
        const angle=i*Math.PI/6,c=Math.cos(angle),s=Math.sin(angle)*width;
        vertex(x+dx*c-dy*s,y+dy*c+dx*s,.5,shape.Drop,0,i===0);
        vertex(x,y,.5,shape.Drop,a,false);
      }
    }
    for(let i=0;i<count;i++){
      const l=Math.max(0,i-1)*2,h=Math.min(count-1,i+1)*2;
      const taper=tail?shape.TailProfile[i]:.55+.45*Math.min(1,i/3,(count-1-i)/3);
      const dx=p[h]-p[l],dy=p[h+1]-p[l+1];const k=r*taper/Math.max(.0001,Math.hypot(dx,dy));
      const x=p[i*2],y=p[i*2+1];left=Math.min(left,x-r);top=Math.min(top,y-r);right=Math.max(right,x+r);bottom=Math.max(bottom,y+r);
      if(hdr)for(let j=0;j<3;j++)rimTint[j]=shape.Rim[j]+(hdr[i][j]-shape.Rim[j])*light;
      const c=hdr?rimTint:part===3?shape.Core:shape.Rim;
      vertex(x+dy*k,y-dx*k,0,c,a,i===0);vertex(x-dy*k,y+dx*k,1,c,a,false);
    }
  }
  function bind(unit,t){gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,t);}
  // Leave a halo margin on all intermediate surfaces. Clear the area outside it when it moves.
  function begin(dst,crop){gl.bindFramebuffer(gl.FRAMEBUFFER,dst.fb);gl.viewport(0,0,dst.w,dst.h);gl.disable(gl.SCISSOR_TEST);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
    if(crop){const x=Math.max(0,Math.floor((left-40)*dst.w/600)),y=Math.max(0,Math.floor((440-bottom-40)*dst.h/440));gl.enable(gl.SCISSOR_TEST);gl.scissor(x,y,Math.max(0,Math.ceil((right+40)*dst.w/600)-x),Math.max(0,Math.ceil((440-top+40)*dst.h/440)-y));}}
  function pass(pg,dst,src,extra,gain,weight){begin(dst,true);gl.useProgram(pg.pg);bind(0,src.t);gl.uniform1i(pg.src,0);
    if(pg===gaussian){bind(1,extra.t);gl.uniform1i(pg.extra,1);gl.uniform2f(pg.texel,1/src.w,1/src.h);gl.uniform2f(pg.gain,gain,weight);}
    gl.drawArrays(gl.TRIANGLES,0,3);}
  return (data,first,last,zoom,light)=>{
    used=0;left=600;top=440;right=0;bottom=0;projectWings(data,first,last,shape,zoom,ribbon);
    const bg=light?[.27,.38,.41]:[.082,.098,.133];
    if(!used){gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.disable(gl.SCISSOR_TEST);gl.clearColor(...bg,1);gl.clear(gl.COLOR_BUFFER_BIT);return;}
    begin(body,true);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.useProgram(lines.pg);
    bind(0,brush);gl.uniform1i(lines.pen,0);gl.bindBuffer(gl.ARRAY_BUFFER,mesh);gl.bufferData(gl.ARRAY_BUFFER,verts.subarray(0,used),gl.STREAM_DRAW);
    gl.vertexAttribPointer(0,4,gl.FLOAT,false,stride*4,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,3,gl.FLOAT,false,stride*4,16);
    gl.drawArrays(gl.TRIANGLE_STRIP,0,used/stride);gl.disableVertexAttribArray(1);
    gl.disable(gl.BLEND);gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
    let src=body,total=1;
    for(const dst of down){pass(gaussian,dst,src,src,1,0);src=dst;}
    for(let i=up.length-1;i>=0;i--){
      const weight=.2+.06*i;total+=weight;
      const gain=i===0?1/total:1;
      pass(gaussian,up[i],src,down[i],gain,weight*gain);src=up[i];
    }
    gl.disable(gl.SCISSOR_TEST);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,600,440);gl.useProgram(composite.pg);bind(0,body.t);bind(1,src.t);gl.uniform1i(composite.src,0);gl.uniform1i(composite.extra,1);gl.uniform3fv(composite.bg,bg);gl.drawArrays(gl.TRIANGLES,0,3);
  };
}
