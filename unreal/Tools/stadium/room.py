# Materials of the dressing room: /Game/VF/Room. Safe to run again.
import unreal, traceback
HERE='C:/Users/liamm/Documents/Unreal Projects/VailerMatch/Tools/'
src=open(HERE+'players/materials.py',encoding='utf-8').read(); exec(src[:src.index('def kit():')])
O='/Game/VF/Room/'; NOI='/Game/VF/Stadium/T_Noise'
if not E.does_directory_exist(O): E.make_directory(O)
done0=Mat.done
def nz(m): return m.once('Nz',lambda:m.tex('NoiseT',NOI,obj=True))
# VN one grain of noise per unit, FB several sizes of it
DEF='#define VN(q) Texture2DSample(Nz,NzSampler,(q)/32.0).r\n#define FB(q) Texture2DSample(Nz,NzSampler,(q)/32.0).g\n'
# a height h(p) becomes a normal in the world, whatever the mesh's own coordinates are
BUMP='float3 dpx=ddx(W),dpy=ddy(W);float hx=ddx(h),hy=ddy(h);float3 r1=cross(dpy,N),r2=cross(N,dpx);float dt=dot(dpx,r1);float3 gn=sign(dt)*(hx*r1+hy*r2);return normalize(max(abs(dt),1e-6)*N-gn);'
def W(m): return m.once('W',lambda:m.e('WorldPosition'))
def N(m): return m.once('N',lambda:m.e('VertexNormalWS'))
def std(n,col,rough,h='',spec=.5,metal=0,uv1=True,color=(1,1,1,1),glow='',**kw):
    # col, rough and h are code; they see U (metres), D (cm to the edges), C (the colour asked for), W, N
    m=Mat(n,tangent_space_normal=False,**kw); I=dict(U=m.uv(0),D=m.uv(1),C=(m.ve('Color',color),'RGB'),W=W(m),N=N(m),Nz=nz(m))
    m.out(m.hl(DEF+col,F3,**I),P.MP_BASE_COLOR); m.out(m.hl(DEF+rough,F1,**I),P.MP_ROUGHNESS); m.out(m.e('Constant',r=spec),P.MP_SPECULAR)
    if metal: m.out(m.e('Constant',r=metal),P.MP_METALLIC)
    if h: m.out(m.hl(DEF+h+BUMP,F3,**I),P.MP_NORMAL)
    else: m.out(N(m),P.MP_NORMAL)
    if glow: m.out(m.hl(DEF+glow,F3,**I),P.MP_EMISSIVE_COLOR)
    m.done()
WOOD='''float2 q=U;float wb=FB(float2(q.x*.9,q.y*2.2)+3)-.5;float y=q.y+wb*.035+.012*(VN(float2(q.x*2.1,q.y*6))-.5);
float ring=frac(y*13+FB(float2(q.x*.35,q.y*3))*2.2);float late=smoothstep(.45,.95,ring)*(1-smoothstep(.95,1,ring));
float px=max(length(ddx(U)),length(ddy(U)));float fine=saturate(1.2-px*420);float pore=lerp(.35,smoothstep(.56,.80,VN(float2(q.x*26,q.y*900))),fine);float streak=VN(float2(q.x*3,q.y*170));'''
def wood(): std('M_RoomWood',WOOD+'float3 c=lerp(float3(.155,.078,.040),float3(.060,.027,.014),late*.75+.12*streak);c*=.80+.42*FB(float2(q.x*.8,q.y*5)+9);c=lerp(c,c*.38,pore*.7);c*=1-.35*exp(-min(D.x,D.y)*7);return min(c*C,.8);',
    WOOD+'return saturate(.40+.16*pore+.08*late+.08*(FB(U*3)-.5));',WOOD+'float h=(-.010*pore+.004*late)*fine;')
def paint(): std('M_RoomPaint','return C*(.92+.16*FB(W.xz*.06+W.y*.05));','return .52+.12*(FB(W.xy*.09+W.z*.07)-.5);','float h=.0035*VN((abs(N.z)>.6?W.xy:abs(N.x)>.6?W.yz:W.xz)*5);',spec=.42)
LEA='''float2 e=D;float m=min(e.x,e.y);float px=max(fwidth(m),.004);float al=(e.x<e.y?U.y:U.x)*100;
float seam=exp(-pow((m-2.6)/.13,2));float st=exp(-pow((m-3.15)/.07,2))*smoothstep(.13,.24,abs(frac(al/.62)-.5))*step(3.0,max(e.x,e.y));
float2 g=U*100;float v1=abs(VN(g*3.1)-.5),v2=abs(VN(g*7.3+4)-.5);float grain=saturate(1-(v1*1.6+v2*1.1));float crease=pow(saturate(1-abs(FB(g*.16+2)*2-1)*2.2),2)*smoothstep(2,8,m);'''
def leather(): std('M_RoomLeather',LEA+'float v=saturate(.05/px);float3 c=C*(.80+.26*FB(g*.22))*(1-.16*grain*v);c*=1-.55*seam-.12*crease;c=lerp(c,C*.5+.16,st*saturate(.12/px));return min(c,.75);',
    LEA+'return saturate(.44+.14*grain+.10*(FB(g*.3)-.5)+.2*seam);',LEA+'float h=(-.10*seam+.035*st-.012*grain*saturate(.06/px)-.045*crease);',spec=.5)
def metal(): std('M_RoomMetal','return C*(.86+.2*VN(float2(W.z*.6,(W.x+W.y)*22)));','return .30+.16*VN(float2(W.z*.5,(W.x+W.y)*31));',metal=1)
def plastic(): std('M_RoomPlastic','return C*.9;','return .36+.1*FB(W.xy*.2+W.z*.1);',spec=.5)
TOW='float2 g=(abs(N.z)>.6?W.xy:abs(N.x)>.6?W.yz:W.xz);float px=max(length(ddx(W)),length(ddy(W)));float lo=VN(g*9)*.6+VN(g*21+7)*.4;float vis=saturate(.10/px);'
def towel(): std('M_RoomTowel',TOW+'float3 c=C*(.80+.20*FB(g*.12));c*=lerp(.92,.62+.52*lo,vis);float hem=exp(-pow((min(D.x,D.y)-1.6)/.5,2))*step(.05,max(D.x,D.y));return c*(1-.16*hem);','return .95;',TOW+'float h=.13*lo*vis+.30*FB(g*.16+3);',spec=.2,two_sided=True)
BAG='float t=U.x,a=U.y;float px=max(fwidth(D.x),.02);float l=D.x;float za=min(a,1-a),zt=(1-smoothstep(.013,.016,za))*step(abs(t),.86),teeth=(1-smoothstep(.0035,.005,za))*step(abs(t),.84);float zip=teeth;float pip=exp(-pow((abs(t)-.80)/.012,2));float2 w=float2(l*7,a*560);float weave=(sin(w.x*3)*.5+.5)*(sin(w.y)*.5+.5);float vis=saturate(.06/px);float pan=step(.80,abs(t));float wr=FB(float2(l*.16,a*7)+5);'
def bag():
    # nylon canvas: end panels in the club's colour, piping, a zip with its tape and teeth
    m=Mat('M_RoomBag',tangent_space_normal=False); I=dict(U=m.uv(0),D=m.uv(1),C=(m.ve('Color'),'RGB'),S=(m.ve('Side',(.05,.05,.055,1)),'RGB'),W=W(m),N=N(m),Nz=nz(m)); wo='float we=FB(W.xy*.55+W.z*.4);'
    m.out(m.hl(DEF+BAG+wo+'float3 c=lerp(C,S,pan)*(.74+.36*wr)*(.80+.4*we)*lerp(.92,.7+.6*weave,vis);c=lerp(c,C*2.2+.05,pip*.8);c=lerp(c,C*.45,zt);c=lerp(c,.30*(.5+.5*step(.5,frac(l*2.4))),teeth*saturate(.4/px));return min(c,.75);',F3,**I),P.MP_BASE_COLOR)
    m.out(m.hl(DEF+BAG+'return .80-.35*teeth;',F1,**I),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.25),P.MP_SPECULAR)
    m.out(m.hl(DEF+BAG+wo+'float h=.05*weave*vis+.55*wr+.35*we+.16*pip-.12*zt+.10*teeth;'+BUMP,F3,**I),P.MP_NORMAL); m.done()
WEB='float a=U.y*100,px=max(length(ddx(W)),length(ddy(W)));float rib=.5+.5*sin(U.x*100*2*3.14159/.28+step(.5,frac(a*2))*3.14);float vis=saturate(.09/px);float ed=min(a,abs(3.2-a));'
def web(): std('M_RoomWeb',WEB+'return C*lerp(.9,.65+.6*rib,vis)*(1+.9*exp(-pow((ed-.35)/.07,2))*step(.5,frac(U.x*100/.5))*vis);','return .72;',WEB+'float h=.03*rib*vis;',spec=.3,two_sided=True)
def shade():
    m=Mat('M_RoomShade','UNLIT','TRANSLUCENT',used_with_instanced_static_meshes=True); k=m.e('PerInstanceCustomData',data_index=0,const_default_value=1.0)
    m.out(m.e('Constant3Vector',constant=unreal.LinearColor(0,0,0,1)),P.MP_EMISSIVE_COLOR); m.out(m.hl('float r=length(U*2-1);float a=saturate(1-r);return K*a*a*(3-2*a)*.95;',F1,U=m.uv(0),K=k),P.MP_OPACITY); m.done()
# polished resin. What the lamps on the ceiling look like in it is worked out here: the picture itself does not contain them. All in metres, floor at -200
FLOOR='''float2 p=W.xy/100;float3 V=normalize(W-Cam);float2 jo=abs(frac(p/float2(1.5,1.5))-.5)*1.5;float2 px=fwidth(p);float jl=1-smoothstep(.0015,.0015+max(px.x,px.y),min(.75-jo.x,.75-jo.y));
float sm=FB(p*.7)*.6+FB(p*2.7+4)*.4;float scr=smoothstep(.62,.85,VN(float2(p.x*1.1+p.y*.5,p.y*140-p.x*60)))*smoothstep(.45,.75,FB(p*.8+8))*.35;'''
REF='''float3 R=reflect(V,normalize(float3((VN(p*3)-.5)*.010,(VN(p*3+9)-.5)*.010,1)));float2 h=p+R.xy*(3.0/max(R.z,.02));float bl=.035+.05*sm+length(h-p)*.030;
float3 g=0;for(int i=-1;i<2;i++){float2 a=abs(h-float2(i*1.6,-.2))-float2(.475,.25);g+=float3(3.2,3.1,3.0)*(1-smoothstep(-bl,bl,a.x))*(1-smoothstep(-bl,bl,a.y));}
float2 q=h-float2(0,-.2);float an=length(q/float2(3.44,1.69));float dr=abs(an-1)*length(q)/max(an,.01)/max(length(q/float2(3.44,1.69)*float2(1,1))*1,.01);g+=float3(3.4,3.0,2.5)*(1-smoothstep(.06-bl*.4,.06+bl,abs(an-1)*2.1))*min(1,.09/bl);
float an2=length(q/float2(4.35,2.5));g+=L*(1-smoothstep(.01,.012+bl,abs(an2-1)*3))*min(1,.03/bl);
float F=.035+.965*pow(1-saturate(-V.z),5);return g*F*step(0,R.z)*(1-.8*jl);'''
def floor():
    m=Mat('M_RoomFloor',tangent_space_normal=False); cam=m.e('CameraPositionWS'); t=m.tex('Map',WHITE,up(m)); I=dict(W=W(m),Cam=cam,Nz=nz(m))
    m.out(m.hl(DEF+FLOOR+'float3 c=T;float dk=dot(c,1)/3;c=c*1.12+.006;c*=lerp(.90,1.08,sm)*(1-.45*jl*(1-smoothstep(.12,.3,max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b)))));c=lerp(c,c+.012,scr*.5);return min(c,.8);',F3,T=(t,'RGB'),**I),P.MP_BASE_COLOR)
    m.out(m.hl(DEF+FLOOR+'return saturate(.17+.10*sm+.22*scr+.3*jl);',F1,**I),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.5),P.MP_SPECULAR); m.out(N(m),P.MP_NORMAL)
    m.out(m.hl(DEF+FLOOR+REF,F3,L=(m.ve('Strip',(2.2,.01,.05,1)),'RGB'),**I),P.MP_EMISSIVE_COLOR); m.done()
def up(m): return m.once('flip',lambda:m.hl('return float2(U.x,1-U.y);',F2,U=m.uv(0)))   # the game's pictures stand on their feet the other way round
def flat(n,code,blend='OPAQUE',op=''):
    m=Mat(n,'UNLIT',blend=blend); t=m.tex('Map',WHITE,up(m)); I=dict(T=(t,'RGB'),C=(m.ve('Color'),'RGB'),U=up(m)); m.out(m.hl(code,F3,**I),P.MP_EMISSIVE_COLOR)
    if op: m.out(m.hl(op,F1,A=(t,'A'),C=(m.ve('Color'),'RGB')),P.MP_OPACITY)
    m.done()
def lights():
    flat('M_RoomGlow','return C*1.25;'); flat('M_RoomScreen','return T*C*.92;'); flat('M_RoomSign','return T*C*1.5;','TRANSLUCENT','return A;')
    # the lit panel behind a shirt: brightest under its strip
    m=Mat('M_RoomLit'); t=m.tex('Map',WHITE,up(m)); m.out(m.hl('return T*.5;',F3,T=(t,'RGB')),P.MP_BASE_COLOR); m.out(m.e('Constant',r=.7),P.MP_ROUGHNESS)
    m.out(m.hl('float y=1-U.y;return T*C*(.35+1.1*exp(-U.y*3.2))*float3(1,.93,.84);',F3,T=(t,'RGB'),C=(m.ve('Color'),'RGB'),U=up(m)),P.MP_EMISSIVE_COLOR); m.done()
def bottle():
    # thin clear plastic with water in it: rim dark and bright, the middle nearly nothing. Uv: around, cm along
    m=Mat('M_RoomBottle',blend='TRANSLUCENT',tangent_space_normal=False,translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); V=m.e('CameraVectorWS'); I=dict(V=V,N=N(m),U=m.uv(0),C=(m.ve('Color'),'RGB'))
    m.out(m.hl('float f=1-saturate(abs(dot(N,V)));float lab=smoothstep(6.6,6.7,U.y)*(1-smoothstep(10.6,10.7,U.y));return lerp(C*lerp(.10,.35,f),float3(.82,.85,.88)*(.6+.4*step(.5,frac(U.x*3+U.y*.12))),lab*.85);',F3,**I),P.MP_BASE_COLOR)
    m.out(m.hl('float f=1-saturate(abs(dot(N,V)));float lab=smoothstep(6.6,6.7,U.y)*(1-smoothstep(10.6,10.7,U.y));float wat=1-smoothstep(12.8,12.9,U.y);return saturate(max(lerp(.30,.80,pow(f,2))+.12*wat,lab*.93));',F1,**I),P.MP_OPACITY)
    m.out(m.hl('float f=1-saturate(abs(dot(N,V)));float s=pow(saturate(1-abs(dot(N,normalize(cross(V,float3(0,0,1))))-.45)*7),2);return C*(.05+.22*pow(f,3))+.55*s*float3(1,.96,.9);',F3,**I),P.MP_EMISSIVE_COLOR)
    m.out(m.e('Constant',r=.08),P.MP_ROUGHNESS); m.out(N(m),P.MP_NORMAL); m.done()
def check():
    for n in('Floor','Wood','Paint','Leather','Metal','Plastic','Towel','Bag','Glow','Screen','Sign','Lit','Bottle','Web','Shade'):
        s=M.get_statistics(unreal.load_asset(O+'M_Room'+n)); L('stat','M_Room'+n,'ps',s.num_pixel_shader_instructions,'samplers',s.num_samplers,'' if s.num_pixel_shader_instructions>0 else 'DID NOT COMPILE')
only=[x[8:].split(',') for x in unreal.SystemLibrary.get_command_line().split() if x.startswith('-VFOnly=')]
for f in(wood,paint,leather,metal,plastic,towel,bag,web,shade,floor,lights,bottle,check):
    if only and f.__name__ not in only[0]+['check']: continue
    try: f()
    except Exception: L('FAILED',f.__name__,traceback.format_exc().replace('\n',' | '))
L('DONE')
