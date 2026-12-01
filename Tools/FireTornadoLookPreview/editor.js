'use strict';
const $ = id => document.getElementById(id);
const groups = {
  '出场': [ ['散场数量','只','Count',0,null,1], ['出生水平跨度','px','WidthSpread',0,1440,1], ['出生垂直跨度','px','HeightSpread',0,1440,1], ['相邻出场间隔','帧','Interval',1,46,1], ['常态生成间隔','帧 · 0 关闭','AmbientInterval',0,240,1] ],
  '飞行': [ ['初始速度','px / 帧',['SpeedMin','SpeedMax'],0,8,.05], ['散场绕行角速度','弧度 / 帧','TurnSpeed',0,.18,.001], ['散场轨道半径','火星轨道倍率','Radius',.05,1.6,.01], ['散场基础寿命','帧','Lifetime',20,240,1] ],
  '蝶翼': [ ['基础翼长','px',['SizeMin','SizeMax'],2,64,.1], ['振翅角速度','弧度 / 帧','FlapSpeed',0,.8,.01] ]
};
let config, timing, tab='出场', seed=crypto.getRandomValues(new Uint32Array(1))[0]>>>1, tick, playing=true, revision=0, dirty=true, busy=false, lastTime=0, shown=false;
let baseline, savedNotice='';
let timeline, drawWings, lastDrawn=-1;
const status=(text,error=false)=>{ $('status').textContent=text; $('status').dataset.error=error; };
async function request(url, data) {
  const response=await fetch(url,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  if(!response.ok) throw Error(`渲染服务返回 ${response.status}`);
  return response;
}
function invalidate(){dirty=true;}
function changed(){savedNotice='';reloadTimeline(); updateInfo();}
function startTick(){return $('scope').value==='all'?1:timing.Life-timing.Fade+timing.Start;}
function updateClock(){
  const frame=Math.round(tick);$('time').value=frame;
  $('stamp').textContent=`第 ${frame} 帧 · ${frame>timing.Life?'余焰':frame>timing.Life-timing.Fade?'消融':'常态'}`;
}
function updateInfo(){
  const t=$('time'); t.min=startTick(); t.max=timing.Life+Math.ceil(config.Lifetime*1.1)+6;
  tick=Math.min(+t.max,Math.max(+t.min,tick)); updateClock();
  const slots=timing.Fade-timing.Start;
  const interval=Math.min(config.Interval,(slots-1)/Math.max(1,config.Count-1));
  const cadence=config.Count>slots?`${config.Count} 只分批在 ${slots} 帧内放出。`:`散场平均每 ${Number(interval.toFixed(1))} 帧放出一只。`;
  $('note').textContent= tab==='出场' && config.Count>1 ? cadence : tab==='飞行'?'初始速度相对龙卷中心；每只蝶在区间内独立取值。':tab==='蝶翼'?'翼长从翼根量至翼尖。散场蝶按基础翼长放大 1.27 倍。':'';
  if(shown) status(savedNotice || (JSON.stringify(config)===JSON.stringify(baseline)?'当前为项目值':'预览中 · 有未保存的修改'));
}
function controls(){
  const host=$('controls');host.replaceChildren();
  for(const b of document.querySelectorAll('[role=tab]'))b.setAttribute('aria-selected',String(b.textContent===tab));
  for(const [title,unit,key,min,max,step] of groups[tab]){
    const box=document.createElement('div');box.className='group';host.append(box);
    const head=document.createElement('div');head.className='line';box.append(head);
    const label=document.createElement('label');label.textContent=title;head.append(label);
    const u=document.createElement('span');u.className='unit';u.textContent=unit;label.append(u);
    const keys=Array.isArray(key)?key:[key];let target=head;
    if(keys.length>1){target=document.createElement('div');target.className='pair';box.append(target);}
    keys.forEach((k,i)=>{
      const holder=keys.length>1?document.createElement('div'):target;if(holder!==target)target.append(holder);
      const name=title+(keys.length>1?(i?'上限':'下限'):'');
      const num=document.createElement('input'), slider=document.createElement('input');
      num.id=k;num.type='number';num.className='value';slider.type='range';
      if(keys.length>1){const cap=document.createElement('label');cap.htmlFor=k;cap.textContent=i?'最大':'最小';cap.append(num);holder.append(cap);}else{label.htmlFor=k;holder.append(num);}
      (keys.length>1?holder:box).append(slider);
      for(const input of [num,slider]){input.min=min;input.max=max;input.step=step;input.value=config[k];input.setAttribute('aria-label',name);}
      function set(input){
        if(!input.value || !Number.isFinite(input.valueAsNumber))return;
        let v=Math.min(max,Math.max(min,input.valueAsNumber));v=Number((Math.round(v/step)*step).toFixed(4));
        if(keys.length>1){const peer=keys[1-i];if((!i&&v>config[peer])||(i&&v<config[peer])){config[peer]=v;const other=$(peer);other.value=v;other.closest('.pair>div').querySelector('[type=range]').value=v;}}
        config[k]=v;slider.value=v;if(input!==num)num.value=v;changed();
      }
      slider.oninput=()=>set(slider);num.oninput=()=>set(num);num.onblur=()=>{num.value=config[k];};
    });
  }
  updateInfo();
}
function toggle(value){playing=value;$('play').textContent=playing?'暂停':'播放';lastTime=performance.now();}
async function reloadTimeline(){
  const version=++revision;if(busy)return;busy=true;
  try {
    const response=await request('/timeline',{Settings:{...config},Seed:seed});
    const buffer=await response.arrayBuffer();if(version!==revision)return;
    const counts=new Int32Array(buffer),poses=new Float32Array(buffer),end=counts[0],offsets=new Uint32Array(end+2);
    let cursor=1;
    for(let i=1;i<=end;i++){const count=counts[cursor++];offsets[i]=cursor;cursor+=count*14;}
    if(cursor!==counts.length)throw Error('蝴蝶轨迹长度有误');
    offsets[end+1]=cursor+1;timeline={poses,offsets,end};shown=true;invalidate();updateInfo();
  } catch(e){status(e.message,true);} finally {busy=false;if(version!==revision)reloadTimeline();}
}
function loop(now){
  if(playing && shown && !document.hidden){tick+=(now-lastTime)*.060*Number($('rate').value);if(tick>+$('time').max)tick=startTick();}
  lastTime=now;
  if(timeline&&!document.hidden){
    const frame=Math.min(timeline.end,Math.round(tick));
    if(dirty||frame!==lastDrawn){drawWings(timeline.poses,timeline.offsets[frame],timeline.offsets[frame+1]-1,$('view').value==='full'?.51:1,$('light').value==='light');lastDrawn=frame;dirty=false;updateClock();}
  }
  requestAnimationFrame(loop);
}
async function init(){
  const pen=new Image();pen.src='/pen.png';
  const [settings,clock,shape]=await Promise.all(['/settings','/timing','/shape'].map(async url=>(await request(url)).json()));
  await pen.decode();drawWings=makeWingRenderer($('screen'),shape,pen);
  baseline=settings;config={...baseline};timing=clock;tick=timing.Life+5;
  groups['出场'][0][4]=timing.MaxCount;
  for(const name of Object.keys(groups)){const b=document.createElement('button');b.textContent=name;b.setAttribute('role','tab');b.onclick=()=>{tab=name;controls();};document.querySelector('.tabs').append(b);}
  controls();$('seed').textContent=seed;
  $('view').onchange=$('light').onchange=invalidate;
  $('scope').onchange=()=>{tick=startTick();updateInfo();invalidate();};
  $('play').onclick=()=>{toggle(!playing);dirty=true;};$('replay').onclick=()=>{tick=startTick();invalidate();toggle(true);updateInfo();};
  $('shuffle').onclick=()=>{seed=crypto.getRandomValues(new Uint32Array(1))[0]>>>1;$('seed').textContent=seed;reloadTimeline();};
  $('time').oninput=()=>{toggle(false);tick=+$('time').value;invalidate();updateClock();};
  $('restore').onclick=async()=>{baseline=await (await request('/settings')).json();config={...baseline};savedNotice='已还原项目值';controls();reloadTimeline();};
  $('save').onclick=async()=>{const snapshot={...config};await request('/settings',snapshot);baseline=snapshot;savedNotice='已写入项目，重新构建并加载模组后生效';updateInfo();};
  $('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(config,null,2)+'\n'],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='FireButterflies.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  document.addEventListener('visibilitychange',()=>{lastTime=performance.now();});await reloadTimeline();lastTime=performance.now();requestAnimationFrame(loop);
}
window.addEventListener('unhandledrejection',e=>status(String(e.reason),true));
init().catch(e=>status(location.protocol==='file:'?'请通过启动脚本打开此页面，以读取项目配置和粒子轨迹。':e.message,true));
