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
uniform vec2 stepSize;
uniform float alpha, up;
void main(){
    vec2 a=stepSize, b=vec2(-a.x,a.y);
    vec4 diagonal=texture2D(tex,v_coords+a)+texture2D(tex,v_coords-a)
        +texture2D(tex,v_coords+b)+texture2D(tex,v_coords-b);
    if(up<0.5){
        gl_FragColor=alpha*(4.0*texture2D(tex,v_coords)+diagonal)/8.0;
    }else{
        vec2 x=vec2(a.x*2.0,0.0), y=vec2(0.0,a.y*2.0);
        vec4 crossSum=texture2D(tex,v_coords+x)+texture2D(tex,v_coords-x)
            +texture2D(tex,v_coords+y)+texture2D(tex,v_coords-y);
        gl_FragColor=alpha*(2.0*diagonal+crossSum)/12.0;
    }
}
