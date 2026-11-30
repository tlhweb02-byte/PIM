// UGG 太阳花 3D 徽标：WebGL2 逐像素光线步进，可拖动旋转。不依赖第三方库；不支持时保留原图
const LOGO = "/cv/svg/logo_ugg.svg?v=fe023a";

const VS = `#version 300 es
in vec2 p;out vec2 v;void main(){v=p;gl_Position=vec4(p,0.,1.);}`;

const FS = `#version 300 es
precision highp float;precision highp sampler2D;
in vec2 v;out vec4 o;
uniform mat3 M;uniform float px;uniform sampler2D T;
const float H=.125,LZ=.185;   // 花盘半厚、字面高度
const vec3 EYE=vec3(0.,0.,6.);
// 太阳花平面：16 片花瓣 + 圆盘，交界处圆滑过渡
float star(vec2 p){
  float r=length(p),s=.39269908;
  float a=mod(atan(p.y,p.x)+s*.5,s)-s*.5;
  vec2 q=vec2(cos(a),abs(sin(a)))*r;
  float w=.074+.018*smoothstep(.4,1.,q.x);
  vec2 b=abs(q-vec2(.5,0.))-vec2(.5-.012,w-.012);
  float ray=length(max(b,0.))+min(max(b.x,b.y),0.)-.012;
  float hub=r-.5,k=.035,h=max(k-abs(ray-hub),0.)/k;
  return min(ray,hub)-h*h*k*.25;
}
// 沿厚度方向挤出，边缘倒圆
float ext(float d,float z,float h,float r){vec2 w=vec2(d,abs(z)-h)+r;return min(max(w.x,w.y),0.)+length(max(w,0.))-r;}
// 字样距离场（贴图覆盖 1.12×.56 的范围）
float logo(vec2 p){
  vec2 b=abs(p)-vec2(.56,.28);
  float out_=length(max(b,0.));
  return texture(T,clamp(p/vec2(1.12,.56)+.5,.004,.996)).r+out_;
}
vec2 map(vec3 p){
  float g=ext(star(p.xy),p.z,H,.02);
  vec2 q=p.z<0.?vec2(-p.x,p.y):p.xy;         // 背面也有字，左右翻过来才读得顺
  float zc=abs(p.z)-(LZ+H)*.5+.01;
  float l=max(abs(q.x)-.6,abs(q.y)-.32)>.08?1.:ext(logo(q),zc,(LZ-H)*.5+.02,.012);
  return l<g?vec2(l,1.):vec2(g,0.);
}
vec3 nrm(vec3 p,float e){vec2 k=vec2(1.,-1.);
  return normalize(k.xyy*map(p+k.xyy*e).x+k.yyx*map(p+k.yyx*e).x+k.yxy*map(p+k.yxy*e).x+k.xxx*map(p+k.xxx*e).x);}
float shadow(vec3 p,vec3 l){float t=.02,s=1.;for(int i=0;i<14;i++){float d=map(p+l*t).x;s=min(s,7.*d/t);t+=clamp(d,.012,.09);if(s<.01||t>.9)break;}return clamp(s,0.,1.);}
float ao(vec3 p,vec3 n){float a=0.,s=1.;for(int i=1;i<5;i++){float h=.035*float(i);a+=(h-map(p+n*h).x)*s;s*=.7;}return clamp(1.-2.6*a,0.,1.);}
float box(vec2 p,vec2 c,vec2 s,float b){vec2 d=abs(p-c)-s;return (1.-smoothstep(-b,b,d.x))*(1.-smoothstep(-b,b,d.y));}
// 摄影棚环境：顶部大柔光箱、左侧条形灯、右侧补光、暖色地面
vec3 env(vec3 d,float b){
  vec3 c=mix(vec3(.30,.25,.20),vec3(.78,.80,.86),smoothstep(-.7,.8,d.y));
  c=mix(c,vec3(.10,.08,.07),.55*box(d.xy,vec2(.15,-.12),vec2(.9,.10),b+.12));
  c+=vec3(1.9,1.85,1.75)*box(d.xy,vec2(-.1,.72),vec2(.62,.16),b);
  c+=vec3(1.5,1.45,1.4)*box(d.xy,vec2(-.78,.12),vec2(.09,.5),b);
  c+=vec3(.7,.62,.5)*box(d.xy,vec2(.82,-.1),vec2(.1,.42),b);
  return c;
}
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
vec3 shade(vec3 p,vec3 rd,float id,float e){
  vec3 n=nrm(p,id>.5?max(e,.007):e),flat_=n;
  float face=smoothstep(.9,.99,abs(n.z));
  if(id<.5){                                   // 拉丝：沿一个方向的细纹，只在正反面
    vec2 q=mat2(.94,.34,-.34,.94)*p.xy;
    float g=noise(q*vec2(5.,70.))+.6*noise(q*vec2(9.,150.))-.8;
    n=normalize(n+vec3(-.34,.94,0.)*g*.08*face);
  }
  vec3 w=M*n,V=-(M*rd),R=reflect(-V,w),L=normalize(vec3(-.45,.8,.75));
  float nv=clamp(dot(w,V),0.,1.),nl=clamp(dot(w,L),0.,1.);
  float sh=shadow(p+flat_*.006,transpose(M)*L),a=ao(p,flat_);
  vec3 h=normalize(L+V);float fr=pow(1.-nv,5.);
  if(id<.5){
    vec3 F0=vec3(.95,.52,.085),F=F0+(1.-F0)*fr*.5;
    vec3 c=F*min(env(R,.3),1.5)*mix(.3,1.,a)*.46;
    c+=F0*(nl*sh*.30+.05*a);
    c+=F0*.35*smoothstep(-.9,.9,dot(p.xy,vec2(-.4,.75)))*face*a;   // 正面从左上到右下的明暗渐变
    // 拉丝的各向异性高光：近处光源在正面拉出一道随转动移动的亮带
    vec3 wp=M*p,l2=normalize(vec3(-.9,1.7,1.5)-wp),h2=normalize(l2+V);
    float td=dot(M*vec3(.94,.34,0.),h2),ani=pow(max(1.-td*td,0.),26.)*pow(max(dot(w,h2),0.),9.);
    c+=vec3(1.,.74,.3)*ani*.5*mix(.4,1.,sh)*face;
    c+=F0*(1.-face)*env(R,.5)*.22*a;               // 侧面补一点反光
    c+=vec3(1.,.72,.3)*pow(max(dot(w,h),0.),60.)*sh*.55;
    float rim=length(p.xy);                     // 中心略深，衬托白字
    return c*mix(.9,1.04,smoothstep(.2,.9,rim));
  }
  vec3 c=vec3(.93,.925,.915)*(nl*sh*.62+mix(vec3(.42,.35,.26),vec3(.56,.57,.6),w.y*.5+.5)*a);
  c+=env(R,.12)*(.03+.4*fr)*a;
  c+=pow(max(dot(w,h),0.),50.)*sh*.22;
  return c;
}
void main(){
  mat3 I=transpose(M);
  vec3 ro=I*EYE,rd=I*normalize(vec3(v*1.32,-6.));
  // 先和包围盒求交，盒外的像素直接跳过
  vec3 bb=vec3(1.03,1.03,LZ+.03),iv=1./rd,t0=(-bb-ro)*iv,t1=(bb-ro)*iv,mn=min(t0,t1),mx=max(t0,t1);
  float t=max(max(mn.x,mn.y),mn.z),te=min(min(mx.x,mx.y),mx.z);
  o=vec4(0.);if(t>te)return;
  float e=px*6.,best=1e3,bt=t,id=0.,hit=0.;
  for(int i=0;i<88;i++){
    vec2 m=map(ro+rd*t);
    if(m.x<best){best=m.x;bt=t;id=m.y;}
    if(m.x<e*.08){hit=1.;break;}
    t+=m.x*.75;if(t>te)break;
  }
  float cov=hit>.5?1.:clamp(1.-best/e,0.,1.);   // 轮廓抗锯齿：离表面不到一个像素的按距离渐隐
  if(cov<.004)return;
  vec3 c=shade(ro+rd*bt,rd,id,max(e*.45,.0016));
  c=mix(c,1.-exp(-(c-.6)/.4)*.4,step(.6,c));      // 只压高光，中间调不动，金色不发白
  c=pow(clamp(c,0.,1.),vec3(1./2.2));
  o=vec4(clamp(c,0.,1.)*cov,cov);
}`;

// 一维距离变换（Felzenszwalb），按行列各做一遍得到二维
function edt1(f, off, st, n, d, z, w) {
  let k = 0; w[0] = 0; z[0] = -1e20; z[1] = 1e20; for (let q = 0; q < n; q++) d[q] = f[off + q * st];
  for (let q = 1; q < n; q++) {
    let s; do { const r = w[k]; s = (d[q] - d[r] + q * q - r * r) / (q - r) / 2; } while (s <= z[k] && --k > -1);
    w[++k] = q; z[k] = s; z[k + 1] = 1e20;
  }
  for (let q = 0, j = 0; q < n; q++) { while (z[j + 1] < q) j++; const r = w[j]; f[off + q * st] = d[r] + (q - r) * (q - r); }
}
// 把字样 SVG 转成距离场
async function field() {
  const im = new Image(); im.src = LOGO; await im.decode();
  const W = 768, Hh = 384, c = document.createElement("canvas"); c.width = W; c.height = Hh;
  const x = c.getContext("2d", { willReadFrequently: true }), k = W / 1.12 * 1.04 / 132; // 字宽 1.04
  x.translate(W / 2, Hh / 2); x.scale(k, k); x.translate(-65, -30); x.drawImage(im, 0, 0, 132, 60);
  x.clearRect(126.9, 12.4, 6, 6.4); // 立体字不带注册商标小圆标
  const a = x.getImageData(0, 0, W, Hh).data, N = W * Hh, out = new Float32Array(N), inn = new Float32Array(N);
  for (let i = 0; i < N; i++) { const v = a[i * 4 + 3] / 255, d = .5 - v; out[i] = v >= 1 ? 0 : v <= 0 ? 1e10 : Math.max(0, d) ** 2; inn[i] = v <= 0 ? 0 : v >= 1 ? 1e10 : Math.max(0, -d) ** 2; }
  const m = Math.max(W, Hh), d = new Float64Array(m), z = new Float64Array(m + 1), w = new Uint16Array(m);
  for (const g of [out, inn]) { for (let i = 0; i < W; i++) edt1(g, i, W, Hh, d, z, w); for (let j = 0; j < Hh; j++) edt1(g, j * W, 1, W, d, z, w); }
  const r = new Float32Array(N), u = 1.12 / W;
  for (let j = 0; j < Hh; j++) for (let i = 0; i < W; i++) { const s = j * W + i; r[(Hh - 1 - j) * W + i] = (Math.sqrt(out[s]) - Math.sqrt(inn[s])) * u; }
  // 轻微平滑，去掉取样造成的侧面细纹
  for (let k = 0; k < 2; k++) for (const [st, lo, hi] of [[1, 1, N - 1], [W, W, N - W]]) { const src = r.slice(); for (let i = lo; i < hi; i++) r[i] = (src[i - st] + 2 * src[i] + src[i + st]) / 4; }
  return { W, Hh, r };
}

export async function mount(host, calm) {
  const cv = document.createElement("canvas");
  const gl = cv.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: "low-power" });
  if (!gl) return;
  const f = await field();
  const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
  const pr = gl.createProgram(), vs = sh(gl.VERTEX_SHADER, VS), fs = sh(gl.FRAGMENT_SHADER, FS);
  gl.attachShader(pr, vs); gl.attachShader(pr, fs); gl.linkProgram(pr);
  // 能后台编译的就等它编好，不卡住滚动
  const par = gl.getExtension("KHR_parallel_shader_compile");
  if (par) for (let i = 0; i < 300 && !gl.getProgramParameter(pr, par.COMPLETION_STATUS_KHR); i++) await new Promise((r) => setTimeout(r, 30));
  if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) { console.warn(gl.getShaderInfoLog(fs)); return; }
  gl.useProgram(pr);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const lp = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 2, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, f.W, f.Hh, 0, gl.RED, gl.FLOAT, f.r);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const uM = gl.getUniformLocation(pr, "M"), uP = gl.getUniformLocation(pr, "px");
  cv.setAttribute("role", "img"); cv.setAttribute("aria-label", host.querySelector("img").alt); host.append(cv);

  let q = 1, dirty = true; // q：分辨率系数，帧率跟不上时自动降
  const fit = () => {
    const s = cv.clientWidth; if (!s) return;
    const n = Math.round(Math.min(s * Math.min(devicePixelRatio || 1, 2.5), 1400) * q);
    if (cv.width !== n) { cv.width = cv.height = n; gl.viewport(0, 0, n, n); dirty = true; }
  };
  new ResizeObserver(fit).observe(cv); fit();

  // 姿态：yaw / pitch 是用户转动的角度，松手后带惯性，再慢慢弹回正面（正反两面都有字）
  let yaw = 0, pitch = 0, vy = 0, vp = 0, on = false, lx = 0, ly = 0, mx = 0, my = 0, hx = 0, hy = 0, seen = false, raf = 0, last = 0, slow = 0, T = 0;
  cv.addEventListener("pointerdown", (e) => { on = true; lx = e.clientX; ly = e.clientY; vy = vp = 0; cv.setPointerCapture(e.pointerId); wake(); });
  cv.addEventListener("pointermove", (e) => {
    if (!on) return; const k = 4 / cv.clientWidth, dx = (e.clientX - lx) * k, dy = (e.clientY - ly) * k;
    lx = e.clientX; ly = e.clientY; yaw += dx; pitch = Math.max(-1.1, Math.min(1.1, pitch - dy)); vy = vy * .5 + dx * 30; vp = vp * .5 - dy * 30; dirty = true;
  });
  const up = () => { on = false; wake(); };
  ["pointerup", "pointercancel", "lostpointercapture"].forEach((n) => cv.addEventListener(n, up));
  if (matchMedia("(hover:hover) and (pointer:fine)").matches) addEventListener("pointermove", (e) => { mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; }, { passive: true });

  function draw() {
    const sway = calm ? 0 : Math.sin(T * .7) * .26, nod = calm ? 0 : Math.sin(T * .9 + 1) * .07;
    const Y = yaw + sway + hx * .9, X = .62 + pitch + nod - hy * .5, Z = .2 + (calm ? 0 : Math.sin(T * .45) * .05);
    const [a, b, c, d, e, g] = [Math.cos(X), Math.sin(X), Math.cos(Y), Math.sin(Y), Math.cos(Z), Math.sin(Z)];
    // M = Rx(-X) · Ry(Y) · Rz(Z)，按列存放
    gl.uniformMatrix3fv(uM, false, [c * e, a * g - b * d * e, -b * g - a * d * e, -c * g, a * e + b * d * g, -b * e + a * d * g, d, b * c, a * c]);
    gl.uniform1f(uP, 2.64 / cv.width / 6); gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function tick(now) {
    raf = 0; const gap = now - last, dt = Math.min(.05, gap / 1000 || .016); last = now; T += dt;
    hx += (mx - hx) * .07; hy += (my - hy) * .07;
    if (!on) {
      yaw += vy * dt; pitch += vp * dt; vy *= Math.exp(-1.9 * dt); vp *= Math.exp(-4 * dt);
      if (Math.abs(vy) < 1.6) { const to = Math.round(yaw / Math.PI) * Math.PI; yaw += (to - yaw) * (1 - Math.exp(-1.8 * dt)); }
      pitch += -pitch * (1 - Math.exp(-2 * dt));
    }
    draw(); dirty = false;
    if (!host.classList.contains("gl")) { host.classList.add("gl"); host.style.transform = ""; }
    // 连续低于 25 帧才降分辨率（低电量模式锁 30 帧不算），最低保留约一半
    if (gap < 200) { slow += gap > 40 ? 1 : -.5; slow = Math.max(0, slow); if (slow > 24 && q > .6) { q *= .8; slow = 0; fit(); } }
    const still = calm && !on && Math.abs(vy) + Math.abs(vp) < .01 && Math.abs(pitch) < .002 && Math.abs(yaw - Math.round(yaw / Math.PI) * Math.PI) < .002;
    if (seen && !still) wake();
  }
  function wake() { if (!raf && seen && !gl.isContextLost()) { raf = requestAnimationFrame(tick); } }
  new IntersectionObserver((es) => { seen = es[0].isIntersecting; last = performance.now(); if (seen) wake(); }, { rootMargin: "10% 0px" }).observe(cv);
  new ResizeObserver(wake).observe(cv);
  // 显存被系统回收：退回原图
  cv.addEventListener("webglcontextlost", () => { host.classList.remove("gl"); cv.remove(); });
}
