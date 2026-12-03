// Shared surface: game uses projected strip vertices; the single-ribbon study uses SpriteBatch.
// Material pass: s0 = KL water (R), s1 = displacement (R), s2 = wind1 (A), s3 = body fire ramp.
// Return premultiplied surface + unclamped radiance directly to the KL capture target.
sampler water : register(s0);
sampler displacement : register(s1);
sampler wind : register(s2);
sampler ramp : register(s3);
float Seconds = 0.0;           // Host: elapsed seconds
float Ignition = 1.0;          // Host: 0 = filament, 1 = fully caught
float3 EdgeHDR = float3(11.5, 4.8, .78); // Peak before integrating the subpixel strip.
float EdgePixels = .43; // Width in screen pixels, not in noise units.
float BodyExcess = .16; // Max extra red on the hottest folds.
float EdgeContribution = 1.0; // Preview sets to 0 for the body-only HDR capture.
float DissolveThreshold = .29;
float IgnitionLead = .105; // Existing starting threshold before ignition
float4 FireSurface(float u, float v, float ends, float burning, float swell) {
    float2 flow = float2(u*1.32-Seconds*.21,v*.36);
    float broad = tex2D(displacement,frac(flow)).r;
    float detail = tex2D(water,frac(flow*float2(2.1,1.75)+.17*broad)).r;
    // Transverse-to-longitudinal UVs: wind1's vertical strands shear along the ribbon.
    float fold = tex2D(wind,frac(float2(v*.72 + u*.58 + broad*.38, u*.83-Seconds*.16))).a;
    float top = (.28+.41*broad + .14*detail+.19*fold)*swell;
    float bottom = -(.21+.22*detail+.10*broad)*swell;
    float halfSpan = max(.018, ends*burning);
    float y = v/halfSpan;
    float d = min(top-y,y-bottom);                  // Positive inside the sheet
    float skin = smoothstep(-.025,.025,d)*ends*burning;
    // Shear the erosion field along the surface. It bites through the interior as well as the silhouette.
    float2 cutUV = float2(u*2.65-Seconds*.12, v*1.18+u*.51+.22*(broad-.5));
    float cutNoise = tex2D(displacement,frac(cutUV)).r*.80 + detail*.20;
    float cut = cutNoise - lerp(-IgnitionLead,DissolveThreshold,smoothstep(.22,.90,burning));
    // Integrate the visible half-plane and the narrow surviving rim over the same pixel footprint.
    // Do not multiply edge coverage by cut coverage again: that loses subpixel energy.
    float footprint = max(.0001, fwidth(cut));
    float cutPx = cut / footprint;
    float kept = saturate(cutPx + .5);
    float rimCoverage = kept - saturate(cutPx + .5 - EdgePixels);
    float hotSpots = smoothstep(.40,.76,.58*broad+.42*detail);
    float3 cutLight = EdgeContribution * EdgeHDR * rimCoverage * skin * lerp(.07,1,hotSpots);
    skin *= kept;
    float crest = smoothstep(.31,.85,.59*broad+.46*fold+.22*detail);
    float3 coal = tex2D(ramp,float2(saturate(.09+.60*detail*detail+.36*fold),.5)).rgb;
    // A discontinuous, one-sided hot lip. Darker stretches do not emit a continuous outline.
    float lip = exp2(-27*abs(top-y-.037)) * crest;
    float seam = pow(saturate(fold*.86 + detail*.39),5)*smoothstep(0,.15,d);
    // Ordinary fire colour is not automatically an HDR emitter. Only hot folds slightly exceed white.
    float hotFold = smoothstep(.36,.88,lip + seam*.82);
    float3 surface = coal * float3(.95,.82,.68);
    surface = lerp(surface,float3(1+BodyExcess,.42,.065),hotFold);
    float filament = exp2(-abs(v)*110)*ends*(1-burning);
    return float4(surface*skin + cutLight + filament*float3(1,.66,.21),skin);
}
float4 Material(float2 uv : TEXCOORD0) : COLOR0 {
    float u = (uv.x - .07) / .86;
    float ends = smoothstep(0,.13,u) * (1-smoothstep(.85,1,u));
    // Isolate the surface: one shallow bend, no camera or orbit animation.
    float axis = .55 - .21*(u-.5) + .091*sin(6.283*u+.4);
    float v = (axis-uv.y) / .29;
    float burning = smoothstep(.23*u, .66+.29*u, Ignition);
    return FireSurface(u,v,ends,burning,.52+.40*sin(3.14159*saturate(u)));
}
float4x4 Transform; // World-to-clip matrix supplied before each mantle draw.
float FaceSign = 1; // +1 front, -1 back. Red vertex channel encodes orbital depth.
struct V {float4 position:POSITION0; float4 color:COLOR0; float2 uv:TEXCOORD0;};
V Project(V input) { input.position=mul(input.position,Transform); return input; }
float4 MantlePS(float2 uv:TEXCOORD0,float4 color:COLOR0):COLOR0 {
    // Partition the same strip without double-blending the side-on seam.
    if ((color.r >= .5) != (FaceSign > 0)) discard;
    return FireSurface(uv.x,uv.y,1,1,1)*color.a;
}
technique Ribbon {pass P {PixelShader=compile ps_3_0 Material();}}
technique Mantle {pass P {VertexShader=compile vs_3_0 Project(); PixelShader=compile ps_3_0 MantlePS();}}
// Tail pass: s0 is the packed SoftGlow PNG, not water. Its alpha is the transverse pen profile.
float3 TailEmissionGain = float3(1,1,1); // Set per tail pass: HDR gather gain; alpha remains stroke coverage.
float4 TailPS(float2 uv:TEXCOORD0,float4 color:COLOR0):COLOR0 {
    return float4(color.rgb * TailEmissionGain, color.a) * tex2D(water,uv).a;
}
technique Tail {pass P {VertexShader=compile vs_3_0 Project(); PixelShader=compile ps_3_0 TailPS();}}
