// Bath Day lake. Gentle rolling waves, shallow-to-deep colour from the scene
// depth, foam where the water meets the bank, a sky fresnel and a sun glint.
Shader "TinyGiant/Lake Water"
{
    Properties
    {
        _Shallow ("Shallow", Color) = (.36, .72, .74, .55)
        _Deep ("Deep", Color) = (.06, .26, .36, .93)
        _Sky ("Sky reflection", Color) = (.78, .88, .96, 1)
        _DepthRange ("Depth range (m)", Float) = 7
        _WaveAmp ("Wave height", Float) = .18
        _Ripple ("Ripple strength", Range(0, 1)) = .35
        _Foam ("Foam width (m)", Float) = .9
        _Splash ("Splash ring (xyz pos, w age)", Vector) = (0, -999, 0, 9)
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent-10" "RenderPipeline" = "UniversalPipeline" }
        Pass
        {
            Name "Water"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Shallow, _Deep, _Sky;
                float _DepthRange, _WaveAmp, _Ripple, _Foam;
                float4 _Splash;
            CBUFFER_END

            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                float4 screenPos : TEXCOORD1;
                float fog : TEXCOORD2;
            };

            // Height and slope of the rolling swell at a world point.
            float3 Swell(float2 p, float t)
            {
                float2 d1 = float2(.8, .6), d2 = float2(-.4, .9), d3 = float2(.95, -.3);
                float f1 = .09, f2 = .14, f3 = .23;
                float a1 = sin(dot(p, d1) * f1 + t * .9), a2 = sin(dot(p, d2) * f2 + t * 1.3), a3 = sin(dot(p, d3) * f3 + t * 1.7);
                float c1 = cos(dot(p, d1) * f1 + t * .9), c2 = cos(dot(p, d2) * f2 + t * 1.3), c3 = cos(dot(p, d3) * f3 + t * 1.7);
                float h = (a1 + a2 * .6 + a3 * .3) * _WaveAmp;
                float2 g = (d1 * f1 * c1 + d2 * f2 * c2 * .6 + d3 * f3 * c3 * .3) * _WaveAmp;
                return float3(h, g);
            }

            Varyings vert(Attributes v)
            {
                Varyings o;
                float3 ws = TransformObjectToWorld(v.positionOS.xyz);
                ws.y += Swell(ws.xz, _Time.y).x;
                o.positionWS = ws;
                o.positionCS = TransformWorldToHClip(ws);
                o.screenPos = ComputeScreenPos(o.positionCS);
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 frag(Varyings i, bool front : SV_IsFrontFace) : SV_Target
            {
                float t = _Time.y;
                float3 sw = Swell(i.positionWS.xz, t);
                // Fine ripples on top of the swell.
                float2 p = i.positionWS.xz;
                float2 rip = float2(sin(p.x * 1.7 + t * 2.1) + sin(p.y * 2.3 - t * 1.6 + p.x * .4),
                                    cos(p.y * 1.9 + t * 1.8) + cos(p.x * 2.6 + t * 2.4 - p.y * .3)) * .06 * _Ripple;
                // Rings spreading from the last big splash.
                float2 toSplash = p - _Splash.xz;
                float sd = length(toSplash);
                float ring = exp(-pow(sd - _Splash.w * 9, 2) * .08) * saturate(1 - _Splash.w / 4);
                rip += (sd > .01 ? toSplash / sd : 0) * ring * .35 * sin(sd * 1.5 - _Splash.w * 12);
                float3 n = normalize(float3(-sw.y - rip.x, 1, -sw.z - rip.y));
                if (!front) n = -n;

                float3 v = normalize(_WorldSpaceCameraPos - i.positionWS);
                float2 uv = i.screenPos.xy / i.screenPos.w;
                float scene = LinearEyeDepth(SampleSceneDepth(uv), _ZBufferParams);
                float surface = i.screenPos.w;
                float depth = max(0, scene - surface);
                float k = saturate(depth / _DepthRange);
                half4 water = lerp(_Shallow, _Deep, k);

                Light sun = GetMainLight();
                float fres = pow(1 - saturate(dot(n, v)), 4);
                half3 col = water.rgb * (.55 + .45 * saturate(dot(n, sun.direction))) * sun.color;
                col = lerp(col, _Sky.rgb, fres * .55);
                float3 hdir = normalize(sun.direction + v);
                col += pow(saturate(dot(n, hdir)), 140) * 1.4 * sun.color;

                // Foam hugging the bank and anything standing in the water.
                float wob = sin(p.x * 2.1 + t * 1.3) * sin(p.y * 1.7 - t) * .35 + .65;
                float foam = (1 - smoothstep(0, _Foam * wob, depth));
                foam = max(foam, ring * step(.6, frac(sd * .35 - _Splash.w)));
                col = lerp(col, half3(.95, .98, 1), saturate(foam) * .85);
                float alpha = saturate(lerp(water.a, 1, fres * .5) + foam * .5);
                col = MixFog(col, i.fog);
                return half4(col, alpha);
            }
            ENDHLSL
        }
    }
}
