// SPDX-FileCopyrightText: 2026 ro.bin contributors
// SPDX-License-Identifier: GPL-3.0-or-later
precision highp float;
varying vec2 v_coords;
uniform vec2 size;
uniform float alpha, spread, radius;
void main(){
    vec2 q=abs((v_coords-0.5)*size)-size*0.5+radius+spread;
    float d=max(length(max(q,0.0))+min(0.0,max(q.x,q.y))-radius,0.0);
    float weight=exp(-4.5*d*d/(spread*spread));
    gl_FragColor=vec4(0.0,0.0,0.0,0.32*weight*alpha);
}
