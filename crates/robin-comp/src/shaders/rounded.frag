// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
#version 100
//_DEFINES_
#ifdef EXTERNAL
#extension GL_OES_EGL_image_external : require
#endif
precision highp float;
#ifdef EXTERNAL
uniform samplerExternalOES tex;
#else
uniform sampler2D tex;
#endif
varying vec2 v_coords;
uniform vec2 extent;
uniform float alpha, radius, exponent;
void main(){
    vec2 delta=max(abs(v_coords-0.5)*extent-extent*0.5+radius,vec2(0.0));
    vec2 t=pow(delta,vec2(exponent));
    float distance=pow(t.x+t.y,1.0/exponent);
    float mask=1.0-smoothstep(radius-0.6,radius+0.6,distance);
    vec4 sampleColor=texture2D(tex,v_coords);
#ifdef NO_ALPHA
    sampleColor.a=1.0;
#endif
    gl_FragColor=sampleColor*(alpha*mask);
}
