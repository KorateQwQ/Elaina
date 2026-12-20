// 仅在资源构建时执行。复用预览的放样、镜头、粒子轨道及冰原材质；不录制全屏动画。
const { chromium } = require('playwright');
const fs = require('node:fs'), path = require('node:path');
const root = path.resolve(__dirname, '../../Effects/Tex/WinterSpire');
fs.mkdirSync(root, {recursive:true});
const html = fs.readFileSync(path.join(__dirname,'index.html'),'utf8').replaceAll('\r','');
let source = html.split('<script id="winter-renderer">')[1].split('</script>')[0];
function change(before, after) {
  if(!source.includes(before)) throw Error('Preview source changed: '+before);
  source=source.replace(before,after);
}
change('iceVertices=data.length/10;', 'window.mesh=new Float32Array(data);iceVertices=data.length/10;');
change('const tex=texture(w,h,surface,true,wrap);',`if(w===1024)window.veinsPNG=surface.toDataURL();const tex=texture(w,h,surface,true,wrap);`);
change('gl.bindVertexArray(attrib);gl.bindBuffer(gl.ARRAY_BUFFER,stream);\n    gl.bufferSubData',`window.sprayBatch(add,wave,batch,n);n=0;return;\n    gl.bufferSubData`);
change('return (time,pure)=>{',`window.track=t=>{const d=composition(t,true);particles(d);return d};return (time,pure)=>{`);
change('if((data.air&&time>=reveal)',`gl.bindFramebuffer(gl.READ_FRAMEBUFFER,buffer);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
    gl.blitFramebuffer(0,0,canvas.width,canvas.height,0,0,canvas.width,canvas.height,gl.COLOR_BUFFER_BIT,gl.NEAREST);return;
    if((data.air&&time>=reveal)`);
change('frag=vec4(c*.32,1.);\n  }\`;\n  const scene', 'frag=vec4(c,1.);\n  }\`;\n  const scene');
const atlas=html.match(/id="flakeAtlas"[^>]*src="([^"]+)"/)[1];
const wav=Buffer.from(html.match(/id="soundtrack"[^>]*src="data:audio\/wav;base64,([^"]+)"/)[1],'base64');
const offset=wav.indexOf('data')+8;
if(wav.length-offset!==544800*4)throw Error('Expected 48kHz stereo PCM');
const save=(name,buf)=>fs.writeFileSync(path.join(root,name),buf);
save('Track.pcm',wav.subarray(offset));
save('Flakes.png',Buffer.from(atlas.split(',')[1],'base64'));
(async()=>{
  const b=await chromium.launch({channel:'chrome',headless:true});
  const p=await b.newPage();
  await p.addScriptTag({content:source+'\nwindow.create=winterSpire;'});
  const assets=await p.evaluate(async url=>{
    const img=new Image();img.src=url;await img.decode();const c=document.createElement('canvas');
    c.getBoundingClientRect=()=>({width:3200});const draw=create(c,img);
    draw(5.8,false);const plain=c.toDataURL();
    // 周期云密度：多个频率各自首尾连续，运行时根据消失点重新投影。
    const field=document.createElement('canvas');field.width=field.height=1024;
    const ctx=field.getContext('2d'),image=ctx.createImageData(1024,1024);
    let seed=12345;function noise(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
    const grid=Float32Array.from({length:65536},noise);
    const smooth=x=>x*x*(3-2*x),mix=(a,b,x)=>a+(b-a)*x;
    function value(x,y,n){const a=Math.floor(x),b=Math.floor(y),u=smooth(x-a),v=smooth(y-b);
      const get=(i,j)=>grid[(i%n)+(j%n)*256];return mix(mix(get(a,b),get(a+1,b),u),mix(get(a,b+1),get(a+1,b+1),u),v)}
    for(let y=0;y<1024;y++)for(let x=0;x<1024;x++){
      let f=0;for(let n=16;n<=256;n*=2)f+=value(x*n/1024,y*n/1024,n)*8/n;
      const i=(y*1024+x)*4;image.data[i]=image.data[i+1]=image.data[i+2]=255*f;image.data[i+3]=255;
    }
    ctx.putImageData(image,0,0);const sky=field.toDataURL();
    const data=new ArrayBuffer(32*1024*1024),v=new DataView(data);let at=0;
    function byte(x){v.setUint8(at++,Math.min(255,Math.max(0,Math.round(x))))}
    function word(x){v.setInt16(at,Math.round(x),true);at+=2}
    function f(x){if(!Number.isFinite(x))throw Error('track');v.setFloat32(at,x,true);at+=4}
    word(mesh.length/10);for(const x of mesh)f(x);
    let count=0;
    window.sprayBatch=(add,wave,b,n)=>{
      word(n/9);byte(wave?2:add?1:0);count+=n/9;
      for(let j=0;j<n;j+=9){
        word(b[j]*8);word(b[j+1]*8);word(b[j+2]*16);word(b[j+3]*16);
        word((b[j+4]%(Math.PI*2))*5000);byte(b[j+5]);word(Math.max(-32767,Math.min(32767,b[j+6]*4096)));
        byte(b[j+7]*128);byte(b[j+8]*255);
      }
    };
    for(let i=0;i<681;i++){
      const pos=at;at+=4*28;const d=track(i/60);word(0);const next=at;at=pos;
      for(const x of [...d.cam,...d.tower,...d.lens,...d.opticalCenter,d.blur,d.split,...d.magic,...d.waves,d.peak,d.veil,d.compression,d.drive])f(x);
      if(at!==pos+4*28)throw Error('stride');at=next;
    }
    let raw='';for(let i=0;i<at;i+=16384)raw+=String.fromCharCode(...new Uint8Array(data,i,Math.min(16384,at-i)));
    return {plain,sky,veinsPNG,track:btoa(raw),count};
  },atlas);
  await b.close();
  for(const [name,key] of [['Icefield','plain'],['Sky','sky'],['Veins','veinsPNG']])save(name+'.png',Buffer.from(assets[key].split(',')[1],'base64'));
  const track=Buffer.from(assets.track,'base64');if(track.readInt16LE(0)!==2418)throw Error('mesh changed');
  save('Spire.bin',track);console.log('806 triangles, 681 ticks, particles',assets.count,'bytes',track.length);
})();
