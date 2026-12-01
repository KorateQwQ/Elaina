'use strict';
// A pose is x, y, size, beat, opacity and three FNA orientation axes. Curves and material
// parameters are supplied by the C# renderer. Render the same tapered, projected ribbons.
function projectWings(data, first, last, shape, zoom, pathVisitor) {
  for(let n=first;n<last;n+=14){
    const size=data[n+2], beat=data[n+3], alpha=data[n+4];
    if(alpha<=0)continue;
    const centerX=300+data[n]*zoom, centerY=290+data[n+1]*zoom;
    if(centerX < -size*2*zoom-40 || centerX>600+size*2*zoom+40 || centerY < -size*2*zoom-40 || centerY>440+size*2*zoom+40)continue;
    function stroke(path,side,weight,fold){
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
      pathVisitor(points,path.length,shape.PenRadius*Math.sqrt(size/16)*weight*zoom,alpha);
    }
    for(const side of [-1,1]){stroke(shape.Paths[0],side,1,true);stroke(shape.Paths[1],side,.75,true);stroke(shape.Paths[2],side,.60,false);}
    stroke(shape.Paths[3],1,1,false);
  }
}

function makeWingRenderer(canvas,shape,pen){
  shape.scratch=new Float32Array(2*Math.max(...shape.Paths.map(p=>p.length)));
  const gl=canvas.getContext('webgl',{alpha:false,antialias:false,depth:false,stencil:false,powerPreference:'high-performance'});
  if(!gl){
    const ctx=canvas.getContext('2d');
    return (data,first,last,zoom,light)=>{
      ctx.fillStyle=light?'#456069':'#151922';ctx.fillRect(0,0,600,440);
      ctx.lineCap='round';ctx.lineJoin='round';
      projectWings(data,first,last,shape,zoom,(p,count,r,alpha)=>{
        ctx.beginPath();ctx.moveTo(p[0],p[1]);for(let i=1;i<count;i++)ctx.lineTo(p[2*i],p[2*i+1]);
        ctx.globalAlpha=alpha;ctx.lineWidth=r*1.45;ctx.strokeStyle='#ffbc68';ctx.stroke();
      });ctx.globalAlpha=1;
    };
  }
  function program(vs,fs){
    const pg=gl.createProgram();
    for(const [type,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
      const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);
      if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));gl.attachShader(pg,sh);gl.deleteShader(sh);
    }
    gl.bindAttribLocation(pg,0,'vertex');gl.linkProgram(pg);
    if(!gl.getProgramParameter(pg,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pg));
    const uniforms={};for(let i=0;i<gl.getProgramParameter(pg,gl.ACTIVE_UNIFORMS);i++){const name=gl.getActiveUniform(pg,i).name;uniforms[name]=gl.getUniformLocation(pg,name);}
    return {pg,...uniforms};
  }
  const screenVS='attribute vec2 vertex;varying vec2 uv;void main(){uv=vertex*.5+.5;gl_Position=vec4(vertex,0.,1.);}';
  const header='precision highp float; varying vec2 uv;uniform sampler2D src,extra;';
  const lines=program('attribute vec4 vertex;varying vec2 ink;void main(){gl_Position=vec4(vertex.x/300.-1.,1.-vertex.y/220.,0.,1.);ink=vertex.zw;}',
    'precision highp float;varying vec2 ink;uniform sampler2D pen;uniform vec3 color;void main(){float a=texture2D(pen,vec2(.5,ink.x)).a*ink.y;gl_FragColor=vec4(color*a*.25,a);}');
  // RGB is stored at quarter exposure in RGBA8. KL's channel overflow, nine linear taps,
  // four downsample levels and screen composite operate on the premultiplied capture.
  const extract=program(screenVS,header+'void main(){vec4 c=texture2D(src,uv);gl_FragColor=vec4(max(c.rgb-.25*(c.a>0.?c.a:1.),vec3(0.)),1.);}');
  const gaussian=program(screenVS,header+`uniform vec2 texel;uniform vec2 gain;
    void main(){vec2 a=texel*(1.+.0219/.1202),c=texel*(1.+.0133/.0729);vec3 s=texture2D(src,uv).rgb*.1621;
      s+=.1202*(texture2D(src,uv+vec2(a.x,0.)).rgb+texture2D(src,uv-vec2(a.x,0.)).rgb+texture2D(src,uv+vec2(0.,a.y)).rgb+texture2D(src,uv-vec2(0.,a.y)).rgb);
      s+=.0892*(texture2D(src,uv+c).rgb+texture2D(src,uv-c).rgb+texture2D(src,uv+vec2(c.x,-c.y)).rgb+texture2D(src,uv+vec2(-c.x,c.y)).rgb);
      gl_FragColor=vec4(s*gain.x+texture2D(extra,uv).rgb*gain.y,1.);}`);
  const composite=program(screenVS,header+`uniform vec3 bg;void main(){vec4 p=texture2D(src,uv);vec3 body=clamp(p.rgb*4.+bg*(1.-p.a),0.,1.);vec3 glow=min(texture2D(extra,uv).rgb*4.,1.);gl_FragColor=vec4(body+(1.-body)*glow,1.);}`);
  function texture(){const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);return t;}
  function target(w,h){const t=texture();gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return {w,h,t,fb};}
  const brush=texture();gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,pen);
  const body=target(600,440),overflow=target(600,440);
  const down=Array.from({length:4},(_,i)=>target(600>>i,440>>i));const up=down.slice(0,3).map(s=>target(s.w,s.h));
  const quad=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
  const mesh=gl.createBuffer();gl.enableVertexAttribArray(0);
  let verts=new Float32Array(8192),used=0,left,top,right,bottom;
  function ribbon(p,count,r,a){
    if(used+count*8+16>verts.length){const bigger=new Float32Array(2*verts.length);bigger.set(verts);verts=bigger;}
    const joined=used>0;if(joined){verts.copyWithin(used,used-4,used);used+=8;}
    for(let i=0;i<count;i++){
      const l=Math.max(0,i-1)*2,h=Math.min(count-1,i+1)*2;
      const dx=p[h]-p[l],dy=p[h+1]-p[l+1];const k=r*(.55+.45*Math.min(1,i/3,(count-1-i)/3))/Math.max(.0001,Math.hypot(dx,dy));
      const x=p[i*2],y=p[i*2+1];left=Math.min(left,x-r);top=Math.min(top,y-r);right=Math.max(right,x+r);bottom=Math.max(bottom,y+r);
      for(let edge=0;edge<2;edge++){const sign=2*edge-1;verts[used++]=x-sign*dy*k;verts[used++]=y+sign*dx*k;verts[used++]=edge;verts[used++]=a;}
      if(joined&&i===0)verts.copyWithin(used-12,used-8,used-4);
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
    bind(0,brush);gl.uniform1i(lines.pen,0);gl.uniform3fv(lines.color,shape.Ink);gl.bindBuffer(gl.ARRAY_BUFFER,mesh);gl.bufferData(gl.ARRAY_BUFFER,verts.subarray(0,used),gl.STREAM_DRAW);gl.vertexAttribPointer(0,4,gl.FLOAT,false,0,0);gl.drawArrays(gl.TRIANGLE_STRIP,0,used/4);
    gl.disable(gl.BLEND);gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
    pass(extract,overflow,body);let src=overflow;
    for(let i=0;i<4;i++){pass(gaussian,down[i],src,src,i===0?1.2:1,0);src=down[i];}
    for(let i=2;i>=0;i--){pass(gaussian,up[i],src,down[i],1,.2+.06*i);src=up[i];}
    gl.disable(gl.SCISSOR_TEST);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,600,440);gl.useProgram(composite.pg);bind(0,body.t);bind(1,src.t);gl.uniform1i(composite.src,0);gl.uniform1i(composite.extra,1);gl.uniform3fv(composite.bg,bg);gl.drawArrays(gl.TRIANGLES,0,3);
  };
}
