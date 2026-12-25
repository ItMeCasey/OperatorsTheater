#version 330
#extension GL_ARB_separate_shader_objects : require

#include <minecraft:globals.glsl>

uniform sampler2D InSampler;

layout(location = 0) in vec2 texCoord;

layout(std140) uniform SamplerInfo {
    vec2 OutSize;
    vec2 InSize;
};

// x: how wet the eyes' view is, 0 to 1. y: 1 to keep drops to the edges, for those with something over their eyes.
layout(std140) uniform RainConfig {
    vec4 Wet;
};

layout(location = 0) out vec4 fragColor;

vec3 hash3(vec2 at) {
    vec3 p = fract(vec3(at.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yzz) * p.zyx);
}

// how much of a drop may sit here
float room(vec2 uv) {
    return Wet.y > 0.5 ? smoothstep(0.34, 0.52, length(uv - 0.5)) : 1.0;
}

// what the drop over this pixel bends, covers, darkens and lights
vec2 bend = vec2(0.0);
float cover = 0.0;
float rim = 0.0;
float glint = 0.0;

void drop(vec2 p, vec2 center, float radius, float strength) {
    vec2 d = (p - center) / radius;
    // heavier at the bottom
    d.y *= d.y > 0.0 ? 1.12 : 0.92;
    float r = length(d);
    if (r >= 1.0) {
        return;
    }
    float inside = smoothstep(1.0, 0.82, r) * strength;
    if (inside <= cover) {
        return;
    }
    cover = inside;
    bend = d * radius * (0.6 + 1.4 * r * r) * inside;
    rim = smoothstep(0.55, 1.0, r) * inside;
    vec2 spot = d - vec2(-0.3, 0.4);
    vec2 back = d - vec2(0.2, -0.55);
    glint = (exp(-dot(spot, spot) * 22.0) + 0.45 * exp(-dot(back, back) * 12.0)) * inside;
}

void main() {
    float aspect = InSize.x / InSize.y;
    vec2 p = texCoord * vec2(aspect, 1.0);
    float time = GameTime * 1200.0;
    float wet = Wet.x;

    // drops that run: they hang, slide faster, and leave beads where they were
    float wiped = 0.0;
    float column = floor(p.x * 7.0);
    for (float side = -1.0; side <= 1.0; side += 1.0) {
        float c = column + side;
        float t = time / (3.5 + 4.0 * hash3(vec2(c, 3.0)).x) + hash3(vec2(c, 7.0)).y;
        vec3 h = hash3(vec2(c, floor(t) * 7.13));
        if (h.x >= wet * 0.8) {
            continue;
        }
        float age = fract(t);
        float start = 0.45 + 0.65 * h.y;
        float y = start - age * age * 1.1 - age * 0.25 - 0.012 * sin(age * 40.0);
        float x = (c + 0.3 + 0.4 * h.z) / 7.0;
        float radius = 0.017 + 0.016 * hash3(vec2(c, floor(t) + 0.5)).x;
        float seen = room(vec2(x / aspect, clamp(y, 0.0, 1.0)));
        float headX = x + sin(y * 23.0 + c) * 0.006;
        drop(p, vec2(headX, y), radius, seen);
        float above = p.y - y;
        if (above > 0.0 && p.y < start) {
            float left = clamp(1.0 - above / 0.32, 0.0, 1.0);
            float pathX = x + sin(p.y * 23.0 + c) * 0.006;
            float off = abs(p.x - pathX) / (radius * 0.6);
            if (off < 1.0) {
                float streak = (1.0 - off * off) * left * 0.45 * seen;
                wiped = max(wiped, left);
                if (streak > cover) {
                    cover = streak;
                    bend = vec2((p.x - pathX) * 0.9, 0.0) * streak;
                    rim = 0.0;
                    glint = 0.0;
                }
            }
            float k = floor(p.y * 38.0);
            vec3 bead = hash3(vec2(c * 13.0 + k, floor(t)));
            float beadY = (k + 0.3 + 0.4 * bead.y) / 38.0;
            float beadX = x + sin(beadY * 23.0 + c) * 0.006 + (bead.z - 0.5) * 0.008;
            drop(p, vec2(beadX, beadY), 0.004 + 0.006 * bead.x, left * seen);
        }
    }

    // beads of three sizes that land, grow, take up their neighbours and dry
    for (int i = 0; i < 3; i++) {
        float scale = i == 0 ? 8.0 : (i == 1 ? 17.0 : 36.0);
        float often = i == 0 ? 0.3 : (i == 1 ? 0.4 : 0.55);
        vec2 cell = floor(p * scale);
        vec3 slow = hash3(cell + float(i) * 37.0);
        float t = time / (7.0 + 9.0 * slow.x) + slow.y;
        vec3 h = hash3(cell + float(i) * 37.0 + floor(t) * 7.13);
        if (h.x >= wet * often) {
            continue;
        }
        float age = fract(t);
        vec2 center = (cell + 0.35 + 0.3 * h.yz) / scale;
        float grown = 0.16 + 0.14 * hash3(cell + floor(t)).y;
        float radius = grown / scale * (0.7 + 0.3 * smoothstep(0.0, 0.6, age));
        float there = smoothstep(0.0, 0.03, age) * (1.0 - smoothstep(0.85, 1.0, age)) * (1.0 - wiped) * room(center / vec2(aspect, 1.0));
        drop(p, center, radius, there);
    }

    vec3 base = texture(InSampler, texCoord).rgb;
    if (cover <= 0.0) {
        fragColor = vec4(base, 1.0);
        return;
    }
    // a drop is a small lens: what is behind it shows upside down and a little soft
    vec2 at = clamp(texCoord - bend / vec2(aspect, 1.0) * 1.6, vec2(0.001), vec2(0.999));
    vec2 texel = 1.5 / InSize;
    vec3 through = (texture(InSampler, at).rgb * 2.0 + texture(InSampler, at + texel).rgb + texture(InSampler, at - texel).rgb) * 0.25;
    through *= 1.0 - 0.3 * rim;
    through += glint * (0.12 + 0.35 * dot(through, vec3(0.3, 0.59, 0.11)));
    fragColor = vec4(mix(base, through, clamp(cover, 0.0, 1.0)), 1.0);
}
