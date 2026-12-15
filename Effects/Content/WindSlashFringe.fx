// WindSlashDrawing binds the baked, tileable WindSlashFlow RGB field with LinearWrap.
sampler2D Field : register(s0);
float4x4 Transform; // Per draw: blade tip / flight axis -> camera -> viewport.
float Phase = 0;    // Per draw, one texture cycle in 144 ticks.
float Appear = 1;
float Thickness = 1;
float Power = 1;
float Reach = 1;
float Density = 1;
float Glow = .94;
// Structure of arrays: four simultaneous streaks per group, three groups.
// C# binds every slot before Trail, including the unused lanes with zero gain.
float4 Gusts[12]; // height, inverse length, width, gain

struct Pixel {
    float4 Position : SV_POSITION;
    float4 Coord : TEXCOORD0;
};

Pixel Project(float2 position : POSITION0, float4 coord : TEXCOORD0)
{
    Pixel output;
    output.Position = mul(float4(position, 0, 1), Transform);
    output.Coord = coord;
    return output;
}

// The pink palette of WindSlashPreview. RGB is already weighted by coverage;
// light outside the silhouette contributes RGB without obscuring the scene.
float3 Pink(float3 c)
{
    return float3(c.b, lerp(c.g, c.b, .06), lerp(c.r, c.b, .61));
}

float4 Ring(Pixel p) : COLOR0
{
    float radius = p.Coord.x, theta = p.Coord.y;
    float tip = 1 - smoothstep(1.06, 1.89, abs(theta));
    float taper = cos(.86 * theta);
    float depth = max(0, radius) / (Thickness * (.16 + .84 * taper * taper));
    float2 flow = float2(.48 * radius - 2 * Phase, .36 * theta + .025 * sin(6.2831853 * Phase + 5 * theta));
    float2 swirl = tex2D(Field, flow).rg - .5;
    float grain = tex2D(Field, flow * float2(1, 1.5) + swirl * .16).g;
    float wave = depth * (1 + smoothstep(.035, .18, depth) * (.13 - .79 * swirl.x - .89 * (grain - .5)));
    float heat = (.78 * exp(-pow(abs(depth * 12), 1.72)) + .86 * exp(-wave * 7.3)) * (1 - smoothstep(.18, .55, radius));
    float accent = .54 * exp(-abs(wave - .158) * 73) * smoothstep(.3, .65, grain) * (1 - smoothstep(.2, .52, radius));
    float3 color = float3(.34, .076, .62) * smoothstep(.015, .32, heat);
    color = lerp(color, float3(.76, .55, .9), smoothstep(.16, .67, heat));
    color = lerp(color, float3(1, .96, 1), smoothstep(.53, 1.17, heat));
    color *= lerp(float3(.68, .34, .91), 1, smoothstep(0, .035, depth));
    color += float3(.76, .62, 1) * accent;
    float aa = smoothstep(0, max(fwidth(radius), .006), radius);
    float alpha = smoothstep(.05, .63, heat) * aa;
    // Short local corona independent of KL's scene-wide, optional Bloom.
    float rim = exp(-abs(radius) * 14) * (1 - smoothstep(.24, .4, abs(radius))) * (.3 + .7 * taper * taper);
    float3 light = float3(1, .15, .82) * Glow * (.52 * rim + .12 * heat * aa);
    return float4(Pink(color) * aa + light, alpha) * (Appear * tip);
}

float Ridges(float4 row, float4 lengthInv, float4 width, float4 gain, float y, float d, float grain, float pixelWidth)
{
    float4 t = d * lengthInv;
    float4 fade = saturate(1 - t);
    float4 w = width * fade * (.31 + .69 * exp(-5 * t)) * (.54 + .82 * grain);
    float4 inv = 1 / (pixelWidth + w * .28);
    float4 center = .5 + (y - row) * inv;
    float4 core = w * inv * .16, band = w * inv * .78;
    core = saturate(center + core) - saturate(center - core);
    band = saturate(center + band) - saturate(center - band);
    float glint = .39 + .53 * smoothstep(.38, .77, grain);
    return dot((glint * core + (.15 + .36 * grain) * band) * pow(abs(fade), .63), gain);
}

float4 Trail(Pixel p) : COLOR0
{
    float lag = p.Coord.x, y = p.Coord.y, u = p.Coord.z, x = p.Coord.w;
    float d = lag / Reach, v = y * Density;
    float3 coarse = tex2D(Field, float2(.15 * x - 2 * Phase, .75 * v)).rgb;
    float3 fine = tex2D(Field, float2(.125 * x - 2 * Phase, 3.7 * v + .075 * coarse.r)).rgb;
    float grain = smoothstep(.16, .81, .63 * fine.g + .37 * coarse.b);
    float strand = smoothstep(.42 + .21 * d, .59 + .23 * d, .58 * coarse.g + .28 * fine.g + .14 * fine.b);
    float sweep = 0, pixelWidth = max(fwidth(y), .001);
    [unroll] for (int i = 0; i < 12; i += 4)
        sweep += Ridges(Gusts[i], Gusts[i+1], Gusts[i+2], Gusts[i+3], y, d, grain, pixelWidth);
    float2 fiber = tex2D(Field, float2(.052 * x - Phase, 1.83 * v)).rg;
    float barb = smoothstep(.37 + .31 * d, .49 + .31 * d, .54 * fiber.g + .31 * fiber.r + .15 * fine.g);
    float root = exp(-d * 6.4) * (.68 + .34 * grain);
    float brush = (.38 * strand + .51 * barb) * exp(-1.49 * d) * (.32 + .76 * grain);
    float wind = sweep * (.6 + .61 * grain);
    float envelope = (1 - smoothstep(.7, 1, u)) * (1 - smoothstep(.81, 1, abs(y)));
    float aa = smoothstep(0, max(.006, fwidth(lag)), lag);
    float3 color = float3(.48, .17, .91) * root + float3(.65, .42, 1) * brush + float3(.85, .76, 1.06) * wind;
    float alpha = saturate(.86 * root + .6 * brush + .77 * wind);
    float gain = envelope * aa * Appear * Power;
    float3 light = float3(1, .16, .82) * Glow * (.25 * root + .12 * brush + .08 * wind);
    return float4((Pink(color) + light) * gain, saturate(alpha * gain));
}

technique WindSlash {
    pass Tail { VertexShader = compile vs_3_0 Project(); PixelShader = compile ps_3_0 Trail(); }
    pass Blade { VertexShader = compile vs_3_0 Project(); PixelShader = compile ps_3_0 Ring(); }
}
