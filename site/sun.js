// The sun: one ray per contract. Every ray is a spring; the light follows the pointer.
window.Sun=(()=>{const cv=document.getElementById('gl'),sunEl=document.getElementById('sun'),hero=document.getElementById('open'),still=matchMedia('(prefers-reduced-motion:reduce)').matches,TAU=Math.PI*2,MAX=700;
const gl=cv.getContext('webgl2',{antialias:false,alpha:false,powerPreference:'high-performance'});let W=1,H=1,D=1,cx=0,cy=0,R=300,I=140,slots=[],items=[],sel=-1,gold=false,intro=true,vis=true,last=0,t0=performance.now(),mx=null,my=null,lx=0,ly=0,slow=0;
const common=`#version 300 es
precision highp float;uniform vec2 res,sun;uniform vec3 light;uniform float dpr,inner;uniform sampler2D relief;
vec3 nrm(vec2 p,float k){vec2 g=texture(relief,p/620.).xy*2.-1.;return vec3(-g*k,1.);}`;
const bgF=common+`out vec4 o;void main(){vec2 p=vec2(gl_FragCoord.x,res.y*dpr-gl_FragCoord.y)/dpr;vec2 q=p-sun;float r=length(q);vec3 n=nrm(p,.62);float h=texture(relief,p/620.).z;
float g=(r-inner*.97)/3.;n.xy+=normalize(q+.001)*exp(-g*g)*g*1.5;float dish=1.-smoothstep(inner*.95,inner*.97,r);n.xy*=mix(1.,.45,dish)*mix(.5,1.,smoothstep(inner*2.6,inner*1.5,r));n=normalize(n);
vec3 L=normalize(vec3(light.xy-p,light.z)),V=vec3(0,0,1);float d=max(dot(n,L),0.),s=pow(max(dot(n,normalize(L+V)),0.),38.);float glow=exp(-r/(inner*3.4));
vec3 c=mix(vec3(.018,.105,.078),vec3(.06,.31,.225),glow*.75+.14*h);c*=mix(1.,.5,dish);c*=.42+1.05*d;c+=vec3(.55,.72,.58)*s*.17;o=vec4(c+(fract(sin(dot(gl_FragCoord.xy,vec2(12.98,78.23)))*43758.5)-.5)/255.,1.);}`;
const bgV=`#version 300 es
void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(p*2.-1.,0,1);}`;
const rayV=`#version 300 es
precision highp float;layout(location=0)in vec4 a;layout(location=1)in vec3 b;uniform vec2 res,sun;uniform float shade;out vec2 l,w;flat out vec4 g;flat out vec3 k;flat out vec2 dir;
void main(){vec2 q=vec2(float(gl_VertexID&1)*2.-1.,float(gl_VertexID>>1));float pad=shade>0.?11.:2.;l=vec2(q.x*(a.w+pad),mix(-pad,a.z+pad,q.y));dir=vec2(sin(a.x),-cos(a.x));w=sun+dir*(a.y+l.y)+vec2(-dir.y,dir.x)*l.x+vec2(4.,7.)*shade;g=a;k=b;vec2 c=w/res*2.-1.;gl_Position=vec4(c.x,-c.y,0,1);}`;
const rayF=common+`uniform float shade;in vec2 l,w;flat in vec4 g;flat in vec3 k;flat in vec2 dir;out vec4 o;void main(){float len=max(g.z,.01),hw=g.w,cs=len/sqrt(len*len+hw*hw),side=(hw*(1.-l.y/len)-abs(l.x))*cs,d=min(l.y,side);
if(shade>0.){float a=smoothstep(-9.,5.,d)*.5*k.z;o=vec4(0,.03,.02,1)*a;return;}
float a=clamp(d*dpr+.5,0.,1.)*k.z*smoothstep(0.,3.,len);if(a<.004)discard;vec2 per=vec2(-dir.y,dir.x);float bw=max(min(hw*.55,6.),.8),e=pow(clamp(1.-d/bw,0.,1.),1.4);vec2 ed=l.y<side?-dir:per*sign(l.x);
vec3 n=nrm(w*1.7+g.x*90.,.8);n.xy+=ed*e*1.15;n=normalize(n);vec3 L=normalize(vec3(light.xy-w,light.z)),H=normalize(L+vec3(0,0,1));float df=max(dot(n,L),0.),sp=pow(max(dot(n,H),0.),26.);
float h=texture(relief,w/360.).z;vec3 c=mix(vec3(.115,.43,.315),vec3(.25,.62,.47),h);c=mix(c,mix(vec3(.80,.58,.24),vec3(1.,.83,.48),h),k.x);c=mix(c,vec3(.98,.93,.8),k.y);c=c*(.34+1.02*df)+mix(vec3(.6,.85,.72),vec3(1.,.88,.6),k.x)*sp*.42;o=vec4(c*a,a);}`;
let bg,ray,buf,arr=new Float32Array(MAX*7),ok=!!gl,ready=false,done;const whenReady=new Promise(r=>done=r);
if(ok){const mk=(v,f)=>{const p=gl.createProgram();for(const[t,s]of[[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);gl.attachShader(p,h)}gl.linkProgram(p);return{p,u:{}}};
const par=gl.getExtension('KHR_parallel_shader_compile');bg=mk(bgV,bgF);ray=mk(rayV,rayF);
const compiled=new Promise(res=>{const t=performance.now(),look=()=>{if(par&&performance.now()-t<4000&&![bg,ray].every(q=>gl.getProgramParameter(q.p,par.COMPLETION_STATUS_KHR)))return setTimeout(look,16);for(const q of[bg,ray]){if(!gl.getProgramParameter(q.p,gl.LINK_STATUS)){console.error(gl.getProgramInfoLog(q.p));ok=false;break}for(const n of['res','sun','light','dpr','inner','relief','shade'])q.u[n]=gl.getUniformLocation(q.p,n)}res()};setTimeout(look,16)});
const relief=fetch('relief.webp').then(r=>r.blob()).then(b=>createImageBitmap(b,{premultiplyAlpha:'none',colorSpaceConversion:'none'}));
Promise.all([compiled,relief]).then(([,im])=>{if(!ok)throw 0;const T=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,T);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);im.close();
buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,arr.byteLength,gl.DYNAMIC_DRAW);ready=true;requestAnimationFrame(()=>{hero.classList.add('lit');done()})}).catch(()=>{ok=false;done()});
cv.addEventListener('webglcontextlost',e=>{e.preventDefault();ok=ready=false;cv.style.display='none'})}else done();
let cap=1.5;function size(){const b=hero.getBoundingClientRect(),s=sunEl.getBoundingClientRect();W=b.width;H=b.height;D=Math.min(devicePixelRatio||1,cap);cv.width=W*D;cv.height=H*D;cx=s.left-b.left+s.width/2;cy=s.top-b.top+s.height/2;R=s.width/2;I=R*(R<250?.57:.47);aim()}
// plain numbers on every ray, so a frame costs next to nothing
const mk=(it,i)=>({it,i,dead:false,wait:0,a:0,r:I,l:0,w:0,g:0,h:0,va:0,vr:0,vl:0,vw:0,vg:0,vh:0,ta:0,tr:I,tl:0,tw:0,tg:0});let awake=true;
const jump=s=>{s.a=s.ta;s.r=s.tr;s.l=s.tl;s.w=s.tw;s.g=s.tg;s.va=s.vr=s.vl=s.vw=s.vg=s.vh=0};const goal=(s,a,r,l,w,g)=>{s.ta=a;s.tr=r;s.tl=l;s.tw=w;s.tg=g};
const len=v=>v?.3+.62*Math.min(1,Math.max(0,Math.log(v/2e4)/Math.log(2e3))):.2;
function aim(){awake=true;const n=items.length,p=TAU/Math.max(n,1);for(const s of slots){const i=s.i;if(intro)goal(s,(i%12)/12*TAU,I*.98,I*.5,I*.18,0);else if(s.dead){s.tl=0;s.tw=0}else goal(s,i*p,I*1.03,len(s.it.v)*(R-I*1.03)*.86,Math.min(p*I*.46,I*.18),gold?1:0)}}
function set(L,won){const swap=won!==gold;gold=won;items=L;sel=-1;if(swap){slots.forEach((s,i)=>{s.dead=i>=L.length;if(!s.dead){s.it=L[i];s.i=i}});for(let i=slots.length;i<L.length;i++)slots.push(mk(L[i],i))}else{const m=new Map(L.map((o,i)=>[o.id,i])),seen=new Set;for(const s of slots){const i=m.get(s.it.id);if(i==null||seen.has(s.it.id))s.dead=true;else{s.dead=false;s.i=i;s.it=L[i];seen.add(s.it.id)}}L.forEach((o,i)=>{if(!seen.has(o.id)){const s=mk(o,i);s.a=i/L.length*TAU;slots.push(s)}})}
slots=slots.slice(0,MAX);aim();slots.forEach(s=>{s.wait=still||s.dead?0:Math.min(1,s.i/Math.max(L.length,1))*.3;if(intro||still)jump(s)})}
function open(){intro=false;aim();slots.forEach(s=>{s.wait=still?0:(s.i%12)*.02+Math.random()*.12;if(still)jump(s)});sunEl.classList.add('on')}
function step(dt){const p=TAU/Math.max(items.length,1),sa=sel*p,sg=Math.max(.075,p*.9),reach=sg*3,band=R-I;let move=0,gone=false;for(let n=0;n<slots.length;n++){const s=slots[n];if(s.wait>0){s.wait-=dt;move=1;continue}let tl=s.tl,tw=s.tw,th=0;
if(!intro&&!s.dead&&sel>=0){let d=Math.abs(s.ta-sa)%TAU;if(d>Math.PI)d=TAU-d;if(d<reach){const b=Math.exp(-(d*d)/(sg*sg));tl+=b*band*.13;if(s.i===sel){th=1;tw=Math.max(tw*1.5,4.2);tl=Math.max(tl,band*.6)}else th=b*.16}}
if(still){jump(s);s.l=tl;s.w=tw;s.h=th}else{const k=s.dead?420:120,c=2*Math.sqrt(k),ka=s.dead?420:70,ca=1.9*Math.sqrt(ka);
s.va+=((s.ta-s.a)*ka-s.va*ca)*dt;s.a+=s.va*dt;s.vr+=((s.tr-s.r)*k-s.vr*c*.95)*dt;s.r+=s.vr*dt;s.vl+=((tl-s.l)*k-s.vl*c*.62)*dt;s.l+=s.vl*dt;s.vw+=((tw-s.w)*k-s.vw*c*.95)*dt;s.w+=s.vw*dt;s.vg+=((s.tg-s.g)*k-s.vg*c*.95)*dt;s.g+=s.vg*dt;s.vh+=((th-s.h)*260-s.vh*30.6)*dt;s.h+=s.vh*dt;
const m=Math.abs(s.va)*I+Math.abs(s.vl)+Math.abs(s.vw)+Math.abs(s.vh)+Math.abs(s.vg)+Math.abs(tl-s.l);if(m>move)move=m}if(s.dead&&s.l<1)gone=true}
if(gone)slots=slots.filter(s=>!(s.dead&&s.l<1&&s.wait<=0));awake=!still&&move>.4}
function uni(q,z){gl.useProgram(q.p);const u=q.u;gl.uniform2f(u.res,W,H);gl.uniform2f(u.sun,cx,cy);gl.uniform3f(u.light,lx,ly,z);gl.uniform1f(u.dpr,D);gl.uniform1f(u.inner,I);gl.uniform1i(u.relief,0)}
function draw(now){requestAnimationFrame(draw);if(!vis||document.hidden){last=now;return}const idle=!awake&&mx===null;if(idle&&now-last<30)return;const raw=now-last;last=now;const dt=Math.min(.05,raw/1000);if(!idle&&now-t0>4000){slow=slow*.96+raw*.04;if(slow>30&&cap>1){cap=1;slow=0;size()}}
if(awake||still){const q=Math.max(1,Math.ceil(dt/.017));for(let i=0;i<q;i++)step(dt/q)}const T=(now-t0)/1000,gx=mx??cx+Math.cos(T*.33-1.9)*R*1.15,gy=my??cy+Math.sin(T*.33-1.9)*R*.95,e=still?1:1-Math.exp(-dt*5);lx+=(gx-lx)*e;ly+=(gy-ly)*e;if(!ready)return;
gl.viewport(0,0,cv.width,cv.height);gl.disable(gl.BLEND);gl.disableVertexAttribArray(0);gl.disableVertexAttribArray(1);uni(bg,R*.72);gl.drawArrays(gl.TRIANGLES,0,3);
let n=0;for(let q=0;q<slots.length&&n<MAX;q++){const s=slots[q];if(s.w<.05)continue;const o=n++*7;arr[o]=s.a;arr[o+1]=s.r;arr[o+2]=s.l>0?s.l:0;arr[o+3]=s.w;arr[o+4]=s.g;arr[o+5]=s.h<0?0:s.h>1?1:s.h;arr[o+6]=1}
gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferSubData(gl.ARRAY_BUFFER,0,arr,0,n*7);for(const[i,z,o]of[[0,4,0],[1,3,16]]){gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,z,gl.FLOAT,false,28,o);gl.vertexAttribDivisor(i,1)}
gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);uni(ray,R*.6);for(const s of[1,0]){gl.uniform1f(ray.u.shade,s);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,n)}}
hero.addEventListener('pointermove',e=>{const b=hero.getBoundingClientRect();mx=e.clientX-b.left;my=e.clientY-b.top});hero.addEventListener('pointerleave',()=>{mx=my=null});
new ResizeObserver(size).observe(hero);new IntersectionObserver(e=>{vis=e[0].isIntersecting}).observe(hero);size();lx=cx-R;ly=cy-R;requestAnimationFrame(draw);
return{set,open,still,ready:whenReady,select(i){sel=i;awake=true},hit(e){const b=sunEl.getBoundingClientRect(),x=e.clientX-b.left-b.width/2,y=e.clientY-b.top-b.height/2;if(!items.length||Math.hypot(x,y)<I*.99||Math.hypot(x,y)>R*1.02)return-1;return Math.round(((Math.atan2(x,-y)+TAU)%TAU)/TAU*items.length)%items.length}}})();
