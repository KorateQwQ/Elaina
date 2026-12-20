// SpireRenderer 每次绘制显式设置镜头、时间、投影、光照和纹理。
// s0: 背景/场景/云噪声/碎冰距离场；s1: 粒子用预制冰纹，合成用云噪声。场景采样使用 LinearClamp + mip。
sampler2D source : register(s0);
sampler2D crystal : register(s1);
float4 cam, tower, lens, optical, magic, waves;
float4 stage;    // 重击、白光、压力、风压
float4 clock;    // 秒、宽高比校正、冰层深度、世界入场亮度
float4 radial;   // 屏幕中心、总跨度、原图混合权重
float4 view;     // 屏幕尺寸、起手冰核的屏幕位移
float4 mode;     // 空中、冰壁过场、独立场景、冰塔拖影权重

float sq(float x){return x*x;}
float pulse(float x,float w){return exp(-sq(x/w));}
float2 design(float2 uv){return float2((uv.x-.5)*1600*clock.y,uv.y*800);}
float2 project(float2 xy){return float2(xy.x/(800*clock.y),1-xy.y/400);}
float2 contact(){return float2(cam.w,cam.y);}
float3 iceColor(float2 uv){
    float2 p=(design(uv)-contact())*.725/cam.z;
    float2 q=(p+float2(800,634))/float2(1600,800);
    float3 c=tex2D(source,q).rgb;
    c+=float3(.04,.14,.24)*stage.x*pulse(p.x,400)*pulse(p.y,155);
    c*=1-.24*stage.z;
    return c;
}
float4 Plain(float2 uv:TEXCOORD0):COLOR0 {return float4(iceColor(uv),1);}
float4 Shelf(float2 uv:TEXCOORD0):COLOR0 {
    float h=design(uv).y-cam.y;
    float a=smoothstep(0,clock.z,h);
    // 只用同一张冰原逐渐遮住后景实体，透明边沿不额外发光。
    return float4(iceColor(uv)*a,a);
}
float2 turn(float2 p,float angle){return float2(p.x*cos(angle)-p.y*sin(angle),p.x*sin(angle)+p.y*cos(angle));}
float3 cloudLayer(float3 sky,float2 q,float level,float3 shadow,float3 rim){
    float n=tex2D(source,q/16).r,d=n-level;
    float g=tex2D(source,(q+float2(.042,.097))/16).r-n;
    float u=saturate(.31+g*5.5-d*.88+.32*exp(-abs(d)*19));
    float3 col=lerp(shadow,rim,u)+.18*rim*pulse(d-.013,.022);
    return lerp(sky,col,.9*(.55*smoothstep(-.075,.054,d)+.45*smoothstep(-.018,.012,d)));
}
float4 Sky(float2 uv:TEXCOORD0):COLOR0 {
    float2 s=design(uv),vanish=optical.xy-lens.w*tan(lens.x)*float2(sin(tower.w),cos(tower.w));
    float2 q=(s-lerp(vanish,tower.xy,.28))*float2(.0011,.00172);
    float r=length(q),travel=saturate((clock.x-3.65)/1.69)*4.22;
    float2 curl=turn(q,.77*r)/(.62+.052*travel);
    float n=tex2D(source,(curl*3.2+float2(15,21))/16).r;
    float band=r+.43*(n-.5);
    float3 c=lerp(float3(.005,.021,.084),float3(.04,.21,.46),smoothstep(.19,1.25,band));
    c+=float3(.09,.43,.78)*pulse(band-.53,.21);
    c=cloudLayer(c,curl*float2(3.1,4.5)+n+.9,.54+.23*(1-smoothstep(.15,.65,r)),float3(.019,.057,.18),float3(.32,.66,.95));
    c=cloudLayer(c,turn(q,.29*r)*float2(4.7,6.1)/(.8+.14*travel)+float2(3,11),.51+.21*(1-smoothstep(.57,1.12,band)),float3(.041,.135,.35),float3(.82,.95,1));
    c+=float3(.41,.71,.98)*(.23+stage.w*.37)*pulse(band-.61,.12);
    return float4(c,1);
}
struct Mountain { float4 pos:POSITION0; float4 local:TEXCOORD0; float3 eye:TEXCOORD1; float3 normal:TEXCOORD2; };
float3 orient(float3 v){
    float x=cos(lens.y)*v.x-sin(lens.y)*v.z,z=sin(lens.y)*v.x+cos(lens.y)*v.z;
    float2 up=-float2(sin(tower.w),cos(tower.w));
    float2 xy=float2(-up.y,up.x)*x+up*(v.y*sin(lens.x)+z*cos(lens.x));
    return float3(xy,v.y*cos(lens.x)-z*sin(lens.x));
}
Mountain TowerVS(float3 pt:POSITION0,float3 normal:NORMAL0,float4 local:TEXCOORD0){
    Mountain o;
    o.eye=float3((tower.xy-optical.xy)*tower.z/lens.w,tower.z)+orient(pt-float3(0,lens.z,0));
    o.normal=orient(normal);o.local=local;
    float z=o.eye.z;
    o.pos=float4(o.eye.xy*float2(lens.w/(800*clock.y),-lens.w/400)+project(optical.xy)*z,z-5,z);
    return o;
}
float4 TowerPS(float4 local:TEXCOORD0,float3 eye:TEXCOORD1,float3 normal:TEXCOORD2):COLOR0 {
    float h=local.y,ground=h-lens.z;
    clip(ground);
    float3 V=normalize(-eye),N=faceforward(normal,-V,normal);
    float side=dot(N,normalize(float3(-.72,-.6,-.45)));
    float edge=max(0,local.z-abs(local.x)),u=local.x/max(.01,local.z);
    float2 a=local.xy*float2(.0043,.0028)+local.w*3.79;
    float vein=tex2D(source,local.xy*float2(.00147,.000386)+float2(side*.134+local.w*.93,local.w*.247)).r;
    float ghost=tex2D(source,float2(.0012*local.x-.00014*h,.00028*h+.00012*local.x)+.42+side*.09).r;
    float lobe=.4+.32*sin(a.y*3.7+a.x*1.3+side*7.4)+.21*cos(a.y*9.13-a.x*3.1);
    float d=.53+.31*lobe+.18*side+.18*u*u+(vein-.5)*.66+(ghost-.5)*.38;
    float3 c=lerp(float3(.042,.108,.376),float3(.062,.421,.843),smoothstep(.21,.72,d));
    c=lerp(c,float3(.31,.94,1.23),smoothstep(.67,1.23,d));
    float plane=frac(a.y*1.35+a.x*.54+side*.33),cut=frac(a.x*.475-a.y*.47+local.w);
    c+=float3(.46,.67,.64)*((.5-step(plane,cut))*.26+(.5-step(1-plane,cut))*.28+.055*sin(a.x*111+a.y*1.63));
    c*=float3(.52,.72,.86)*(.78+.41*side);
    c+=float3(.026,.09,.26)*(.65+.6*side)+float3(.15,.64,1)*(.78*sq(1-abs(dot(N,V)))+.64*pow(saturate(dot(reflect(-V,N),normalize(float3(.6,-.52,-.6)))),12));
    c+=smoothstep(270,850,h)*float3(.58,1,1.19)*(.74*exp(-edge*.58)+.27*exp(-edge*.063))*(1+.3*sin(clock.x*4+h*.01));
    c+=float3(.22,.73,.98)*exp(-h*.012)*1.25;
    if(mode.x>.5){
        c=lerp(c,float3(.083,.246,.54),smoothstep(980,3400,eye.z)*.87);
        float along=dot(eye.xy*lens.w/eye.z+optical.xy-float2(0,400),float2(sin(tower.w),cos(tower.w)));
        c*=1-smoothstep(5.18,5.244,clock.x-along*.000043);
    }else c+=float3(.24,.69,1.14)*(1.28+.68*stage.x)*stage.z*exp(-ground*.009);
    return float4(c,1);
}
struct Particle {float4 pos:POSITION0;float2 p:TEXCOORD0;float4 look:TEXCOORD1;float2 light:TEXCOORD2;};
Particle ChipVS(float2 corner:POSITION0,float4 box:TEXCOORD0,float4 style:TEXCOORD1,float blur:TEXCOORD2){
    Particle o;float2 a=corner*box.zw;float2 r=float2(cos(style.x),sin(style.x));
    float2 xy=box.xy+float2(r.x*a.x-r.y*a.y,r.y*a.x+r.x*a.y);
    o.pos=float4(project(xy+view.zw),0,1);o.p=corner;o.look=float4(style.yzw,blur);
    float2 l=lerp(contact(),tower.xy,mode.x)-box.xy;o.light=l/max(1,length(l));return o;
}
float4 ChipPS(float2 p:TEXCOORD0,float4 look:TEXCOORD1,float2 light:TEXCOORD2):COLOR0 {
    float type=look.x,seed=look.y,a=look.z,d=dot(p,p);float2 q=abs(p);
    float3 c=float3(.69,.926,1.24);
    if(type>8.5){
        float u=p.x*.5+.5,span=min(7*u,(1-u)*(1-.52*u));
        a*=smoothstep(0,.12,u)*(1-smoothstep(span-.04,span+.04,abs(p.y-seed*span)));c=float3(.21,.64,1);
    }else if(type<.5){a*=exp2(-6.2*d)*1.4;c=lerp(float3(.24,.61,1.22),float3(.97,1.18,1.24),seed);}
    else if(type<1.5){a*=sq(max(0,1-sqrt(q.x)-sqrt(q.y)))*3.6+.24*exp2(-23*d);}
    else if(type<2.5||type>7.5){
        float j=frac(seed*17.6);float2 v=float2(j<.5?-p.x:p.x,p.y);
        float id=floor(saturate(seed)*23.999),group=floor(saturate(seed)*5.999);
        float2 uv=type>7.5?(float2(fmod(group,2),3+floor(group/2))+.5+v*.5)/float2(2,6):
                         (float2(fmod(id,4),floor(id/4))+.5+v/3)/float2(4,12);
        float edge=tex2Dlod(source,float4(uv,0,0)).r-.5;
        float2 grad=float2(ddx(edge),ddy(edge));float pixel=max(.001,length(grad));
        float facing=smoothstep(-.46,.86,-dot(grad,light)/pixel);
        float aa=min(.3,.72*pixel+.28*look.w);a*=smoothstep(-aa,aa,edge);
        float rim=1-smoothstep(0,aa+.019+.046*facing,abs(edge));
        float vein=tex2Dlod(crystal,float4(p*float2(.136,.047)+seed,0,0)).r-.5;
        c=lerp(float3(.012,.054,.165),float3(.041,.185,.427),saturate(.19+.62*j+.15*seed-.22*p.y));
        c+=mode.x*float3(.11,.35,.55)+float3(.24,.46,.64)*vein+float3(.45,.82,1)*rim*facing;
    }else if(type<4.5){a*=1-smoothstep(.17,.74+.24*seed,d);}
    else if(type<5.5){a*=saturate(1-q.y-q.x*1.5)*1.5;}
    else{float angle=atan2(p.y,p.x);float m=fmod(angle+3.66519,1.0472)-.5236;
        float2 r=length(p)*float2(cos(m),abs(sin(m)));
        float f=min(r.y,min(max(abs(r.x-.43-r.y),r.y-.24),max(abs(r.x-.64-r.y),r.y-.17)));
        a*=(1-smoothstep(.034,.107,f))*(1-smoothstep(.76,1,d));}
    return float4(c,saturate(a));
}
float4 Mist(float2 uv:TEXCOORD0):COLOR0 {
    float2 p=(design(uv)-contact())/cam.z;
    float noise=tex2D(source,p*float2(.0007,.00046)+float2(clock.x*.18,0)).r;
    float haze=pulse(p.y+22,66+noise*75);
    float4 ring=abs(p.x)-waves*1430;
    float4 strength=saturate(1-waves)*step(0,waves);
    float wave=dot(exp(-ring*ring*.00016),strength);
    float glow=exp(-abs(p.y+3)*.021)*pulse(p.x,398);
    float tail=saturate((10.55-clock.x)/1.55);
    float a=haze*(.14+noise*.48)*tail;
    float light=(glow*(1.6+stage.x)+wave*haze+stage.x*pulse(length(p),420))*stage.z;
    return float4(float3(.4,.74,1)*a+float3(.54,.87,1)*light,a);
}
float cloud(float2 s,float age,float layer){
    float2 q=(s-float2(0,400))/800;
    q.y=-q.y+q.x*(.19+.24*sin(layer*4))+age*1.81;
    q.x+=age*.41+layer*3.7;
    float n=tex2Dlod(crystal,float4(q*float2(.17,.194),0,0)).r;
    float curl=tex2Dlod(crystal,float4(q*.28+n*.098,0,0)).r;
    float edge=1-smoothstep(.69,1.28,abs(q.y)+(n-.5)*.59+(curl-.5)*.33);
    return max(edge,1-smoothstep(.045,.235,abs(age)))*(1-smoothstep(.78,1.06,abs(age)));
}
float4 Finish(float2 uv:TEXCOORD0,uniform bool casting):COLOR0 {
    float2 s=design(uv);float t=clock.x;
    float3 c=tex2Dlod(source,float4(uv,0,0)).rgb;
    float2 axis=uv-radial.xy,ray=axis*radial.z;
    float lod=log2(max(1,length(ray*view.xy)*.68/15));
    if(!casting && abs(radial.z)>.00001){
        float3 streak=c;float total=1;
        [loop] for(int i=1;i<=15;i++){
            float u=i/15.;float3 v=tex2Dlod(source,float4(uv-ray*u,0,lod)).rgb;
            float shade=1-smoothstep(.12,.65,dot(v,float3(.24,.62,.14)));
            float w=lerp(1,(1.35-.7*u)*(1+2.65*shade*smoothstep(.18,.63,c.g)),mode.w);
            streak+=v*w;total+=w;
        }
        c=lerp(c,streak/total,radial.w);
    }
    if(!casting && mode.z>.5){
        float2 split=optical.w*axis*.0017;
        c.r=lerp(c.r,tex2Dlod(source,float4(uv+split,0,0)).r,.3);
        c.b=lerp(c.b,tex2Dlod(source,float4(uv-split,0,0)).b,.3);
        float level=log2(view.x/1600);
        float3 glow=.24*tex2Dlod(source,float4(uv,0,1.42+level)).rgb+.34*tex2Dlod(source,float4(uv,0,3.2+level)).rgb+
            .28*tex2Dlod(source,float4(uv,0,4.54+level)).rgb+.16*tex2Dlod(source,float4(uv,0,6.14+level)).rgb;
        c+=max(0,glow-.46)*.67;
        c*=1-.38*smoothstep(.069,.636,dot(uv-.5,uv-.5));
    }
    if(casting){
        float2 r=s-magic.xy-view.zw;
        c*=clock.w;
        // 远山视差很弱，世界上边缘还会钳住镜头。让两层薄云沿冰核的上升轨迹向下掠过。
        float altitude=cam.y-645;
        float2 drift=float2(s.x+cam.x,s.y-.19*s.x);
        float farCloud=tex2Dlod(crystal,float4((drift-float2(0,altitude*.57))*float2(.00024,.0011),0,0)).r;
        float nearCloud=tex2Dlod(crystal,float4((drift-float2(0,altitude))*float2(.00032,.0017)+.37,0,0)).r;
        float haze=(.24*smoothstep(.48,.76,farCloud)+.38*smoothstep(.53,.79,nearCloud))*smoothstep(.83,1.82,t);
        c=lerp(c,float3(.62,.83,1),haze*(1-pulse(length(r),185)));
        c+=float3(.36,.78,1)*(exp(-length(r)*.023)+pulse(r.x,1.6)*pulse(r.y,79)+pulse(r.y,1.6)*pulse(r.x,113))*(magic.z+magic.w);
        float travel=t-2.43;
        // 三层共用指令，避免 ps_3_0 展开三份云噪声；跳过尚未入镜或已出镜的云。
        float fog=0;
        [loop] for(int layer=1;layer<=3;layer++){
            float age=layer==1 ? travel/.39 : (layer==2 ? (travel-.32)/.34 : (travel-.67)/.42);
            if(abs(age)<1.06)fog=max(fog,cloud(s,age,layer));
        }
        fog*=.76;
        float density=tex2Dlod(crystal,float4(s*.00046+float2(.03,-t*.49),0,0)).r;
        c=lerp(c,float3(.23,.5,.77)+float3(.8,.63,.42)*density,fog*(1-.52*pulse(length(r),135)));
    }
    if(t>2.9&&t<4.1){
        float fog=cloud(s,(t-3.43)/.39,0);
        float n=tex2Dlod(crystal,float4(s*float2(.00023,.00031)+float2(.06,t*.29),0,0)).r;
        c=lerp(c,lerp(float3(.34,.57,.834),float3(.965,.997,1.05),smoothstep(.1,.82,n)),fog);
        c+=float3(.3,.68,1)*pulse(t-3.68,.094)*pulse(length(s-float2(5,346)),580);
    }
    c*=1-smoothstep(5.18,5.28,t)*(1-smoothstep(5.41,5.56,t));
    if(t>6.083&&t<6.228){
        float ink=smoothstep(.55,.68,dot(c,float3(.25,.55,.20))+stage.x*.25);
        c=lerp(float3(.002,.007,.025),float3(.96,.98,1),t<6.15?ink:1-ink);
    }
    c=lerp(c,float3(1,1,1),stage.y);
    return float4(c,1);
}
struct ScreenVertex {float4 pos:POSITION0;float2 uv:TEXCOORD0;};
ScreenVertex ScreenVS(float4 pos:POSITION0){
    // 即使只提交屏幕下方的冰面，采样坐标也与整幅背景严格对齐。
    ScreenVertex o;o.uv=pos.xy/view.xy;o.pos=float4(o.uv*float2(2,-2)+float2(-1,1),0,1);return o;
}
technique PlainPass {pass P {VertexShader=compile vs_3_0 ScreenVS();PixelShader=compile ps_3_0 Plain();}}
technique ShelfPass {pass P {VertexShader=compile vs_3_0 ScreenVS();PixelShader=compile ps_3_0 Shelf();}}
technique SkyPass {pass P {VertexShader=compile vs_3_0 ScreenVS();PixelShader=compile ps_3_0 Sky();}}
technique MountainPass {pass P {VertexShader=compile vs_3_0 TowerVS();PixelShader=compile ps_3_0 TowerPS();}}
technique ParticlePass {pass P {VertexShader=compile vs_3_0 ChipVS();PixelShader=compile ps_3_0 ChipPS();}}
technique MistPass {pass P {VertexShader=compile vs_3_0 ScreenVS();PixelShader=compile ps_3_0 Mist();}}
technique CastPass {pass P {VertexShader=compile vs_3_0 ScreenVS();PixelShader=compile ps_3_0 Finish(true);}}
technique FinishPass {pass P {VertexShader=compile vs_3_0 ScreenVS();PixelShader=compile ps_3_0 Finish(false);}}
