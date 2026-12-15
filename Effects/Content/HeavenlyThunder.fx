// ThunderRenderer 在每批顶点提交前提供世界到裁剪空间的矩阵和一个屏幕像素的世界宽度。
// 雷道/精灵使用 s0 = CloudNoise.R (LinearWrap)，s1 = KL 九帧短电弧图集 (LinearClamp)。
float4x4 worldToClip;
float px = 1;
float2 strokePadding; // ThunderBatch.StrokePadding，宽度倍率和额外抗锯齿像素，与 CPU 包围框一致。
float3 lightGain; // ThunderRenderer.Submit 为每一批提供线段、光斑或粒子的 RGB 强度。
sampler2D fieldSampler : register(s0);
sampler2D arcAtlas : register(s1);
float fieldNoise(float2 p) { return tex2Dlod(fieldSampler,float4((p+.5)/256.,0,0)).r; }
float sq(float x) { return x*x; }
float peak(float x) { return exp2(-x*x); }

struct Input {float2 corner:POSITION0; float4 rect:TEXCOORD0; float4 info:TEXCOORD1; float4 light:TEXCOORD2;};
struct V {float4 pos:POSITION0; float2 q:TEXCOORD0; float4 a:TEXCOORD1; float4 b:TEXCOORD2; float4 c:TEXCOORD3;};
float4 project(float2 xy) { return mul(float4(xy,0,1),worldToClip); }
V Stroke(Input i) {
    V o;
    float2 axis=i.rect.zw-i.rect.xy;
    float len=length(axis), pad=max(i.info.x,i.info.y)*strokePadding.x+px*strokePadding.y;
    float2 d=axis/max(.0001,len);
    o.q=i.corner*float2(len*.5+pad,pad);
    o.pos=project(i.rect.xy+axis*.5+d*o.q.x+float2(-d.y,d.x)*o.q.y);
    o.q.x+=len*.5;
    o.a=float4(len,i.rect.xy,d.x); o.b=i.info; o.c=i.light;
    return o;
}
V Sprite(Input i) {
    V o;
    float2 d=float2(cos(i.info.x),sin(i.info.x));
    o.q=i.corner*i.rect.zw;
    o.pos=project(i.rect.xy+d*o.q.x+float2(-d.y,d.x)*o.q.y);
    o.a=i.rect; o.b=i.info; o.c=i.light;
    return o;
}
// 由 HeavenlyThunderPreview 的 strokeProgram 和 spriteProgram 移植。
float4 StrokePS(float2 q:TEXCOORD0,float4 a:TEXCOORD1,float4 b:TEXCOORD2,float4 c:TEXCOORD3):COLOR0 {
    float x=clamp(q.x,0.,a.x), f=x/max(.001,a.x);
    float w=lerp(b.x,b.y,f), strength=c.a;
    float s=b.z+x;
    float rough=lerp(.74,1.22,fieldNoise(float2(s*.134,b.w)));
    float erosion=c.b;
    float cut=1.-smoothstep(.0,.37,erosion*1.5-.76*fieldNoise(float2(s*.058,b.w+5.))-.31*fieldNoise(float2(s*.31,b.w)));
    w*=rough*cut;
    float r=length(float2(q.x-x,q.y));
    float aa=.65*px;
    float center=clamp((w-r)/aa+.5,0.,1.)-clamp((-w-r)/aa+.5,0.,1.);
    float shell=peak(r/(1.94*w+aa))*min(1.,w*2./px);
    float edge=peak(r/(3.14*w+aa))*min(1.,w/px);
    float3 hue=lerp(float3(.035,.39,1.),float3(.35,.10,1.),c.r);
    float3 core=lerp(float3(.34,.84,1.),float3(1.08,1.22,1.28),c.g);
    float3 rgb=core*center+hue*shell+float3(.055,.08,.35)*edge;
    return float4(rgb*strength*cut*lightGain,0.);
}
float4 SpritePS(float2 q:TEXCOORD0,float4 a:TEXCOORD1,float4 b:TEXCOORD2,float4 c:TEXCOORD3):COLOR0 {
    float2 p=q/a.zw;
    float r=length(p), glow=0.;
    float3 col=c.rgb;
    if (b.y<1.5) {
        // 局部 +X 为速度方向。圆头与向后渐细的尾焰取并集，边缘按实际像素覆盖率过滤。
        float2 v=q-float2(b.w*.5,0.);
        float reach=clamp(1.+v.x/b.w,0.,1.);
        float width=b.z*reach*(.24+.76*reach);
        float aa=.77*px;
        float head=1.-smoothstep(-aa,aa,length(v)-b.z);
        float tail=smoothstep(-aa,aa,width-abs(v.y))-smoothstep(-aa,aa,-width-abs(v.y));
        tail*=1.-smoothstep(-b.z*.5,0.,v.x);
        float body=max(head,tail*(.55+.45*reach));
        float aura=exp2(-dot(v,v)/sq(1.61*b.z+aa*.45));
        glow=body+.34*aura;
        col=lerp(float3(.066,.39,1.),col,reach);
        col=lerp(col,float3(.91,1.,1.),head*.95);
    } else if (b.y<2.5) {
        // 四角呈曲线的星芒，光心尖锐，星尖有一层蓝色的薄边。
        float2 s=abs(p);
        float m=max(s.x,s.y), n=min(s.x,s.y);
        float w=b.z*sq(1.-m)/(.14+3.*m);
        float aa=max(.0002,px/min(a.z,a.w));
        float star=1.-smoothstep(max(.0,w-aa),w+aa,n);
        float ray=exp2(-n/(w*2.7+aa));
        float tip=1.-smoothstep(.54,1.,m);
        glow=tip*(star+.55*ray)+peak(r*5.5)*.36;
        // 接地星芒在表面收住下端。普通施法星芒保留完整四角。
        glow*=1.-b.w*smoothstep(0.,px*2.,q.y);
        col=lerp(col,float3(1,1,1),star*.72);
    } else if (b.y<3.5) {
        float2 dir=p/max(.0001,r);
        float mask=fieldNoise(dir*9.+b.w), fine=fieldNoise(dir*37.+b.w);
        float crest=.87+.006*(mask-.5)+.004*(fine-.5);
        float d=(r-crest)*a.z;
        float width=max(b.z,px*.75);
        float fade=smoothstep(b.w-.35,b.w+.04,mask*.72+fine*.28);
        float x=d/width;
        float inner=exp2(-abs(x)*(d<0.?.24:1.));
        float stream=peak((d+a.z*(.017+.063*mask))/(width*.58)) * smoothstep(.3,.82,fine);
        glow=(peak(x)*1.18+inner*(.21+.28*fine)+stream*.85)*fade;
        col=lerp(col,float3(.76,.98,1.),peak(x)*.86);
        glow*=1.-smoothstep(.94,1.,r);
    } else if (b.y<4.5) {
        // 迎着喷射方向收成尖端，根部先烧蚀。两侧斜率不同，保留参差的刃口。
        float u=p.x*.5+.5;
        float mid=b.z*min(u*3.6,1.-u);
        float span=min(u*2.9,1.-u)*.86;
        float side=(p.y-mid)*a.w;
        float aa=.78*px;
        float fill=smoothstep(-aa,aa,span*a.w-abs(side))-smoothstep(-aa,aa,-span*a.w-abs(side));
        float edge=peak((side-span*a.w*.68)/(.16*span*a.w+aa));
        float fade=smoothstep(b.w-.14,b.w+.11,u);
        glow=fade*(fill*(.79+.32*u)+.35*edge*fill);
        col=lerp(col,float3(.86,.97,1.),.28+.6*u);
    } else {
        // 九帧图集的原始覆盖率在 alpha 通道。留在帧内采样，避免相邻帧串色。
        float2 cell=float2(fmod(b.z,3.),floor(b.z/3.));
        float2 uv=(cell+.5+p*float2(.48*b.w,.48))/3.;
        float arc=tex2Dlod(arcAtlas,float4(uv,0,0)).a;
        glow=arc;
        col=lerp(col,float3(.68,.89,1.),arc*.84);
    }
    return float4(col*glow*c.a*lightGain,0.);
}
technique Lines {pass P {VertexShader=compile vs_3_0 Stroke(); PixelShader=compile ps_3_0 StrokePS();}}
technique Sprites {pass P {VertexShader=compile vs_3_0 Sprite(); PixelShader=compile ps_3_0 SpritePS();}}

// 宽光晕独立成批。
float4 GlowPS(float2 q:TEXCOORD0,float4 a:TEXCOORD1,float4 b:TEXCOORD2,float4 c:TEXCOORD3):COLOR0 {
    float r=length(q/a.zw);
    float glow=max(0.,exp2(-6.5*r*r)-.011)*(1.-smoothstep(.82,1.,r));
    return float4(c.rgb*glow*c.a*lightGain,0.);
}
technique Glows {pass P {VertexShader=compile vs_3_0 Sprite(); PixelShader=compile ps_3_0 GlowPS();}}
