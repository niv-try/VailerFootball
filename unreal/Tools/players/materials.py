# Materials of the new players in /Game/VF/Players: M_Kit, M_Head, M_Limb, M_EyeP, M_Lash, M_HairP and one hair instance per style.
import unreal, traceback
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary; M=unreal.MaterialEditingLibrary; P=unreal.MaterialProperty; AT=unreal.AssetToolsHelpers.get_asset_tools()
O='/Game/VF/Players/'; F1,F2,F3=(getattr(unreal.CustomMaterialOutputType,'CMOT_FLOAT%d'%i) for i in(1,2,3)); ST=unreal.MaterialSamplerType
WHITE='/Engine/EngineResources/WhiteSquareTexture'; BLACK='/Engine/EngineResources/Black'
class Mat:
    def __init__(s,n,shade='DEFAULT_LIT',blend='OPAQUE',**kw):
        p=O+n; s.n=n
        if E.does_asset_exist(p): s.m=E.load_asset(p); [M.delete_all_material_expressions(s.m) for _ in range(12) if M.get_num_material_expressions(s.m)]
        else: s.m=AT.create_asset(n,O[:-1],unreal.Material,unreal.MaterialFactoryNew())
        for k,v in dict(blend_mode=getattr(unreal.BlendMode,'BLEND_'+blend),shading_model=getattr(unreal.MaterialShadingModel,'MSM_'+shade),used_with_skeletal_mesh=True,**kw).items(): s.m.set_editor_property(k,v)
        s.y=0; s.c={}
    def e(s,cls,**k):
        s.y+=130; x=M.create_material_expression(s.m,getattr(unreal,'MaterialExpression'+cls),-900,s.y)
        for a,b in k.items(): x.set_editor_property(a,b)
        return x
    def once(s,k,f):
        if k not in s.c: s.c[k]=f()
        return s.c[k]
    def uv(s,i): return s.once('uv%d'%i,lambda:s.e('TextureCoordinate',coordinate_index=i))
    def sc(s,n,v=0): return s.once(n,lambda:s.e('ScalarParameter',parameter_name=n,default_value=v))
    def ve(s,n,v=(1,1,1,1)): return s.once(n,lambda:s.e('VectorParameter',parameter_name=n,default_value=unreal.LinearColor(*v)))
    def tex(s,n,path,uv=None,obj=False):
        t=unreal.load_asset(path); assert t,path
        cs=str(t.get_editor_property('compression_settings')); st=ST.SAMPLERTYPE_NORMAL if 'NORMALMAP' in cs else ST.SAMPLERTYPE_MASKS if 'MASKS' in cs else ST.SAMPLERTYPE_COLOR if t.get_editor_property('srgb') else ST.SAMPLERTYPE_LINEAR_COLOR
        x=s.e('TextureObjectParameter' if obj else 'TextureSampleParameter2D',parameter_name=n,texture=t,sampler_type=st)
        if uv: assert M.connect_material_expressions(uv,'',x,'UVs')
        return x
    def hl(s,code,out,**ins):
        x=s.e('Custom',code=code,output_type=out); c=[]
        for n in ins: i=unreal.CustomInput(); i.set_editor_property('input_name',n); c.append(i)
        x.set_editor_property('inputs',c,unreal.PropertyAccessChangeNotifyMode.NEVER)
        for n,v in ins.items():
            v=v if isinstance(v,tuple) else (v,''); assert M.connect_material_expressions(v[0],v[1],x,n),(s.n,n)
        return x
    def out(s,x,p,pin=''): assert M.connect_material_property(x,pin,p),(s.n,p)
    def done(s): M.recompile_material(s.m); E.save_loaded_asset(s.m,False); L('made',s.n)
# rain: cloth and skin get darker and shine; the game sets Wet in one shared place (stadium/mats.py makes it)
WETS=dict(M_Kit=(.72,.72),M_Staff=(.72,.55),M_Head=(.92,.62),M_Limb=(.9,.58),M_HairCards=(.6,.55),M_HairHelmet=(.6,.55)); out0=Mat.out
def outw(s,x,p,pin=''):
    if s.n in WETS and p in(P.MP_BASE_COLOR,P.MP_ROUGHNESS):
        base=p==P.MP_BASE_COLOR; w=s.once('mpcWet',lambda:s.e('CollectionParameter',collection=unreal.load_asset('/Game/VF/Stadium/MPC_VF'),parameter_name='Wet'))
        x=s.hl('return c*lerp(1,%s,Wet);'%WETS[s.n][0 if base else 1],F3 if base else F1,c=(x,pin),Wet=w); pin=''
    return out0(s,x,p,pin)
Mat.out=outw
# how cloth lies in a pose, and the way from the picture to the cloth: shared by the kit and the suits
cloth="""struct Cl{Texture2D T;SamplerState S;float4 A,B;
float v(float2 q){return Texture2DSampleLevel(T,S,(q+A.w*37.7)/32,0).r;}
float rid(float2 q){float a=1-abs(v(q)*2-1);return a*a*(3-2*a);}
float shirt(float3 p){float ax=abs(p.x),sx=p.x<0?-1:1,fr=p.z>-1?1:-1,arm=smoothstep(17.5,20.5,ax)*smoothstep(118,124,p.y);float h=0;
 float low=smoothstep(140,98,p.y),wob=(v(p.xy*.11+3)-.5)*5;
 h+=.34*low*rid(float2((p.x+wob+p.z*.8)*.16,p.y*.035))*(1-arm);                                                         // hangs from the chest
 float tw=clamp(A.x*2.2,-1,1);float2 d=float2(p.x*fr*sign(tw+.0001),p.y);h+=.62*abs(tw)*smoothstep(142,122,p.y)*rid(float2((d.x*.62+d.y*.78+wob*.5)*.17,(d.x*.78-d.y*.62)*.045+9))*(1-arm);   // wrung when the trunk turns
 float le=saturate(A.y*sx*3)*smoothstep(3,15,ax);h+=.7*le*exp(-pow((p.y-107)/12,2))*rid(float2((p.y+wob*.6+ax*.25)*.24,p.x*.05+5))*(1-arm);
 float bo=saturate(A.z*2.2+.15)*(fr>0?1:.25);h+=.6*bo*exp(-pow((p.y-103)/9,2))*rid(float2((p.y+wob*.7)*.22,p.x*.045+21))*(1-arm);
 float up=sx>0?B.z:B.w;float2 q=p.xy-float2(sx*17.5,131);float an=atan2(q.y,-q.x*sx),r=length(q);h+=.55*(.35+saturate(up))*smoothstep(.5,8,ax)*smoothstep(1.5,5,r)*exp(-r/11)*rid(float2(an*2.1+3*sx,r*.03+fr*4))*(1-arm);   // from under the arm
 h+=arm*.42*rid(float2((ax*.79+p.y*.61+wob*.3)*.21,(p.y*.79-ax*.61)*.08+sx*7+fr));return h;}
float shorts(float3 p){float ax=abs(p.x),sx=p.x<0?-1:1,fr=p.z>1?1:-1,wob=(v(p.xy*.13+13)-.5)*4;float up=sx>0?B.x:B.y;float2 q=float2(ax-6,p.y-88);float an=atan2(q.y,q.x),r=length(q);
 float h=.40*smoothstep(92,74,p.y)*rid(float2((p.x+wob+p.z*.7)*.19,p.y*.03+31));
 h+=.75*saturate(abs(up)*1.3+.12)*(fr>0==up>0?1:.45)*smoothstep(1,4,r)*exp(-r/13)*rid(float2(an*2.4+sx*5,r*.04+fr*3));return h;}
};
"""
jac="""float2 ux=ddx(U0),uy=ddy(U0);float det=ux.x*uy.y-ux.y*uy.x;float3 P=float3(U2.x,U2.y,U3.x)*100,px=ddx(P),py=ddy(P);det=abs(det)<1e-14?1e-14:det;
float3 Pu=(px*uy.y-py*ux.y)/det,Pv=(py*ux.x-px*uy.x)/det;Pu/=max(length(Pu),1e-4);Pv/=max(length(Pv),1e-4);float foot=max(length(px),length(py));
float2 gx=ddx(U1),gy=ddy(U1);float2 Gu=(gx*uy.y-gy*ux.y)/det,Gv=(gy*ux.x-gx*uy.x)/det;float su=max(length((px*uy.y-py*ux.y)/det),1e-4),sv=max(length((py*ux.x-px*uy.x)/det),1e-4);Gu/=su;Gv/=sv;
"""
def kit():
    m=Mat('M_Kit',two_sided=True); u0,u1,u2,u3=[m.uv(i) for i in range(4)]; r='int r=(int)round(U3.y);'
    # the boot: a cm across, b cm along and up, z0 height over the ground, f from heel to toe. ST a row of stitches at d = 0
    bt="""float a=U0.x*10,b=U0.y*10,z0=U1.x,f=U1.y,g=f+.55*z0;float lace=smoothstep(4.0,4.6,z0)*step(10.5,f)*(1-smoothstep(18.6,19,f));
#define ST(d,v) ((1-smoothstep(.035,.075,abs(d)))*smoothstep(.16,.24,abs(frac((v)/.34)-.5)))
"""
    # cloth, in the space the kit was made in: p = x, z, y in cm. fold() is the lie of the cloth in this pose, seam() what the tailor did, weave() the knit itself.
    # PA: twist, lean, bow of the trunk and a number of the player's own. PB: thigh and arm raised, first the side of +x, then the other
    seam="""struct Se{
float st(float d,float v){return exp(-pow(d/.07,2))*smoothstep(.12,.26,abs(frac(v/.42)-.5));}        // one row of stitches
float gr(float d,float w){return exp(-pow(d/w,2));}
// x: height in cm, y: how much darker, z: thread
float3 shirt(float3 p,float2 u,bool sl,float lg){float ax=abs(p.x);float3 o=0;
 if(u.x<50){float a=atan2(p.z-1,p.x);o.x+=.045*sin(a*105);o.y+=.10*(.5-.5*sin(a*105));o.x+=.10*exp(-pow((p.y-152.6)/1.6,2));return o;}
 if(sl){o.x-=.03*gr(u.y-2.0,.07);o.y+=.3*gr(u.y-2.0,.08);o.z+=st(u.y-2.35,p.y+p.z);return o;}
 if(u.y<30&&lg<.5){o.x+=.05*(1-smoothstep(1.85,1.95,u.y));o.x-=.05*gr(u.y-1.95,.06);o.y+=.35*gr(u.y-1.95,.07);o.z+=st(u.y-.35,p.z)+st(u.y-1.65,p.z);}
 float d=ax-17.6-max(0,(141-p.y))*.10,k=smoothstep(126,129,p.y);o.x-=.06*k*gr(d,.10);o.x+=.03*k*gr(d+.35,.25);o.y+=.42*k*gr(d,.10);o.z+=k*(st(d+.28,p.y)+st(d+.62,p.y));   // armhole
 float s=p.z+1.3+(p.y>140?-1.6:0);k=(1-smoothstep(125,128,p.y))*step(11,ax)+smoothstep(143,145,p.y)*step(7.5,ax)*step(ax,17);o.x-=.05*k*gr(s,.09);o.y+=.38*k*gr(s,.09);o.z+=k*st(s-.3,p.y>140?p.x:p.y);   // side and shoulder
 float hm=p.y-91.6;o.x+=.035*(1-smoothstep(-.1,.1,hm));o.y+=.16*gr(hm,.12);o.z+=st(hm+.12,p.x+p.z)+st(hm+.55,p.x+p.z);return o;}
float3 shorts(float3 p,float2 u){float ax=abs(p.x);float3 o=0;float wb=smoothstep(92.3,92.6,p.y);float a=atan2(p.z,p.x);o.x+=wb*(.12+.05*sin(a*120));o.y+=wb*.2*(.5-.5*sin(a*120))+.45*gr(p.y-92.4,.14);o.z+=st(p.y-94,p.x);
 o.x+=.035*(1-smoothstep(1.35,1.45,u.y));o.y+=.16*gr(u.y-1.45,.1);o.z+=st(u.y-1.2,p.x+p.z);o.x-=.05*gr(p.x,.08)*step(80,p.y);o.y+=.35*gr(p.x,.08)*step(80,p.y);
 float s=p.z-1.6;o.x-=.05*gr(s,.09)*step(14,ax);o.y+=.35*gr(s,.09)*step(14,ax);o.z+=st(s-.35,p.y)*step(14,ax);
 if(p.z>3&&p.y>80&&p.y<93){float e=min(abs(ax-1.1-.5*sin(p.y*.5+(p.x>0?1:0))-(93-p.y)*.10),9);float c=(1-smoothstep(.22,.30,e))*smoothstep(p.x>0?81.5:83,p.x>0?82:83.5,p.y);o.x+=.22*c;o.y+=.5*exp(-e*e/.3)*(1-c)*step(82,p.y);o.z+=2*c*(.7+.3*sin((p.y+p.x)*18));}return o;}   // the cord
};
"""
    # mesh of the knit: rows of small holes, set off against each other. Bigger under the arms and at the sides
    weave="""float2 kq=U0*(r==0?250:430);bool side=(r==1||r==6)&&((abs(U2.x*100)>13.5&&U2.y*100<131)||(r==6));kq*=side?.62:1;kq.x+=.5*step(1,fmod(abs(floor(kq.y)),2));float kf=saturate(1.5-2.4*max(length(ddx(U0)),length(ddy(U0)))*(r==0?250:430)*(side?.62:1));float2 kc=frac(kq)-.5;float hole=(1-smoothstep(.16,.34,length(kc*float2(1,1.15))));
"""
    nz=m.tex('NoiseT','/Game/VF/Stadium/T_Noise',obj=True); PA,PB=(m.ve('PoseA',(0,0,0,.3)),'RGBA'),(m.ve('PoseB',(0,0,0,0)),'RGBA')
    lin=dict(Shirt=(.8,.03,.04,1),Shirt2=(1,1,1,1),Short=(1,1,1,1),Trim=(.8,.03,.04,1),Sock=(.8,.03,.04,1),Sock2=(1,1,1,1),Boot=(.05,.05,.05,1),Num=(1,1,1,1),Glove=(.9,.9,.9,1))
    col=r+'''float x=U2.x*100,z=U2.y*100,y=U3.x*100;float w=clamp(fwidth(U1.y),.02,.7),wx=max(fwidth(U1.x),.02);float3 c=Shirt;
float2 dx=ddx(U2)*100,dy=ddy(U2)*100;
#define BAND(v,a,b,q) (smoothstep(a-q,a+q,v)*(1-smoothstep(b-q,b+q,v)))
if(r==1||r==6){float2 aq=float2(abs(x)-18.3,z-144.4);float at=dot(aq,float2(.607,-.795));float arm=r==6?1:step(7,at)*step(length(float3(aq-at*float2(.607,-.795),y+2-at*.03)),11.8),k=0;
 if(Pat>.5&&Pat<1.5)k=saturate(.5-cos(x*.8267)/max(fwidth(x)*.8267,.02));else if(Pat>1.5&&Pat<2.5)k=BAND(z,121,131,.1)*(1-arm);else if(Pat>2.5&&Pat<3.5)k=smoothstep(139.4,139.6,z);else if(Pat>3.5)k=saturate(.5+cos(z*.7854)/max(fwidth(z)*.7854,.02));
 c=lerp(Shirt,Shirt2,k);
 if(Pat>.5&&y<0&&abs(x)<11&&z>112.5&&z<148)c=Shirt;
 float t=r==6?1-smoothstep(1.9-w,1.9+w,U1.y):max(1-step(50,U1.x),(1-smoothstep(1.9-w,1.9+w,U1.y))*(1-Long));
 float2 p=0;float s=1;bool on=false;
 if(!arm&&y<-1){if(z<141){s=.165;p=float2(187-x/s,232+(127.5-z)/s);on=p.y>150&&p.y<322;}else{s=.155;p=float2(187-x/s,112+(144-z)/s);on=p.y>89&&p.y<137;}s=-s;}
 else if(!arm&&y>1&&abs(x+7.5)<6){s=.072;p=float2(187+(x+7.5)/s,232+(134-z)/s);on=p.y>150&&p.y<322;}
 if(on&&abs(p.x-187)<99){float2 g=1/float2(200*s,-240*abs(s));float a=Texture2DSampleGrad(Mark,MarkSampler,(p-float2(87,88))/float2(200,240),dx*g,dy*g).r;c=lerp(c,Num,a);}
 c=lerp(c,Shirt2,t);}
else if(r==0){c=lerp(Short,Trim,BAND(U1.y,1.6,2.6,w));if(z>89.2&&abs(x)>12.3)c=Shirt;
 if(y>3&&abs(x-13)<4.5&&z>66&&z<82){float s=.052;float2 p=float2(187+(x-13)/s,232+(74-z)/s);if(p.y>150&&p.y<322){float2 g=1/float2(200*s,-240*s);c=lerp(c,Trim,Texture2DSampleGrad(Mark,MarkSampler,(p-float2(87,88))/float2(200,240),dx*g,dy*g).r);}}}
else if(r==2){float k=max(BAND(U1.x,1.6,3.2,wx),BAND(U1.x,4.6,6.2,wx));float rib=.5+.5*sin(U0.x*213.6),f=saturate(1-fwidth(U0.x*34)*1.5);c=lerp(Sock,Sock2,k)*lerp(1,.84+.16*rib,f);}
else if(r==3){BT float lum=dot(Boot,float3(.3,.6,.1));float3 d=lum>.12?float3(.016,.018,.024):float3(.62,.64,.66);float wh=max(fwidth(z0),.02),wg=max(fwidth(g),.03),wa=max(fwidth(a),.03);
 float gr=Texture2DSample(Nz,NzSampler,float2(a,b)*11/32).r,cl=Texture2DSample(Nz,NzSampler,float2(a,b)*.55/32+.3).g;
 c=Boot*(.80+.26*gr)*(.84+.32*cl);
 c=lerp(c,Boot*lerp(.62,1.7,step(lum,.03)),1-smoothstep(9.2-wg,9.2+wg,g));                                             // heel counter, a shade apart
 c=lerp(c,d,(1-smoothstep(.16-wg*.5,.16+wg*.5,abs(g-9.75)))*.9);                                                                    // piping along it
 float st=max(ST(g-8.85,b),ST(abs(a)-2.05,b)*lace);for(int i=0;i<4;i++)st=max(st,.7*ST(f-19.4-i*1.25+a*a*.09-.2,a));c=lerp(c,lerp(Boot,.45,.45),st*saturate(.14/wa));   // stitching
 float tg=lace*(1-smoothstep(1.7-wa,1.7+wa,abs(a)));c=lerp(c,Boot*.55+.012,tg);
 float cr=min(abs(frac((f-10.5)/1.2+a*.16)-.5),abs(frac((f-10.5)/1.2-a*.16)-.5));c=lerp(c,d*(.8+.3*gr),lace*smoothstep(.10,.16,wa)*(1-smoothstep(1.95,2.05,abs(a)))*(1-smoothstep(.13,.13+wa*.8,cr)));   // crossed laces
 c*=1-.7*(1-smoothstep(.07,.07+wh,abs(z0-.98)));float so=1-smoothstep(.92-wh,.92+wh,z0);c=lerp(c,d*.85*(.9+.2*gr),so);
 c*=lerp(1,float3(.62,.66,.42),smoothstep(2.4,.3,z0)*smoothstep(.42,.7,cl)*.55);}                                             // the pitch leaves its colour low down
else if(r==4)c=lerp(Boot,.1,.5);
else if(r==7){float lum=dot(Boot,float3(.3,.6,.1));c=lum>.12?float3(.03,.033,.04):float3(.66,.68,.70);c*=.78+.3*Texture2DSample(Nz,NzSampler,float2(x+y,z)*22/32).r;}   // laces
else{float k=BAND(U1.y,2,4.6,w);c=lerp(Glove,float3(.03,.032,.036),k);}
if(r<2||r==6){WV Cl k;k.T=Nz;k.S=NzSampler;k.A=PA;k.B=PB;Se e;float3 P=float3(x,z,y);float3 o=r==0?e.shorts(P,U1):e.shirt(P,U1,r==6,Long);
 float h=r==0?k.shorts(P):k.shirt(P);float ft=max(length(dx),length(dy)),vis=saturate(.22/max(ft,.001));if(U1.x<50)h=.2;
 c*=lerp(.955,1-(side?.34:.24)*hole+.03,kf);c*=1-o.y*vis;c=lerp(c,c*.55+.16,saturate(o.z)*.75*saturate(.14/max(ft,.001)));
 c*=.60+.50*smoothstep(-.08,.55,h);if(r!=0&&y>0&&abs(x)>16&&z<131)c*=.96;}
if(r==2){float d=U1.x;c*=1-.28*exp(-pow((d-4.0)/.16,2))*saturate(.3/wx);float kn=frac(U0.y*46+.5*step(.5,frac(U0.x*34)));c*=lerp(1,.90+.14*smoothstep(.1,.5,abs(kn-.5)),saturate(1.4-fwidth(U0.y*46)*2));}
c=min(c,.8);if(r<3||r==6)c*=.88;return c*(r==1?lerp(.78,1,A1.r):r==0?lerp(.85,1,A0.r):1);'''
    v={k:m.ve(k,q) for k,q in lin.items()}
    a1,a0=m.tex('ShirtAO',O+'T_Shirt_AO',u0),m.tex('ShortAO',O+'T_Short_AO',u0)
    c=m.hl(cloth+seam+col.replace('BT ',bt).replace('WV ',weave),F3,PA=PA,PB=PB,Nz=nz,U0=u0,U1=u1,U2=u2,U3=u3,Pat=m.sc('Pat'),Long=m.sc('Long'),Mark=m.tex('Mark',BLACK,obj=True),A1=(a1,'RGB'),A0=(a0,'RGB'),**v); m.out(c,P.MP_BASE_COLOR)
    m.out(m.hl(r+weave+'if(r<2||r==6)return lerp(.74,lerp(.66,.86,hole),kf);return r==7?.8:r==1||r==6?.72:r==0?.66:r==2?.85:r==3?lerp(.4,.56,Texture2DSample(Nz,NzSampler,U0*110/32).r)+.12*(1-step(.95,U1.x)):r==5?.6:.45;',F1,U0=u0,U1=u1,U2=u2,U3=u3,Nz=nz),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.35),P.MP_SPECULAR)
    ku=m.hl(r+'return U0*(r==1?90:r==0?80:r==6?40:r==2?14:12);',F2,U0=u0,U3=u3); cu=m.hl(r+'return U0*(r==0?1.2:r==6?1.1:1.75);',F2,U0=u0,U3=u3)
    n=m.hl(cloth+seam+r+jac+weave+"""float3 n=float3(0,0,1);if(r==1)n=float3(N1.xy*1.25,N1.z);else if(r==0)n=float3(N0.xy*.12,N0.z);float k=r==1||r==6?.30:r==0?.22:r==2?.7:r==3?.05:.4;float q=r==1?.28:r==6?.5:r==0?.25:0;n.xy+=K.xy*k+W.xy*q;
if(r<2||r==6){Cl c;c.T=Nz;c.S=NzSampler;c.A=PA;c.B=PB;Se s;bool band=r!=0&&U1.x<50;
 if(!band){float e=max(.45,foot*.7);float h0=r==0?c.shorts(P):c.shirt(P),h1=r==0?c.shorts(P+Pu*e):c.shirt(P+Pu*e),h2=r==0?c.shorts(P+Pv*e):c.shirt(P+Pv*e);float2 fs=float2(h1-h0,h2-h0)/e*6;n.xy-=fs/(1+.55*length(fs));}
 float e=max(.05,foot*.6),vis=saturate(.12/max(foot,.001));if(vis>.05){float3 a=r==0?s.shorts(P,U1):s.shirt(P,U1,r==6,Long),b=r==0?s.shorts(P+Pu*e,U1+Gu*e):s.shirt(P+Pu*e,U1+Gu*e,r==6,Long),d=r==0?s.shorts(P+Pv*e,U1+Gv*e):s.shirt(P+Pv*e,U1+Gv*e,r==6,Long);
  float3 z=a.x+.03*min(a.z,1),y=b.x+.03*min(b.z,1),w=d.x+.03*min(d.z,1);n.xy-=float2(y.x-z.x,w.x-z.x)/e*vis;
  // printed numbers lie on the cloth with an edge that catches light
  if(r==1&&U1.x>50){float3 Q[3]={P,P+Pu*e,P+Pv*e};float m[3];[unroll]for(int i=0;i<3;i++){m[i]=0;float2 p=0;float t=0;if(abs(Q[i].x)<19.5&&P.z<-1){if(Q[i].y<141){t=.165;p=float2(187-Q[i].x/t,232+(127.5-Q[i].y)/t);t*=p.y>150&&p.y<322;}else{t=.155;p=float2(187-Q[i].x/t,112+(144-Q[i].y)/t);t*=p.y>89&&p.y<137;}}
    else if(P.z>1&&abs(Q[i].x+7.5)<6){t=.072;p=float2(187+(Q[i].x+7.5)/t,232+(134-Q[i].y)/t);t*=p.y>150&&p.y<322;}
    if(t>0&&abs(p.x-187)<99)m[i]=Texture2DSampleLevel(Mark,MarkSampler,(p-float2(87,88))/float2(200,240),max(0,log2(foot/t*4))).r;}
   n.xy-=float2(m[1]-m[0],m[2]-m[0])*.035/e*vis;}}
 float2 hd=-kc*float2(1,1.15)*smoothstep(.08,.2,length(kc))*(1-smoothstep(.2,.42,length(kc)));n.xy+=hd*(side?1.5:1.1)*kf;}
if(r==2){Cl CL;CL.T=Nz;CL.S=NzSampler;CL.A=PA;CL.B=PB;float d=U1.x,z=P.y;float3 rn=float3(cos(U0.x*213.6),0,0);n.x+=rn.x*.30*saturate(1-fwidth(U0.x*34)*1.5);
 float e=.4,am=smoothstep(22,12,z)*.32+.05;float2 a=float2(atan2(P.z-1,abs(P.x)-12)*1.1,z*.30);float h0=CL.rid(a+PA.w*9),h1=CL.rid(a+PA.w*9+float2(0,e*.30));n.y+=(h1-h0)*am/e*1.6*(Pv.y>0?-1:1);n.y+=(exp(-pow((d-4.1)/.13,2))-exp(-pow((d-3.9)/.13,2)))*.5*saturate(.3/max(foot,.01))*(Pv.y>0?1:-1);}
if(r==3){"""+bt+"""float e=max(.035,fwidth(b)*.6),h[3];float vis=saturate(.09/max(fwidth(b),.001));
 for(int i=0;i<3;i++){float A=a+(i==1?e:0),B=b+(i==2?e:0),F=B-z0,GG=F+.55*z0;float2 v=float2(A,B);
  float s=abs(Texture2DSampleLevel(Nz,NzSampler,v*11/32,0).r-.5)*.010+abs(Texture2DSampleLevel(Nz,NzSampler,v*4.6/32+.4,0).r-.5)*.014;             // grain and creases of leather
  s-=.075*exp(-pow((GG-9.2)/.09,2));s+=.05*exp(-pow((GG-9.75)/.16,2));
  for(int j=0;j<4;j++)s-=.055*exp(-pow((F-19.4-j*1.25+A*A*.09)/.13,2))*(1-smoothstep(3.2,4.2,abs(A)))*(1-lace);
  s-=.06*lace*exp(-pow((abs(A)-1.8)/.1,2));float cr=min(abs(frac((F-10.5)/1.2+A*.16)-.5),abs(frac((F-10.5)/1.2-A*.16)-.5));s+=.0*cr;h[i]=s;}
 n.xy-=float2(h[1]-h[0],h[2]-h[0])/e*1.25*vis*step(1.0,z0);n.z=1;}
return normalize(n);""",F3,PA=PA,PB=PB,U2=u2,Long=m.sc("Long"),Mark=m.tex("Mark",BLACK,obj=True),U0=u0,U1=u1,Nz=nz,U3=u3,N1=(m.tex('ShirtN',O+'T_Shirt_N',u0),'RGB'),N0=(m.tex('ShortN',O+'T_Short_N',u0),'RGB'),K=(m.tex('KnitN',O+'T_Knit_N',ku),'RGB'),W=(m.tex('CreaseN',O+'T_Crease_N',cu),'RGB')); m.out(n,P.MP_NORMAL); m.done()
def express(m):
    # lids, brows, lips and jaw for the close-ups in the dressing room; at rest (Face all zero) nothing moves. Everything in cm in the head's rest pose
    X,Y,Z=[(m.ve(n,(0,0,0,0)),'RGBA') for n in('HeadX','HeadY','HeadZ')]
    m.out(m.hl("""if(dot(abs(Face),1)<.001)return 0;float sx=P.x<0?-1:1;float3 q=float3(P.x*sx,P.yz)-Eye.xyz;float R=max(Eye.w,1);float3 o=0;
// the upper lid turns around the eyeball
float d=length(q),w=(1-smoothstep(R+.35,R+1.0,d))*step(0,q.y)*step(R-.12,d);float a=atan2(q.z,max(q.y,.01)),l=length(q.yz);
float b=a-Face.x*.62*w*smoothstep(-.22,.02,a)*(1-smoothstep(.55,1.15,a));o.yz+=float2(cos(b)-cos(a),sin(b)-sin(a))*l;
// brows: down and together when angry
float br=exp(-dot(pow((q-float3(-.5,.9,2.1))/float3(1.9,1.6,.8),2),1));o+=br*Face.y*float3(-.16*sx,.05,-.34);
// corners of the mouth, up or down
float hw=Mouth.z,mz=Mouth.y;float2 c=float2(abs(P.x)-hw,P.z-mz);float cr=exp(-dot(c*c,float2(.7,.5)))*step(Mouth.w,P.y);o+=cr*Face.z*float3(.28*sx,-.12,Face.z>0?.42:.30);
// the jaw: everything below the line between the lips
float k=1-smoothstep(hw*.55,hw*1.25,abs(P.x)),low=lerp(smoothstep(mz+1.2,mz-1.6,P.z),smoothstep(mz+.03,mz-.03,P.z),k)*smoothstep(Mouth.w-1,Mouth.w+4,P.y)*(1-smoothstep(5.5,8,abs(P.x)))*smoothstep(mz-7.5,mz-4,P.z);
o+=low*Face.w*float3(0,-.28,-1.05)*lerp(1,.75,smoothstep(mz-2,mz-5,P.z));
return (X.xyz*o.x+Y.xyz*o.y+Z.xyz*o.z)*X.w;""",F3,P=m.e('PreSkinnedPosition'),Face=(m.ve('Face',(0,0,0,0)),'RGBA'),Eye=(m.ve('EyeAt',(3.15,11.5,160,1.2)),'RGBA'),Mouth=(m.ve('MouthAt',(13.2,153,2.45,4)),'RGBA'),X=X,Y=Y,Z=Z),P.MP_WORLD_POSITION_OFFSET)
def skin():
    ssp=unreal.load_asset(O+'SSP_Skin')
    for n,b,face in(('M_Head','T_Head_P',True),('M_Limb','T_Body',False)):
        m=Mat(n,'SUBSURFACE_PROFILE',subsurface_profile=ssp); u=m.uv(0); bc,nn,sr=m.tex('BC',O+b+'_BC',u),m.tex('N',O+b+'_N',u),m.tex('S',O+b+'_S',u)
        if face:
            I=dict(Br=(m.tex('BrowT',O+'T_Brow',u),'RGBA'),Bd=(m.tex('BeardT',O+'T_Beard',u),'RGBA'),Sc=(m.tex('ScalpT',O+'T_Scalp',u),'RGBA'),Wb=(m.ve('BrowW',(1,0,0,0)),'RGBA'),Wd=(m.ve('BeardW',(0,0,0,0)),'RGBA'),Ws=(m.ve('ScalpW',(0,0,0,0)),'RGBA'))
            K='float kb=saturate(dot(Br,Wb)*1.7),kd=saturate(dot(Bd,Wd*float4(1.9,2.8,1.9,1))),ks=saturate(dot(Sc,Ws)*1.9);float k=max(kb,max(kd,ks));'
            m.out(m.hl(K+'float3 c=T.rgb*Tint.rgb;return lerp(c,H.rgb*lerp(1,.8,kb),k*.93);',F3,T=(bc,'RGB'),Tint=m.ve('Tint'),H=m.ve('Hair',(.02,.012,.008,1)),**I),P.MP_BASE_COLOR)
            m.out(m.hl(K+'return lerp(S.g*Wet,.62,k);',F1,S=(sr,'RGB'),Wet=m.sc('Wet',.96),**I),P.MP_ROUGHNESS); m.out(m.hl(K+'return .62*(1-k*.9);',F1,**I),P.MP_OPACITY)
        else:
            m.out(m.hl('return T.rgb*Tint.rgb;',F3,T=(bc,'RGB'),Tint=m.ve('Tint')),P.MP_BASE_COLOR); m.out(m.hl('return S.g*Wet;',F1,S=(sr,'RGB'),Wet=m.sc('Wet',.96)),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.6),P.MP_OPACITY)
        m.out(m.hl('return S.r*.45;',F1,S=(sr,'RGB')),P.MP_SPECULAR); m.out(nn,P.MP_NORMAL,'RGB'); express(m) if face else None; m.done()
def eyes():
    m=Mat('M_EyeP'); u=m.uv(0); iu=m.hl('return (U-.5)/.36+.5;',F2,U=u)
    m.out(m.hl('float d=length(U-.5);float i=1-smoothstep(.158,.172,d);float3 ir=I.rgb;float g=dot(ir,float3(.4,.5,.1));ir=lerp(ir,g*C.rgb*8,C.a)*(1-smoothstep(.125,.17,d)*.8);return lerp(S.rgb*float3(.72,.70,.69),ir,i);',F3,U=u,I=(m.tex('IrisT',O+'T_Iris',iu),'RGB'),S=(m.tex('ScleraT',O+'T_Sclera',u),'RGB'),C=(m.ve('Iris',(.2,.1,.05,0)),'RGBA')),P.MP_BASE_COLOR)
    m.out(m.e('Constant',r=.1),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.45),P.MP_SPECULAR); m.done()
    m=Mat('M_Lash',blend='MASKED',two_sided=True,opacity_mask_clip_value=.33); t=m.tex('T',O+'T_Lash',m.uv(0)); m.out(m.e('Constant3Vector',constant=unreal.LinearColor(.008,.006,.005,1)),P.MP_BASE_COLOR); m.out(m.hl('return max(T.r,max(T.g,T.b))*1.3;',F1,T=(t,'RGB')),P.MP_OPACITY_MASK); m.out(m.e('Constant',r=.6),P.MP_ROUGHNESS); express(m); m.done()
def hair():
    for n,k in(('M_HairCards',0),('M_HairHelmet',1)):
        m=Mat(n,'DEFAULT_LIT','MASKED',two_sided=True,opacity_mask_clip_value=.33); u=m.uv(0); t=m.tex('Map',O+('T_Hair_S_Clean_R' if k else 'T_Hair_S_Clean_A'),u); c=m.ve('Color',(.02,.012,.008,1)); I=dict(T=(t,'RGBA'),U=u,C=c)
        m.out(m.hl('float v='+('T.b' if k else 'lerp(T.g,T.b,.5)')+';float q=dot(C.rgb,float3(.3,.6,.1));float3 c=lerp(C.rgb,q,saturate(q*1.2)*.45);return c*lerp(.22,1.25,saturate(v*1.3-.1));',F3,**I),P.MP_BASE_COLOR)
        cov=m.hl('float2 q=U*2048;float l=max(0,.5*log2(max(dot(ddx(q),ddx(q)),dot(ddy(q),ddy(q)))));return '+('T.a' if k else 'saturate(T.r*(1.25+l*.55))')+';',F1,**I)
        d=m.e('MaterialFunctionCall'); d.set_editor_property('material_function',unreal.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA')); assert M.connect_material_expressions(cov,'',d,'Alpha Threshold') or M.connect_material_expressions(cov,'',d,'AlphaThreshold'); m.out(d,P.MP_OPACITY_MASK)
        m.out(m.hl('return lerp(.7,.5,T.b);',F1,**I),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.03),P.MP_SPECULAR); m.done()
    for s in 'Hair_S_Clean Hair_S_Casual Hair_S_SweptUp Hair_S_SideSweptFringe Hair_S_Messy Hair_S_SlickBack Hair_S_PulledBack Hair_S_CurlyFade Hair_S_AfroFade Hair_S_Coil Hair_L_AfroCurly Hair_S_Cornrows Hair_M_TwistedBraids'.split():
        for k,q,b in(('Cards','A','M_HairCards'),('Helmet','R','M_HairHelmet')):
            n='MI_%s_%s'%(s,k)
            if E.does_asset_exist(O+n): E.delete_asset(O+n)
            i=AT.create_asset(n,O[:-1],unreal.MaterialInstanceConstant,unreal.MaterialInstanceConstantFactoryNew()); M.set_material_instance_parent(i,unreal.load_asset(O+b)); M.set_material_instance_texture_parameter_value(i,'Map',unreal.load_asset(O+'T_%s_%s'%(s,q))); E.save_loaded_asset(i,False)
def staff():                                                           # the people beside the pitch: suit, track suit, bib. Regions as in staff.py
    m=Mat('M_Staff',two_sided=True); u0,u1,u2,u3=[m.uv(i) for i in range(4)]; r='int r=(int)round(U3.y);'
    lin=dict(Cloth=(.012,.014,.02,1),Legs=(.012,.014,.02,1),White=(.75,.76,.78,1),Accent=(.6,.01,.02,1),Bib=(.65,.72,.03,0),Boot=(.02,.02,.022,1))
    col=r+"""float x=U2.x*100,z=U2.y*100,y=U3.x*100,ax=abs(x),e=clamp(fwidth(x)+fwidth(z),.05,2);float3 c=Cloth.rgb;float ao=A1.r;
#define LINE(d,h) (1-smoothstep(h,h+e,abs(d)))
if(r==7){
 if(y>2){float v=saturate((z-114)/32),hw=7.4*pow(v,.8);
  // the shirt in the opening: a placket with its buttons, darker where the lapels lean over it
  float3 in_=White.rgb*(1-.18*LINE(ax-1.6,.06))*(1-.10*smoothstep(.3,.7,Texture2DSample(Nz,NzSampler,float2(x,z)*.9/32).g));in_*=lerp(.42,1,smoothstep(-.3,2.6,hw-ax))*lerp(1,.40,smoothstep(140.0,143.2,z+ax*.25));
  float open=v>0?1-smoothstep(hw-e*.5,hw+e*.5,ax):0;float k=0;
  if(z<115)k=max(k,LINE(x-(.9+max(0,95-z)*.12),.12));                  // the front edge
  k=max(k,.45*LINE(ax-(8.2+max(0,z-122)*.10),.07)*step(97,z)*step(z,126));   // dart
  if(z<143)k=max(k,.7*LINE(z-(130.5+(x-11)*.12),.16)*step(7.8,x)*step(x,15.5));   // breast pocket
  c*=1-.6*k;c=lerp(c,in_,open);}
 else {c*=1-.55*LINE(x,.08)*step(z,146);}
 if(y>2&&z>114.6&&z<143){float q=saturate((z-114)/20),d=ax-7.4*pow(saturate((z-114)/32),.8)-7.6*q*q*(3-2*q)-(z>138.6?-4.5*saturate((z-138.6)/2.5):0);c*=1-.55*exp(-max(d,0)/.8)*step(-.4,d);}   // in the shadow of the lapel
 c*=1-.45*LINE(ax-17.9-max(0,(141-z))*.10,.09)*smoothstep(124,128,z);}   // the seam that holds the sleeve
else if(r==15){c*=1.28;c*=1-.45*(1-smoothstep(.0,.30,U1.x));c*=1-.22*LINE(U1.x-.55,.05);}
else if(r==16){c=White.rgb*(1-.20*LINE(U1.x-.55,.05))*lerp(.34,1,smoothstep(0,.30,U1.x));}
else if(r==17){float s=frac((U1.y*.8+x*.9)*.42);c=Accent.rgb*lerp(.78,1.08,smoothstep(.40,.46,s)*(1-smoothstep(.94,1,s)));}
else if(r==18){float d=U1.x;c=.028+.03*Texture2DSample(Nz,NzSampler,float2(x,z)*3/32).g;c*=1-.75*(1-smoothstep(.10,.16,abs(length(float2(x+.9,z>107?z-111.6:z-102.2))-.18)))*step(.3,d);}
else if(r==8){c=lerp(White.rgb,Cloth.rgb,smoothstep(1.1-e*.5,1.1+e*.5,U1.y));c*=1-.5*LINE(U1.y-1.3,.15);}
else if(r==10){c=Legs.rgb*(1+.35*LINE(U1.x-12.7,.12)*step(6,U1.y));}
else if(r==11){c=Boot.rgb*(U1.x<.9?.45:1);}
else if(r==12){bool col=U1.x<50;float yoke=smoothstep(-.3*e,.3*e,z-(136+max(0,ax-6)*.35));
 if(col)c=lerp(Cloth.rgb,Accent.rgb,smoothstep(154,154.6,z)*step(0,y));
 else{c=lerp(c,Accent.rgb,LINE(z-(136+max(0,ax-6)*.35),.45));}
 if(y>2)c=lerp(c,.32,LINE(x,.22))*(1-.45*LINE(ax-.8,.2));
 float rib=saturate((93-z)/.4);c*=1-rib*.22*(.5+.5*sin(U0.x*900))*saturate(1-fwidth(U0.x*900)*.3);c*=1-.4*LINE(z-93,.12);
 if(!col){c*=1-.5*LINE(z-(103+(ax-15)*1.6),.14)*step(12,ax)*step(ax,18)*step(1,y);
  float hole=17.2-1.6*saturate((150-z)/18)+30*saturate((128-z)/5),neck=length(float2(x,(z-(y>0?151:156))*.8));
  float b=Bib.a*(1-smoothstep(hole-e*.5,hole+e*.5,ax))*smoothstep(8.6-e*.5,8.6+e*.5,neck)*smoothstep(90-e*.5,90+e*.5,z);
  float rim=max(LINE(ax-hole+.6,.35),max(LINE(neck-9.3,.35),LINE(z-90.8,.35)));c=lerp(c,Bib.rgb*(1-.3*rim),b);}}
else if(r==13){c=lerp(Cloth.rgb,Accent.rgb,LINE(U1.y-4.6,.35)*(1-Bib.a));c*=1-.35*LINE(U1.y-3.6,.1);}
else if(r==14){c=lerp(Legs.rgb,Accent.rgb,LINE(U1.x,.55)*step(1.2,U1.y)*(1-Bib.a));c*=1-.3*LINE(U1.y-2.2,.1);}
else{float f=U1.y,l=U0.x*10,wx=max(fwidth(U1.x),.02);float lum=dot(Boot.rgb,float3(.3,.6,.1));float3 d=lum>.12?float3(.016,.018,.024):float3(.62,.64,.66);
 c=lerp(Boot.rgb,d,1-smoothstep(1.3-wx,1.3+wx,U1.x));c=lerp(c,d,smoothstep(4,4.6,U1.x)*step(10.5,f)*step(f,19)*step(abs(l),1.6)*step(.5,frac((f-10.5)/1.2)));ao=1;}
if(r==7||r==12)c*=lerp(r==7?.86:.72,1,ao);
if(r==7||r==8||r==10||r==15){float2 q=r==8?U0*50:r==10?float2(y+x*.3,z):float2(x+y*.4,z);float mel=Texture2DSample(Nz,NzSampler,q*float2(2.6,1.1)/32).r*.6+Texture2DSample(Nz,NzSampler,q*7/32+.3).r*.4;   // wool is never one colour
 float tw=.5+.5*sin((q.x+q.y)*2*3.14159/.24),vis=saturate(1.3-e*7);bool white=r==7&&dot(c,1)>.9||r==8&&U1.y<1.1;if(!white){c=c*(.72+.56*mel)*lerp(1,.80+.40*tw,vis)+.004*mel;
  c+=(c*1.3+.010)*pow(1-saturate(abs(dot(normalize(Nw),Vw))),2.5);}}   // fibres stand off the cloth: a soft light edge
return min(c,.8);"""
    v={k:(m.ve(k,q),'RGBA') for k,q in lin.items()}; a1=m.tex('ShirtAO',O+'T_Shirt_AO',u0)
    m.out(m.hl(col,F3,U0=u0,U1=u1,U2=u2,U3=u3,A1=(a1,'RGB'),Nw=m.e('VertexNormalWS'),Vw=m.e('CameraVectorWS'),Nz=m.once('nzT',lambda:m.tex('NoiseT','/Game/VF/Stadium/T_Noise',obj=True)),**v),P.MP_BASE_COLOR)
    m.out(m.hl(r+'return r==11?.32:r==17?.42:r==18?.35:r==16?.8:r==3?.5:r<=10||r==15?.92:.7;',F1,U3=u3),P.MP_ROUGHNESS); m.out(m.hl(r+'return r==17?.5:r==11||r==18?.4:r<=10||r==15?.12:.3;',F1,U3=u3),P.MP_SPECULAR)
    ku=m.hl('return U0*60;',F2,U0=u0); cu=m.hl(r+'return U0*(r==7||r==12?1.5:1.1);',F2,U0=u0,U3=u3)
    nz=m.c["nzT"]; m.out(m.hl(cloth+r+jac+"""float3 n=float3(0,0,1);if(r==7||r==12)n=float3(N1.xy*(r==7?.10:1.5),N1.z);bool wool=r==7||r==8||r==10||r==15;float cl=r==11||r==3||r>15?0:1;n.xy+=K.xy*(wool?0:.2)*cl+W.xy*cl*(r==7?.10:r==8||r==10?.16:r==15?.05:.4);if(wool){float g=(Texture2DSample(Nz,NzSampler,U0*50*3.1/32).r-.5)*saturate(.2/max(foot,.01));n.xy+=float2(g,-g)*.22;}
bool leg=r==10||r==14,up=r==7||r==12;if(leg||up||r==8||r==13){Cl c;c.T=Nz;c.S=NzSampler;c.A=PA;c.B=PB;float e=max(.5,foot*.7);float3 Q[3]={P,P+Pu*e,P+Pv*e};float h[3];[unroll]for(int i=0;i<3;i++){float3 q=Q[i];
 if(r==7){float ax=abs(q.x),pl=exp(-pow((q.y-109)/9,2));h[i]=c.shirt(q)*.38+(q.z>0?.42*pl*smoothstep(1.5,5,length(float2(q.x+.9,q.y-111.6)))*exp(-ax/11)*c.rid(float2(atan2(q.y-111.6,q.x+.9)*1.9+3,ax*.03)):.3*pl*c.rid(float2(q.y*.25+ax*.05,q.x*.05)));}   // cloth pulls towards the closed button
  else if(up)h[i]=c.shirt(q)*.8;else if(leg){float a=abs(q.x)-11;h[i]=(q.y>66?c.shorts(q)*.9:0)+.5*exp(-pow((q.y-48)/9,2))*c.rid(float2(q.y*.20+a*.05,q.x*.06+q.z*.05))+.55*smoothstep(26,9,q.y)*c.rid(float2(q.y*.23,atan2(q.z,a)*.5+3));}
 else{float sd=q.x>0?3:9,l=U1.y+(i==1?Gu.y:i==2?Gv.y:0)*e,a=q.z*.09+abs(q.x)*.05;   // l: from the cuff up; the elbow is at 27
  h[i]=.16*c.rid(float2((abs(q.x)*.61-q.y*.79+q.z*.3)*.17,(q.y*.61+abs(q.x)*.79)*.05+sd))+.62*exp(-pow((l-27)/6.5,2))*c.rid(float2(l*.30+a*.5+sd,a*.7))+.34*exp(-pow((l-5)/4,2))*c.rid(float2(l*.34-a*.4+sd,a*.6+4))+.28*smoothstep(38,48,l)*c.rid(float2(a*1.1+sd,l*.06));}}
 float2 fs=float2(h[1]-h[0],h[2]-h[0])/e*5;n.xy-=fs/(1+.6*length(fs));}
return normalize(n);""",F3,U0=u0,U1=u1,U2=u2,Nz=nz,PA=(m.ve("PoseA",(0,0,0,.3)),"RGBA"),PB=(m.ve("PoseB",(0,0,0,0)),"RGBA"),U3=u3,N1=(m.tex('ShirtN',O+'T_Shirt_N',u0),'RGB'),K=(m.tex('KnitN',O+'T_Knit_N',ku),'RGB'),W=(m.tex('CreaseN',O+'T_Crease_N',cu),'RGB')),P.MP_NORMAL); m.done()
def check():
    for n in('M_Kit','M_Staff','M_Head','M_Limb','M_EyeP','M_Lash','M_HairCards','M_HairHelmet'):
        s=M.get_statistics(unreal.load_asset(O+n)); L('stat',n,'ps',s.num_pixel_shader_instructions,'vs',s.num_vertex_shader_instructions,'samplers',s.num_samplers,'' if s.num_pixel_shader_instructions>0 else 'DID NOT COMPILE')
only=[x[8:].split(',') for x in unreal.SystemLibrary.get_command_line().split() if x.startswith('-VFOnly=')]
for f in(kit,staff,skin,eyes,hair,check):
    if only and f.__name__ not in only[0]+['check']: continue
    try: f()
    except Exception: L('FAILED',f.__name__,traceback.format_exc().replace('\n',' | '))
L('DONE')
