sampler iChannel0 : register(s0);
sampler iChannel1 : register(s1);//遮罩，直接绘制
sampler iChannel2 : register(s2);//噪声，用于扰动内部形状
sampler iChannel3 : register(s3);//噪声，用于扰动整个球体
sampler iChannel4 : register(s4);//消融噪声

float2 TotalDrawSize;//整体绘制尺寸缩放，避免扰动后出框
float DistortStrength;//内部形状扰动强度
float2 DistortTiling;//内部扰动采样平铺
float2 DistortUTime;//内部扰动滚动

float ShapeDistortStrength;//球体形状扰动强度（影响球体轮廓）
float2 ShapeDistortTiling;//球体形状扰动采样平铺
float2 ShapeDistortUTime;//球体形状扰动滚动

float RotWorldX;
float RotWorldY;
float RotWorldZ;
float RotLocalX;
float RotLocalY;
float RotLocalZ;

bool clipImageX = false;
bool clipImageY = false;

//内部纹理缩放
float2 ImageScale;
//遮罩纹理缩放
float2 MaskScale;

//纹理风格化颜色，水球使用两种蓝色以及白色
float4 ColorA;
float4 ColorB;
float4 ColorC;
//风格化阈值
float2 ColorThreshold;
//纹理渐变范围
float smoothWidth;
//纹理流动
float2 ImageUTime;

//消融阈值
float FadeThreshold;
// WaterBall.DrawBall supplies both uniforms before each pass. xy: inverse widths (px), z: halo opacity, w: inverse fade fraction.
float4 RevealContour;
float3 RevealTint; // RGB scaled by the current C# brightness.
//消融贴图大小
float2 FadeTiling = float2(1.0f, 1.0f);

// 风格化边缘反射：强度和衰减独立调节，不改变原水体配色与不透明度。
float FresnelStrength;
float FresnelPower;

// WaterBall.DrawBall supplies the RGB tint; coverage stays independent of exposure.
float4 MainPS(float2 texCoord : TEXCOORD0, float4 tint : COLOR0) : COLOR0
{
    //RotWorldX = iTime*2.0f;
    const float PI = 3.14159265;

    float2 uv = (texCoord * 2.0 - 1.0) / max(TotalDrawSize, float2(0.0001, 0.0001));
    float2 shapeNoiseUV = uv * ShapeDistortTiling + ShapeDistortUTime;
    float2 shapeNoise = tex2D(iChannel3, frac(shapeNoiseUV)).rg * 2.0 - 1.0;
    float2 shapeUV = uv + shapeNoise * ShapeDistortStrength;
    float r2 = dot(shapeUV, shapeUV);
    float edgeWidth = max(fwidth(r2), 0.0005);
    if (r2 > 1.0)
    {
        return float4(0.0, 0.0, 0.0, 0.0);
    }

    float z = sqrt(saturate(1.0 - r2));
    float3 posFront = float3(uv.x, uv.y, z);

    float2 noiseUVFront = posFront.xy * DistortTiling + DistortUTime;
    float2 noiseFront = tex2D(iChannel2, frac(noiseUVFront)).rg * 2.0 - 1.0;
    // 反射与轮廓共用球面，只加少量水波起伏，不随内部贴图旋转。
    float3 surfaceNormal = normalize(float3(shapeUV + noiseFront * 0.018, z));
    posFront.xy += noiseFront * DistortStrength;
    posFront = normalize(posFront);

    float cwx = cos(RotWorldY);
    float swx = sin(RotWorldY);
    float cwy = cos(RotWorldX);
    float swy = sin(RotWorldX);
    float cwz = cos(RotWorldZ);
    float swz = sin(RotWorldZ);

    float clx = cos(RotLocalY);
    float slx = sin(RotLocalY);
    float cly = cos(RotLocalX);
    float sly = sin(RotLocalX);
    float clz = cos(RotLocalZ);
    float slz = sin(RotLocalZ);

    float3 worldXFront = float3(posFront.x, posFront.y * cwx - posFront.z * swx, posFront.y * swx + posFront.z * cwx);
    float3 worldYFront = float3(worldXFront.x * cwy + worldXFront.z * swy, worldXFront.y, -worldXFront.x * swy + worldXFront.z * cwy);
    float3 worldZFront = float3(worldYFront.x * cwz - worldYFront.y * swz, worldYFront.x * swz + worldYFront.y * cwz, worldYFront.z);

    float3 localXFront = float3(worldZFront.x, worldZFront.y * clx - worldZFront.z * slx, worldZFront.y * slx + worldZFront.z * clx);
    float3 localYFront = float3(localXFront.x * cly + localXFront.z * sly, localXFront.y, -localXFront.x * sly + localXFront.z * cly);
    float3 localZFront = float3(localYFront.x * clz - localYFront.y * slz, localYFront.x * slz + localYFront.y * clz, localYFront.z);

    float uFront = atan2(localZFront.x, localZFront.z) / (2.0 * PI) + 0.5;
    float vFront = asin(localZFront.y) / PI + 0.5;
    

    float2 scale = max(ImageScale, float2(0.0001, 0.0001));
    float2 scaledUVFront = (float2(uFront, vFront) - 0.5) / scale + 0.5;
    
    bool outFrontX = clipImageX && (scaledUVFront.x < 0.0 || scaledUVFront.x > 1.0);
    bool outFrontY = clipImageY && (scaledUVFront.y < 0.0 || scaledUVFront.y > 1.0);


    float4 frontColor = (outFrontX || outFrontY) ? float4(0.0, 0.0, 0.0, 0.0) : tex2D(iChannel0, scaledUVFront+frac(ImageUTime));

    float2 fadeUVFront = (float2(uFront, vFront) - 0.5) / FadeTiling + 0.5;
    float4 fadeColor = (outFrontX || outFrontY) ? float4(0.0, 0.0, 0.0, 0.0) : tex2D(iChannel4, fadeUVFront);
    // Screen-space distance to the moving noise contour. Bound the footprint at UV seams and flat peaks.
    float footprint = clamp(fwidth(fadeColor.r), 0.009, 0.055);
    float distancePx = (fadeColor.r - FadeThreshold) / footprint;
    float activity = saturate(min(FadeThreshold, 1.0 - FadeThreshold) * RevealContour.w);
    float halo = saturate(1.0 + distancePx * RevealContour.x);
    float body = saturate(distancePx + 0.5);
    float revealAlpha = (FadeThreshold <= 0.0) ? 1.0 : lerp(halo * halo * RevealContour.z * activity, 1.0, body);
    float revealEdge = saturate(1.0 - distancePx * RevealContour.y) * activity;
    if (revealAlpha <= 0.0 || FadeThreshold >= 1.0)
        return float4(0.0, 0.0, 0.0, 0.0);

    //最终颜色根据ColorThreshold与frontColor.R进行选择，
    //当frontColor.R>ColorThreshold.X 颜色为ColorA,ColorThreshold.Y<frontColor.R<ColorThreshold.X 颜色为ColorB,
    //当frontColor.R<ColorThreshold.Y 颜色为ColorC
    float t1 = smoothstep(ColorThreshold.y - smoothWidth, ColorThreshold.y + smoothWidth, frontColor.r);
    float t2 = smoothstep(ColorThreshold.x - smoothWidth, ColorThreshold.x + smoothWidth, frontColor.r);
    float4 finalColor = lerp(ColorC, ColorB, t1);
    finalColor = lerp(finalColor, ColorA, t2);

    float2 scale2 = max(MaskScale, float2(0.0001, 0.0001));
    // 使用球体 UV，补偿绘制留白后仍保持原光圈的尺寸与位置。
    float2 scaledUV2 = uv * 0.5 / scale2 + 0.5;
    float4 originalColor = min(finalColor + tex2D(iChannel1, scaledUV2), float4(1.2, 1.2, 1.2, 1.0));

    // 原颜色上额外叠加青白边缘反射。限制在外侧，中心不提亮、不减淡。
    float fresnel = pow(1.0 - saturate(surfaceNormal.z), FresnelPower);
    float rim = fresnel * FresnelStrength * smoothstep(0.45, 0.72, r2);
    float3 waterColor = originalColor.rgb + float3(0.48, 0.85, 1.0) * rim;
    float coverage = 1.0 - smoothstep(1.0 - edgeWidth, 1.0, r2);
    // NonPremultiplied blending: tint the lip and let alpha soften its outer fringe.
    waterColor = lerp(waterColor, RevealTint, revealEdge);
    return float4(waterColor * tint.rgb,
        frontColor.a > 0.0 ? originalColor.a * coverage * revealAlpha : 0.0);
}

technique Technique1
{
    pass Apply
    {
        PixelShader = compile ps_3_0 MainPS();
    }

}
