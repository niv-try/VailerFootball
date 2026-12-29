# Textures and materials of the pitch and the stands: /Game/VF/Stadium. Safe to run again. -VFTex imports the downloaded pictures too.
import unreal, os, re, sys, traceback
HERE='C:/Users/liamm/Documents/Unreal Projects/VailerMatch/Tools/'
src=open(HERE+'players/materials.py',encoding='utf-8').read(); exec(src[:src.index('def kit():')])
O='/Game/VF/Stadium/'
def done(s):
    M.recompile_material(s.m); L('made',s.n,'' if E.save_loaded_asset(s.m,False) else 'FAILED TO SAVE')
Mat.done=done
def soak(cls,where):
    # where(material) -> (colour, roughness, code that says how much rain gets here from W) or None
    o0=cls.out
    def out(s,x,p,pin=''):
        k=where(s.n)
        if k and p in(P.MP_BASE_COLOR,P.MP_ROUGHNESS):
            base=p==P.MP_BASE_COLOR
            x=s.hl('float w=Wet;'+k[2]+('return c*lerp(1,%s,w);'%k[0] if base else 'return lerp(c,c*%s,w);'%k[1]),F3 if base else F1,c=(x,pin),Wet=s.once('mpcWet',lambda:s.e('CollectionParameter',collection=unreal.load_asset('/Game/VF/Stadium/MPC_VF'),parameter_name='Wet')),W=s.once('Wsoak',lambda:s.e('WorldPosition'))); pin=''
        return o0(s,x,p,pin)
    cls.out=out
BOWL='length(max(abs(W.xy)/100-float2(55.5,38.2),0))'   # metres out from the pitch side of the bowl, the same all the way round, corners too
OPEN='w*=1-smoothstep(3.6,7,'+BOWL+')*step(W.z,2700);'   # the roof keeps the rain off the seats behind the front rows
soak(Mat,lambda n:{'M_Step':(.6,.45,OPEN),'M_Wall':(.6,.5,OPEN),'M_Seat':(.8,.5,OPEN),'M_Roof':(.7,.5,'w*=step(2400,W.z);'),'M_Steel':(.85,.7,OPEN)}.get(n))
# noise comes from one small picture (noise.py); worked out per pixel it cost the pitch milliseconds
hl0=Mat.hl
def hl(m,code,*a,**k):
    code=code.replace('BOWL',BOWL);code=re.sub(r'PUD\((m3|n\.fb\(p\*\.9\)),(m4|n\.fb\(q\*2\.7\+5\))\)',r'smoothstep(.69,.755,n.fb(p*.47+40)*.6+\1*.25+\2*.15)',code);c=code.replace('n.vn(','VN(').replace('n.fb(','FB(')
    if c!=code: k['Nz']=m.once('Nz',lambda:m.tex('NoiseT',O+'T_Noise',obj=True)); c='#define VN(q) Texture2DSample(Nz,NzSampler,(q)/32.0).r\n#define FB(q) Texture2DSample(Nz,NzSampler,(q)/32.0).g\n'+c
    return hl0(m,c,*a,**k)
Mat.hl=hl
DL=HERE+'../Import/Stadium/downloads/'
CMD=unreal.SystemLibrary.get_command_line()
FILES={'T_Grass_BC':'ambientcg/Grass004/Grass004_2K-JPG_Color','T_Grass_N':'ambientcg/Grass004/Grass004_2K-JPG_NormalDX','T_Grass_AO':'ambientcg/Grass004/Grass004_2K-JPG_AmbientOcclusion',
 'T_Step_BC':'polyhaven/concrete_floor_worn_001_diff_2k','T_Step_N':'polyhaven/concrete_floor_worn_001_nor_dx_2k','T_Step_R':'polyhaven/concrete_floor_worn_001_rough_2k',
 'T_Wall_BC':'polyhaven/concrete_wall_008_diff_2k','T_Wall_N':'polyhaven/concrete_wall_008_nor_dx_2k','T_Wall_R':'polyhaven/concrete_wall_008_rough_2k',
 'T_Iron_BC':'polyhaven/corrugated_iron_03_diff_2k','T_Iron_N':'polyhaven/corrugated_iron_03_nor_dx_2k','T_Iron_R':'polyhaven/corrugated_iron_03_rough_2k','T_Worn_BC':'polyhaven/withered_grass_diff_2k','T_Noise':'../noise','T_CardShape':'../cards/shape','T_CardCloth':'../cards/cloth'}
OWN=('T_Noise','T_CardShape','T_CardCloth')
def textures():
    for n,f in FILES.items():
        if E.does_asset_exist(O+n) and '-VFTexAgain' not in CMD and not ('-VFCardsAgain' in CMD and 'Card' in n): continue
        t=unreal.AssetImportTask()
        for k,v in dict(filename=DL+f+('.png' if n in OWN else '.jpg'),destination_path=O[:-1],destination_name=n,automated=True,save=False,replace_existing=True).items(): t.set_editor_property(k,v)
        AT.import_asset_tasks([t]); a=E.load_asset(O+n); kind=n[-2:]
        a.set_editor_property('compression_settings',unreal.TextureCompressionSettings.TC_NORMALMAP if kind=='_N' else unreal.TextureCompressionSettings.TC_MASKS if kind in('_R','AO') else unreal.TextureCompressionSettings.TC_BC7 if n in OWN else unreal.TextureCompressionSettings.TC_DEFAULT)
        a.set_editor_property('srgb',kind=='BC'); a.set_editor_property('lod_group',unreal.TextureGroup.TEXTUREGROUP_WORLD); E.save_loaded_asset(a,False); L('tex',n,a.blueprint_get_size_x())
NOISE='''struct VfNoise{
 float hn(float2 p){float3 q=frac(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return frac((q.x+q.y)*q.z);}
};VfNoise n;
'''
SRGB='SP_%s'
def smp(m,name,path): return m.tex(name,path,obj=True)
def shared():
    # one small set of numbers every material reads: the game changes them in one place
    p=O+'MPC_VF'
    if not E.does_asset_exist(p):
        c=AT.create_asset('MPC_VF',O[:-1],unreal.MaterialParameterCollection,unreal.MaterialParameterCollectionFactoryNew()); a=[]
        for n in('Wet','Blades','Night'):
            x=unreal.CollectionScalarParameter(); x.set_editor_property('parameter_name',n); x.set_editor_property('default_value',0.0); a.append(x)
        c.set_editor_property('scalar_parameters',a); E.save_loaded_asset(c,False)
def mpc(m,n): return m.once('mpc'+n,lambda:m.e('CollectionParameter',collection=unreal.load_asset(O+'MPC_VF'),parameter_name=n))
def world(m): return m.once('W',lambda:m.e('WorldPosition')),m.once('C',lambda:m.e('CameraPositionWS'))
# ---- the pitch. The ground and the blades standing on it get their colour from the same lines
MARKS=open(HERE+'setup.py',encoding='utf-8').read(); MARKS=MARKS[MARKS.index("PITCH = '''")+11:]; MARKS=MARKS[:MARKS.index('}G g0;') if '}G g0;' in MARKS else MARKS.index('};G g0;')+7]
TURF=NOISE+MARKS+'''
float2 p=W.xy/100;float3 dv=C-W;float len=max(length(dv),1),dist=len/100;float2 v2=dv.xy/len;
// the photographed lawn, twice, turned against itself so that no tile shows; its own light and dark is kept, its colour mostly not
float2 q=float2(p.x*.829-p.y*.559,p.x*.559+p.y*.829);
float bi=-1.6*smoothstep(8,30,dist);float3 t1=Texture2DSampleBias(Map,MapSampler,p*.71,bi).rgb,t2=Texture2DSampleBias(Map,MapSampler,q*.313+.37,bi).rgb;
float l1=dot(t1,float3(.3,.6,.1))/.062,l2=dot(t2,float3(.3,.6,.1))/.062;float near=1-smoothstep(10,55,dist);
float det=lerp(1,lerp(l1,l2,.45),lerp(.95,.7,near));
float m1=n.fb(p*.045+3),m2=n.fb(p*.21+11),m3=n.fb(p*.9),m4=n.fb(q*2.7+5),m5=Texture2DSampleBias(Nz,NzSampler,q*7.3/32.0,bi).g;
// mown stripes: the same grass, leaning towards or away from whoever looks. From the side they are nearly gone
float st=(p.x+52.5)/5.8333;float sd=frac(st*.5)-.5;float wob=(n.fb(float2(p.y*.8,floor(st+.5)*3.7))-.5)*.5+(m5-.5)*.25;
float e=min(frac(st),1-frac(st))*5.8333+wob;float lean=sign(sd)*smoothstep(-.12,.3+fwidth(p.x)*1.5,e);
float flat=1-saturate(abs(dv.z)/len);float mow=lean*(v2.y*lerp(.5,1,flat)*(.75+.5*m2)+.08);
// rows the rollers left: long and faint, along the stripe
float row=n.fb(float2(p.x*3.1,p.y*.11+floor(st)*7.3));
float3 g=.73*lerp(Ga.rgb,Gb.rgb,saturate(.5+(m1-.5)*1.1+(m2-.5)*.7));
g*=1+mow*.19;g=lerp(g,g*float3(1.06,1.02,1.02),saturate(mow)*.8);        // the side that lies away shines paler
g*=.88+.24*m1;g*=.86+.28*m2;g*=.88+.24*m3;g*=.74+.52*m4;g*=.76+.48*m5;g*=.93+.14*row;g*=det;
g=lerp(g,g*float3(1.2,1.04,.74),saturate((m2-.5)*2.2+(m4-.5)*.8)*.45);
// worn: goal mouths, penalty spots, where the assistants run, the technical areas
float2 a=abs(p);float w=smoothstep(4.6,.3,length(float2((a.x-51.9)*1.25,p.y*.62)))*.8+smoothstep(2.6,.2,length(float2(a.x-41.5,p.y)))*.35+smoothstep(.9,.1,abs(a.y-34.9))*step(a.x,52)*.3+smoothstep(1.6,.2,length(float2(p.x,p.y)))*.18;
w+=smoothstep(.79,.9,n.fb(p*.62+21))*.42+smoothstep(.8,.86,n.fb(q*3.3+2))*.34*step(.45,m1);   // small scars from studs and slides
float wm=saturate(w*1.5-1+n.fb(p*1.6+5)*.95+(l1-1)*.18);
float3 dry=Texture2DSample(Worn,WornSampler,q*.42).rgb*float3(1.05,.98,.8);g=lerp(g,lerp(dry*.62,g,.3),wm*.75);
float inn=step(a.x,57.4)*step(a.y,38.9);float2 jo=abs(frac(p/float2(2.5,1.22))-.5)*float2(2.5,1.22);float3 rub=float3(.112,.114,.115)*(.86+.28*m3)*lerp(1,.62+.76*n.vn(p*210),near)*lerp(1,.72,near*smoothstep(.006,.001,min(1.25-jo.x,.61-jo.y)));g=lerp(rub,g,inn);
// lines: paint on leaves, so the edge frays and some green comes through
float fr=(n.vn(p*46)-.5)*.024*near;float mk=g0.marks(p+fr);float paint=mk*lerp(.93,saturate(.62+.42*l1)*(.86+.2*m3),near);
float3 col=lerp(g,float3(.70,.72,.68)*(.93+.1*m2),saturate(paint)*.94);
// rain: water between the leaves darkens them, and stands where the ground is lowest
float pud=Wet*PUD(m3,m4)*smoothstep(.34,.6,m5+.08);
col*=lerp(1,.7,Wet);col=lerp(col,col*float3(.5,.47,.5),pud);'''
# PH: how high the blades stand here, 0 to 1. DN: how wide a pixel is at this blade, in cm
BLADE=NOISE+'''float d=length(C-W)/100;float2 p=W.xy/100;float L=floor(U.x),o=frac(U.x)/.98;
float2 q=float2(p.x*.829-p.y*.559,p.x*.559+p.y*.829);
float keep=L<.5?1-smoothstep(9,16,d):L<1.5?1-smoothstep(2.6,6.6,d):1-smoothstep(1.1,2.9,d);
float px=2*d*100/(ResolvedView.ViewToClip[1][1]*ResolvedView.ViewSizeAndInvSize.y);float hw=length(S);
float wide=hw>.001?clamp(px*.62/hw,1,14):1;
float st=(p.x+52.5)/5.8333;float lean=sign(frac(st*.5)-.5)*smoothstep(0,.35,min(frac(st),1-frac(st))*5.8333);'''
# by day the sunlit stands and the bright half of the pitch throw light into the shade, which the sky's capture does not see
def turf():
    for nme,inst in(('M_Turf',0),('M_Blade',1)):
        m=Mat(nme,'TWO_SIDED_FOLIAGE' if inst else 'DEFAULT_LIT',**(dict(used_with_instanced_static_meshes=True,two_sided=True,tangent_space_normal=False) if inst else dict(tangent_space_normal=False))); W,C=world(m); Wt=mpc(m,'Wet')
        I=dict(W=W,C=C,Wet=Wt,Ga=(m.ve('GrassA',(.05,.075,.02,1)),'RGBA'),Gb=(m.ve('GrassB',(.06,.082,.022,1)),'RGBA'),Map=smp(m,'Lawn',O+'T_Grass_BC'),Worn=smp(m,'WornT',O+'T_Worn_BC'))
        if inst:
            U=m.uv(0); S=m.uv(1); N=m.e('VertexNormalWS'); V=m.e('CameraVectorWS')
            I['Night']=mpc(m,'Night')
            leaf='''float f=1-smoothstep(6,14.5,dist);float r=frac(U.x*57.3),r2=frac(U.x*191.7),r3=frac(U.x*713.1);
float3 b=g/max(det,.35)*lerp(.95,.62+.55*l1,.35);
b*=lerp(.2,1.42,pow(saturate(U.y),.75))*(.66+.86*r)*1.4;                         // dark at the root, where no light comes
b*=lerp(1,lerp(float3(.82,1.0,.9),float3(1.16,1.03,.78),r3),.8);
b=lerp(b,float3(.19,.165,.075)*lerp(.3,1,U.y),step(.965,r2)*.8);            // a dead leaf here and there
b=lerp(b,float3(.70,.72,.68)*lerp(.3,1.05,U.y),saturate(mk*1.1)*step(.16,r2));
b*=lerp(1,lerp(1.55,.86,Night),Wet);b=lerp(b,b*.55,pud);b=lerp(col,b,f);'''
            m.out(m.hl(TURF+leaf+'return b;',F3,U=U,**I),P.MP_BASE_COLOR)
            m.out(m.hl(TURF+leaf+'return b*(1-Night)*lerp(.17,.05,Wet)*float3(1.0,1.0,.92);',F3,U=U,**I),P.MP_EMISSIVE_COLOR)
            m.out(m.hl(TURF+leaf+'return b*float3(1.0,1.15,.4)*.55*f*(1-mk)*saturate(U.y*1.3);',F3,U=U,**I),P.MP_SUBSURFACE_COLOR)
            m.out(m.hl(BLADE+'''float clump=n.fb(q*2.7+5)*.5+n.fb(q*7.3)*.5;float h=(1-smoothstep(8.5,16,d))*(.74+.52*clump)*(1-.35*PUD(n.fb(p*.9),n.fb(q*2.7+5))*Wet);
if(o>keep)return float3(0,0,-W.z-4);
float y=U.y*U.y;return float3(S*(wide-1),-W.z*(1-h))+float3(0,lean*.85*y,-.12*y*abs(lean));''',F3,U=U,S=S,W=W,C=C,Wet=Wt),P.MP_WORLD_POSITION_OFFSET)
            # mostly the pitch's own normal, a good part the leaf's: neighbours catch the light differently, and it still joins the ground far off
            m.out(m.hl('float d=length(C-W)/100;float3 f=N*sign(dot(N,V));return normalize(float3(0,0,1)+f*lerp(.95,.2,smoothstep(3,13,d)));',F3,N=N,V=V,W=W,C=C),P.MP_NORMAL)
            m.out(m.hl('float d=length(C-W)/100;return lerp(lerp(lerp(.8,.85,Wet),1,smoothstep(0,.7,U.y)),1,smoothstep(6,14,d));',F1,U=U,W=W,C=C,Wet=Wt),P.MP_AMBIENT_OCCLUSION)
            m.out(m.hl('float d=length(C-W)/100;return lerp(lerp(lerp(.8,.5,U.y),.9,smoothstep(4,14,d)),lerp(.46,.8,smoothstep(3,12,d)),Wet*U.y);',F1,U=U,W=W,C=C,Wet=Wt),P.MP_ROUGHNESS)
            m.out(m.hl('float d=length(C-W)/100;return lerp(lerp(.05,.32,U.y),.1,smoothstep(4,14,d))+Wet*.05;',F1,U=U,W=W,C=C,Wet=Wt),P.MP_SPECULAR)
        else:
            under='float un=Blades*(1-smoothstep(5,14.5,dist))*inn;'
            Bl=mpc(m,'Blades')
            m.out(m.hl(TURF+under+'return col*lerp(1,.42,un);',F3,Blades=Bl,**I),P.MP_BASE_COLOR)
            I['Night']=mpc(m,'Night'); m.out(m.hl(TURF+under+'return col*lerp(1,.42,un)*(1-Night)*lerp(.17,.05,Wet)*float3(1.0,1.0,.92);',F3,Blades=Bl,**I),P.MP_EMISSIVE_COLOR); del I['Night']
            rip='''float2 rp=0;if(Wet>.01&&d<22){for(int k=0;k<3;k++){float2 g=p*(5.5+k*1.7)+k*3.7;float2 c=floor(g);float h=frac(sin(dot(c+k*17,float2(12.99,78.23)))*43758.5);float t=frac(T*1.7+h);float2 o=float2(frac(h*17.3),frac(h*91.7))*.5+.25;float2 v=frac(g)-o;float l=length(v);rp+=v/max(l,.02)*sin((l-t*.42)*48)*exp(-abs(l-t*.42)*26)*(1-t);}rp*=.35*(1-smoothstep(8,22,d));}'''
            m.out(m.hl(NOISE+'float2 p=W.xy/100;float2 q=float2(p.x*.829-p.y*.559,p.x*.559+p.y*.829);float d=length(C-W)/100;float3 t=Texture2DSample(Nm,NmSampler,p*.71).xyz;t.xy=t.xy*2-1;float3 t2=Texture2DSample(Nm,NmSampler,q*.313+.37).xyz;t2.xy=t2.xy*2-1;float k=1-smoothstep(14,70,d);float pud=Wet*PUD(n.fb(p*.9),n.fb(q*2.7+5))*smoothstep(.34,.6,n.fb(q*7.3)+.08);'+rip+'return normalize(float3((t.xy*.6+t2.xy*.35)*k*(1-pud*lerp(.8,0,smoothstep(8,30,d)))+rp*pud*.7,1));',F3,W=W,C=C,Wet=Wt,T=m.e('Time'),Nm=smp(m,'LawnN',O+'T_Grass_N')),P.MP_NORMAL)
            m.out(m.hl(TURF+'return lerp(lerp(.92,.84,Wet),lerp(.36,.72,smoothstep(8,28,dist)),pud);',F1,**I),P.MP_ROUGHNESS); m.out(m.hl(TURF+'return lerp(lerp(.12,.14,Wet),lerp(.2,.1,smoothstep(8,28,dist)),pud);',F1,**I),P.MP_SPECULAR)
            m.out(m.hl('float d=length(C-W)/100;return lerp(1,.8,Blades*(1-smoothstep(5,14.5,d)));',F1,W=W,C=C,Blades=Bl),P.MP_AMBIENT_OCCLUSION)
        m.done()
# ---- rain. A box of drops that falls and wraps around the camera; every corner sits at its drop and is drawn out here
LIGHT='''struct Fl{float3 at(float3 P,float3 v,float N){
 if(N<.5)return float3(.60,.64,.68);
 float3 s=float3(.20,.21,.23);for(int i=0;i<4;i++){float3 f=float3(i<2?8850:-8850,i%2?6800:-6800,5200);float3 l=f-P;float k=dot(l,l);l/=sqrt(k);float c=saturate(dot(v,l));s+=float3(1,.99,.965)*(i%2?.62:1)*(.22+1.5*pow(c,24)+.45*pow(c,5))*saturate(9.0e7/k);}return s;}};Fl fl;
'''
def rain():
    fl=LIGHT
    roof='bool roof=P.z<2790&&length(max(abs(P.xy)/100-float2(55.5,38.2),0))>4.9;'
    def vi(m,x): v=m.e('VertexInterpolator'); assert M.connect_material_expressions(x,'',v,''); return v
    core='''float S=R.y*100;float3 s0=W-float3(U.x,0,U.y);float3 vel=float3(150,60,-880)*(.85+.3*R.x);
float3 fw=ResolvedView.ViewForward;float3 ct=C+fw*S*.42;if(S>5000)ct.z=min(ct.z,3200);
float3 P=ct+(frac((s0+vel*T-ct)/S)-.5)*S;float3 ax=normalize(vel);float3 dc=P-C;float d=length(dc);
'''+roof+'''float px=2*d/(ResolvedView.ViewToClip[1][1]*ResolvedView.ViewSizeAndInvSize.y);float len=(S>5000?62:26)*(.7+.6*frac(R.x*7.7));
float hw0=.05+.05*frac(R.x*13.1),hw=max(hw0,px*.6);'''
    for n in('M_Rain','M_Splash'):
        m=Mat(n,'UNLIT','TRANSLUCENT',two_sided=True,enable_responsive_aa=True); W=m.e('WorldPosition',world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS); C=m.e('CameraPositionWS')
        I=dict(W=W,C=C,U=m.uv(0),R=m.uv(1),T=m.e('Time')); Ni=mpc(m,'Night')
        if n=='M_Rain':
            m.out(m.hl(fl+core+'if(roof||P.z<0)return C-W-fw*500;float3 sd=normalize(cross(ax,dc/max(d,1)));return P+ax*(U.y-.5)*len+sd*U.x*hw-W;',F3,**I),P.MP_WORLD_POSITION_OFFSET)
            l=vi(m,m.hl(fl+core+'float3 e=ct-P;float ed=1-smoothstep(.38*S,.5*S,max(abs(e.x),max(abs(e.y),abs(e.z))));float a=(S>5000?.75:.6)*pow(hw0/hw,.36)*smoothstep(35,130,d)*ed*(S>5000?smoothstep(500,900,d):1);return float4(fl.at(P,dc/max(d,1),N),a);',unreal.CustomMaterialOutputType.CMOT_FLOAT4,N=Ni,**I))
            m.out(m.hl('return A.rgb*G;',F3,A=l,G=m.sc('Bright',1)),P.MP_EMISSIVE_COLOR); uv=m.uv(0)
            m.out(m.hl('float x=1-U.x*U.x;float y=smoothstep(0,.35,U.y)*(1-smoothstep(.75,1,U.y));return A.a*x*y;',F1,A=l,U=uv),P.MP_OPACITY)
        else:
            sp='''float S=R.y*100;float3 s0=W-float3(U.x,0,U.y);float per=.42;float t=T/per+R.x*7.3;float c=floor(t),a=frac(t);
float2 h=frac(sin(float2(c*1.7+R.x*311.7,c*2.3+R.x*183.3))*43758.5);float2 ct=C.xy+normalize(ResolvedView.ViewForward.xy+.0001)*S*.42;
float2 q=ct+(frac((s0.xy+h*S-ct)/S)-.5)*S;float3 P=float3(q,1.4);'''+roof+'float3 dc=P-C;float d=length(dc);'
            m.out(m.hl(sp+'if(roof)return C-W-ResolvedView.ViewForward*500;float sz=(1.6+3.2*R.x)*(.45+.75*sqrt(a));return P+float3(ResolvedView.ViewRight.xy,0)*U.x*sz+float3(0,0,1)*U.y*sz*1.5-W;',F3,**I),P.MP_WORLD_POSITION_OFFSET)
            l=vi(m,m.hl(fl+sp+'return float4(fl.at(P,dc/max(d,1),N)*1.3,smoothstep(40,90,d)*(1-smoothstep(900,1700,d))*(1-a*a)*.6);',unreal.CustomMaterialOutputType.CMOT_FLOAT4,N=Ni,**I)); ag=vi(m,m.hl('return float2(frac(T/.42+R.x*7.3),R.x);',F2,T=I['T'],R=I['R']))
            m.out(m.hl('return A.rgb*G;',F3,A=l,G=m.sc('Bright',1)),P.MP_EMISSIVE_COLOR)
            # a crown: a few beads thrown up and out from one spot
            m.out(m.hl('''float s=0;for(int i=0;i<7;i++){float r=frac(sin((i+1)*12.9+G.y*78.2)*43758.5),r2=frac(r*71.3);float vx=(i-3)/3.*.6+(r-.5)*.35;float t=G.x;float2 c=float2(vx*t,(1.3+1.1*r2)*t-(1.5+1.1*r2)*t*t+.06);float2 q=(U-c)*float2(1,1.5);s=max(s,exp(-dot(q,q)*lerp(500,190,r)));}
float2 e=float2(U.x/(.15+.75*G.x),(U.y-.07)/.07);float l=length(e);s=max(s,.4*exp(-(l-.8)*(l-.8)*14)*(1-G.x));return saturate(s)*A.a;''',F1,A=l,G=ag,U=m.uv(0)),P.MP_OPACITY)
        m.done()
    # a low grey sky with a little shape in it, brighter overhead
    m=Mat('M_Overcast','UNLIT',is_sky=True,two_sided=True); W,C=world(m)
    m.out(m.hl(NOISE+'''float3 d=normalize(W-C);float y=max(d.z,0);
if(View.RenderingReflectionCaptureMask>0)return N>.5?lerp(float3(.12,.15,.10),float3(.17,.18,.20),smoothstep(-.2,.2,d.z)):lerp(float3(.20,.24,.18),float3(.62,.66,.70),smoothstep(-.25,.35,d.z));
float2 p=d.xy/(y+.22)*1.3+T*.004;float a=n.fb(p*2.1+7),b=n.fb(p*5.3+a*2);float k=saturate((a-.5)*1.5+(b-.5)*.7+.5);
float3 day=lerp(float3(.33,.36,.39),float3(.62,.65,.68),k)*lerp(.95,1.12,y);day=lerp(float3(.52,.55,.58),day,smoothstep(0,.3,y));
float3 nt=lerp(float3(.010,.0115,.015),float3(.030,.032,.037),k);nt=lerp(float3(.040,.043,.050),nt,smoothstep(0,.35,y));return N>.5?nt:day;''',F3,W=W,C=C,N=mpc(m,'Night'),T=m.e('Time')),P.MP_EMISSIVE_COLOR); m.done()
# ---- stand. Everything is mapped by its place in the world. Sky: how much open sky a place under the roof sees, for the soft light
SKY='float SKYF(float3 W,float4 R){float z=abs(W.y)/100,y=W.z/100;float up=saturate((z-R.x)/max(R.y-R.x,1));float s=lerp(1,R.z,pow(up,.7));return s;}'
def sky(m): return (m.ve('Roof',(42,72,.42,0)),'RGBA')
def concrete():
    for nme,t,sc in(('M_Step','Step',.42),('M_Wall','Wall',.31)):
        m=Mat(nme,tangent_space_normal=False,two_sided=False); W,C=world(m); N=m.e('VertexNormalWS'); I=dict(W=W,N=N,C=C,Bc=smp(m,'Bc',O+'T_%s_BC'%t),Nm=smp(m,'Nm',O+'T_%s_N'%t),Rg=smp(m,'Rg',O+'T_%s_R'%t))
        uv=NOISE+'float2 u=abs(N.z)>.6?W.xy:abs(N.y)>abs(N.x)?W.xz*float2(1,-1):W.yz*float2(1,-1);u*=%s/100;float3 w=W/100;'%sc
        m.out(m.hl(uv+'''float3 c=Texture2DSample(Bc,BcSampler,u).rgb;float g=dot(c,float3(.3,.6,.1));c=lerp(c,g*float3(1,.985,.95),.6)*T.rgb;
float big=n.fb(w.xy*.31+w.z*.7),fine=n.fb(float2(w.x,w.y+w.z)*2.3);c*=.72+.5*big;c*=.86+.26*fine;
if(abs(N.z)<.6){float run=n.vn(float2((w.x+w.y)*3.1,w.z*.22));c*=lerp(1,.6,smoothstep(.55,.9,run)*.8);}           // rain marks down the walls
else{float dirt=smoothstep(.56,.8,n.fb(w.xy*1.3+9));c*=lerp(1,.62,dirt);}
return c;''',F3,T=(m.ve('Tint',(1,1,1,1)),'RGB'),**I),P.MP_BASE_COLOR)
        m.out(m.hl(uv+'float3 t=Texture2DSample(Nm,NmSampler,u).xyz;t.xy=(t.xy*2-1)*(1-smoothstep(12,45,length(C-W)/100))*.9;float3 a=abs(N.z)>.6?float3(1,0,0):abs(N.y)>abs(N.x)?float3(1,0,0):float3(0,1,0);float3 b=abs(N.z)>.6?float3(0,1,0):float3(0,0,-1);return normalize(N+a*t.x+b*t.y);',F3,**I),P.MP_NORMAL)
        m.out(m.hl(uv+'return lerp(.6,.95,Texture2DSample(Rg,RgSampler,u).r);',F1,**I),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.3),P.MP_SPECULAR)
        m.out(m.hl('float z=BOWL;float up=saturate((z-R.x)/max(R.y-R.x,1));return lerp(1,R.z,pow(up,.7))*A;',F1,W=W,R=sky(m),A=m.sc('Ao',1)),P.MP_AMBIENT_OCCLUSION); m.done()
    m=Mat('M_Roof',tangent_space_normal=False,two_sided=False); W,C=world(m); N=m.e('VertexNormalWS'); I=dict(W=W,N=N,C=C,Bc=smp(m,'Bc',O+'T_Iron_BC'),Nm=smp(m,'Nm',O+'T_Iron_N'))
    # ribs run from the pitch outwards on the roof and upwards on a wall; on the corners the two directions meet in a mitre
    uv=NOISE+'float2 o=abs(W.xy)/100-float2(55.5,38.2);bool turn=abs(N.z)>.6?o.x>o.y:abs(N.x)>abs(N.y);float2 u=abs(N.z)>.6?(turn?W.yx:W.xy):turn?W.yz:W.xz;float along=u.x/100,down=u.y/100;u*=.42/100;'
    m.out(m.hl(uv+"""float3 c=Texture2DSample(Bc,BcSampler,u).rgb;float g=dot(c,float3(.3,.6,.1))/.17;float d=length(C-W)/100;float far=smoothstep(15,60,d);
c=lerp(g,1,far*.75)*T.rgb;c*=.74+.52*n.fb(float2(along,down)*.4);c*=.84+.32*n.fb(float2(along*3.1,down*.13)+7);   // stains run the way water does
float w=clamp(fwidth(along)/1.1,.004,.2);float jo=1-smoothstep(.006,.006+w,abs(frac(along/1.1)-.5));float ji=1-smoothstep(.004,.004+w*.4,abs(frac(down/6.2)-.5));c*=1-.4*max(jo,ji)*(1-smoothstep(.05,.2,w));return c;""",F3,T=(m.ve('Tint',(.2,.215,.23,1)),'RGB'),**I),P.MP_BASE_COLOR)
    m.out(m.hl(uv+'float3 t=Texture2DSample(Nm,NmSampler,u).xyz;t.xy=(t.xy*2-1)*(1-smoothstep(15,60,length(C-W)/100));float3 a=turn?float3(0,1,0):float3(1,0,0);float3 b=abs(N.z)>.6?(turn?float3(1,0,0):float3(0,1,0)):float3(0,0,1);return normalize(N+a*t.x+b*t.y);',F3,**I),P.MP_NORMAL)
    m.out(m.hl('float z=BOWL;float up=saturate((z-R.x)/max(R.y-R.x,1));return N.z>.5?1:lerp(1,R.z,pow(up,.7))*A;',F1,W=W,N=N,R=sky(m),A=m.sc('Ao',1)),P.MP_AMBIENT_OCCLUSION)
    m.out(m.hl('float d=dot(Texture2DSample(Bc,BcSampler,W.xy*.0042).rgb,.33)/.17;float2 q=max(abs(W.xy)/100-float2(55.5,38.2),0);return N.z>.5?0:E.rgb*T.rgb*lerp(.6,1.2,saturate(d*.7))*lerp(1.25,.8,saturate(length(q)/34));',F3,E=(m.ve('Emis',(0,0,0,0)),'RGB'),T=(m.ve('Tint',(.2,.215,.23,1)),'RGB'),**{k:I[k] for k in('W','N','Bc')}),P.MP_EMISSIVE_COLOR)
    m.out(m.e('Constant',r=.58),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.3),P.MP_METALLIC); m.done()
def metal():
    # brushed and galvanised steel; Color may be paint, then Metal is low
    m=Mat('M_Steel',tangent_space_normal=False); W,C=world(m)
    m.out(m.hl(NOISE+'float3 w=W/100;float b=n.vn(float2((w.x+w.y)*3,w.z*160))*.5+n.vn(float2((w.x+w.y)*140,w.z*5))*.5;float k=1-smoothstep(3,14,length(C-W)/100);return T.rgb*(.8+.35*n.fb(w.xz*1.7+w.y))*lerp(1,.84+.32*b,k);',F3,W=W,C=C,T=(m.ve('Color',(.5,.52,.54,1)),'RGB')),P.MP_BASE_COLOR)
    m.out(m.sc('Rough',.42),P.MP_ROUGHNESS); m.out(m.sc('Metal',.75),P.MP_METALLIC); m.out(m.ve('Emis',(0,0,0,0)),P.MP_EMISSIVE_COLOR); m.done()
    m=Mat('M_Pane','DEFAULT_LIT','TRANSLUCENT',two_sided=True,translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING); N=m.e('PixelNormalWS'); V=m.e('CameraVectorWS')
    m.out(m.e('Constant3Vector',constant=unreal.LinearColor(.02,.035,.035,1)),P.MP_BASE_COLOR); m.out(m.e('Constant',r=.14),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.22),P.MP_SPECULAR)
    m.out(m.hl('float f=pow(1-saturate(abs(dot(N,V))),4);return lerp(.13,.6,f);',F1,N=N,V=V),P.MP_OPACITY); m.done()
    # boxes behind glass between the tiers: every window its own room. Lit = how bright the rooms are
    m=Mat('M_Rooms',tangent_space_normal=False); W,C=world(m)
    room=NOISE+'''float3 w=float3(U.x,0,W.z/100);float cell=floor(w.x/3.0);float r=n.hn(float2(cell,3)),r2=n.hn(float2(cell,8));float3 v0=normalize(W-C);float3 v=float3(dot(v0.xy,float2(-N.y,N.x)),dot(v0.xy,-N.xy),v0.z);float dep=2.6;
float2 q=float2(frac(w.x/3.0)*3.0,w.z-Y);float2 h=q+v.xz/max(abs(v.y),.15)*dep;           // look through the pane to the back wall of the room
float side=step(0,h.x)*step(h.x,3)*step(0,h.y)*step(h.y,1.9);float2 b=clamp(h,0,float2(3,1.9));
float3 wall=lerp(float3(.62,.5,.36),float3(.42,.47,.52),step(.6,r2))*(.45+.55*smoothstep(1.9,.5,b.y));wall*=lerp(.5,1,side);float sb=step(b.y,.72)*step(.25,b.x)*step(b.x,2.5);wall*=lerp(1,.45,sb);float pic=step(abs(b.x-1.5),.42)*step(abs(b.y-1.2),.24)*step(.55,r);wall=lerp(wall,float3(.1,.16,.2)*(1+r2),pic);
float lamp=smoothstep(.34,.1,length((b-float2(.8+r,1.62))*float2(1,2.2)))+smoothstep(.34,.1,length((b-float2(2.1,1.62))*float2(1,2.2)));
float ppl=0;for(int i=0;i<3;i++){float x=n.hn(float2(cell,20+i))*3,ht=.95+.35*n.hn(float2(cell,30+i));float2 f=q+v.xz/max(abs(v.y),.15)*(.5+i*.5);float sh=.2*saturate((ht-.17-f.y)*7+.2);float bd=smoothstep(sh+.06,sh-.04,abs(f.x-x))*step(f.y,ht-.13),hd=smoothstep(.12,.05,length((f-float2(x,ht-.05))*float2(1.15,.85)));ppl=max(ppl,max(bd,hd)*step(.45,n.hn(float2(cell,40+i)))*.75);}
float on=step(.18,r);'''
    m.out(m.e('Constant3Vector',constant=unreal.LinearColor(.02,.024,.028,1)),P.MP_BASE_COLOR); m.out(m.hl(room+'return (wall*lerp(.12,1,on)+lamp*on*1.6)*lerp(1,.12,ppl)*Lit;',F3,W=W,C=C,U=m.uv(0),N=m.e('VertexNormalWS'),Y=m.sc('Y',9.07),Lit=m.sc('Lit',.35)),P.MP_EMISSIVE_COLOR); m.out(m.e('Constant',r=.07),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.6),P.MP_SPECULAR); m.done()
def band():
    # the ribbon of light at the upper tier and along the roof's edge: LED cabinets a metre wide in the club's colour, dots up close, a slow slanted sweep
    m=Mat('M_Band',tangent_space_normal=False); W,C=world(m); I=dict(U=m.uv(0),W=W,C=C)
    m.out(m.hl('float j=abs(frac(U.x/.96)-.5);return lerp(float3(.012,.013,.015),float3(.05,.052,.055),step(.494,j));',F3,**I),P.MP_BASE_COLOR)
    m.out(m.hl("""float d=length(C-W)/100;float e=.5-abs(U.y-.5);float on=smoothstep(.05,.1+fwidth(U.y),e);
float w=clamp(fwidth(U.x)/.96,.003,.4);float j=1-smoothstep(.004,.004+w,.5-abs(frac(U.x/.96)-.5));on*=1-.7*j*(1-smoothstep(.06,.3,w));
float2 q=float2(U.x,W.z/100)/.016;float2 g=frac(q)-.5;float dots=smoothstep(.42,.2,length(g))*2.6;on*=lerp(dots,1,smoothstep(2,7,d));
float cab=frac(sin(floor(U.x/.96)*12.99)*43758.5);
float s=frac(U.x/26+U.y*.018-T*.03);float sweep=smoothstep(0,.05,s)*(1-smoothstep(.12,.5,s));
float3 c=Col.rgb*(.62+.5*sweep)*(.95+.1*cab);float thin=smoothstep(.015,.02,s)*(1-smoothstep(.03,.035,s));c=lerp(c,float3(.75,.77,.8),thin*.55);
return c*on*Lit;""",F3,T=m.e('Time'),Col=(m.ve('Color',(.6,.01,.015,1)),'RGB'),Lit=m.sc('Lit',1),**I),P.MP_EMISSIVE_COLOR)
    m.out(m.e('Constant',r=.35),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.4),P.MP_SPECULAR); m.done()
def poly():
    # the strip in the back wall that lets daylight through: fluted sheets in frames, each a little different, dirtier towards the bottom
    m=Mat('M_Poly',tangent_space_normal=False); W,C=world(m); I=dict(U=m.uv(0),W=W,C=C)
    k=NOISE+"""float d=length(C-W)/100;float s=floor(U.x/2);float r=n.hn(float2(s,5));float fl=.5+.5*sin(U.x*62.8);fl=lerp(fl,.5,saturate(fwidth(U.x)*22));
float k=(.72+.4*r)*(.82+.36*fl)*(.6+.8*n.fb(float2(U.x*.55,W.z*.004)))*lerp(.62,1.06,smoothstep(0,.55,U.y));float run=n.vn(float2(U.x*5.3,W.z*.004+r*9));k*=lerp(1,.72,smoothstep(.55,.9,run));k*=1-.55*(1-smoothstep(.006,.012+fwidth(U.y),abs(U.y-.5)));"""
    m.out(m.hl(k+'return T.rgb*k;',F3,T=(m.ve('Color',(.3,.33,.35,1)),'RGB'),**I),P.MP_BASE_COLOR); m.out(m.hl(k+'return E.rgb*k;',F3,E=(m.ve('Emis',(0,0,0,0)),'RGB'),**I),P.MP_EMISSIVE_COLOR); m.out(m.sc('Rough',.45),P.MP_ROUGHNESS); m.done()
def flag():
    # cloth held at the pole side: waves run out along it, the folds take the light, some of it comes through
    m=Mat('M_Flag','TWO_SIDED_FOLIAGE',used_with_instanced_static_meshes=True,two_sided=True,tangent_space_normal=False); d=[m.e('PerInstanceCustomData',data_index=i) for i in range(5)]; U=m.uv(0); V=m.e('CameraVectorWS')
    I=dict(U=U,T=m.sc('CrowdT'),E=(m.ve('CrowdE',(.2,.2,0,0)),'RGBA'),Ph=d[4]); wave="""float k=U.x,ex=max(E.x,E.y),f=Ph*30,w=4.2+ex*2.5;float a=T*w-k*5.6+f+U.y*.7,b=T*w*1.7-k*11.3+f*2.1-U.y*1.3;
float amp=.17+.08*ex;"""
    def vec(x,out,p):
        t=m.e('Transform',transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); assert M.connect_material_expressions(x,'',t,''); return t
    m.out(vec(m.hl(wave+'float y=k*(sin(a)*amp+sin(b)*amp*.3);return float3(-k*k*.16*(1+.4*sin(T*1.3+f)),y,-k*.20*(1+.6*sin(T*.9+f))+k*sin(a*.5)*.05)*100;',F3,**I),0,0),P.MP_WORLD_POSITION_OFFSET)
    # slope along the flag; the mesh has eight pieces only, so the light works it out per pixel, with finer creases of its own
    n=vec(m.hl(NOISE+wave+'float s=((sin(a)*amp+sin(b)*amp*.3)+k*(-5.6*cos(a)*amp-11.3*cos(b)*amp*.3))/1.9;s+=(n.fb(float2(k*5+f,U.y*3+k*2))-.5)*1.1;float q=(n.fb(float2(k*3+f+9,U.y*6))-.5)*.7;return float3(-s,1,-q);',F3,**I),0,0)
    m.out(m.hl('float3 n=normalize(N);return n*(dot(n,V)<0?-1:1);',F3,N=n,V=V),P.MP_NORMAL)
    t=m.tex('Map',WHITE,U); c=m.hl(NOISE+'float3 c=T.rgb*min(float3(R,G,B),.72);float h=smoothstep(0,.02,U.y)*smoothstep(0,.02,1-U.y)*smoothstep(0,.012,1-U.x);return c*(.8+.3*n.fb(float2(U.x*7+Ph*50,U.y*5)))*lerp(.6,1,h);',F3,T=(t,'RGB'),R=d[0],G=d[1],B=d[2],U=U,Ph=d[4])
    m.out(c,P.MP_BASE_COLOR); m.out(m.hl('return c*.45;',F3,c=c),P.MP_SUBSURFACE_COLOR); m.out(m.e('Constant',r=.82),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.2),P.MP_SPECULAR); m.done()
def ball():
    # a match ball without a brand: 12 five-sided and 20 six-sided panels, welded seams, pressed grain, blades of colour along the seams between the big panels
    m=Mat('M_Ball',tangent_space_normal=False); L=m.e('LocalPosition'); Wt=mpc(m,'Wet'); W,C=world(m)
    head=NOISE+"""float3 d=normalize(L);float3 a=abs(d);float3 sg=float3(d.x<0?-1:1,d.y<0?-1:1,d.z<0?-1:1);const float G=1.618034;
float3 pc[3]={float3(0,1,G)/1.902113,float3(1,G,0)/1.902113,float3(G,0,1)/1.902113};
float3 hc[7]={float3(1,1,1)/1.7320508,float3(1/G,0,G)/1.7320508,float3(G,1/G,0)/1.7320508,float3(0,G,1/G)/1.7320508,float3(-1/G,0,G)/1.7320508,float3(G,-1/G,0)/1.7320508,float3(0,G,-1/G)/1.7320508};
float s1=-9,s2=-9;float3 n1=0,n2=0;float pent=0;
for(int i=0;i<3;i++){float s=dot(a,pc[i])/2.32744;if(s>s1){s2=s1;n2=n1;s1=s;n1=pc[i]/2.32744;pent=1;}else if(s>s2){s2=s;n2=pc[i]/2.32744;}}
for(int j=0;j<7;j++){float s=dot(a,hc[j])/2.26728;if(s>s1){s2=s1;n2=n1;s1=s;n1=hc[j]/2.26728;pent=0;}else if(s>s2){s2=s;n2=hc[j]/2.26728;}}
float3 gd=n1-n2;gd-=a*dot(gd,a);float gl=max(length(gd),.02);float x=(s1-s2)/gl*11;gd=gd/gl*sg;                        // x: cm to the nearest seam, gd: away from it
float px=max(length(fwidth(L)),.002);
"""
    m.out(m.hl(head+"""float b1=-9,b2=-9;float3 c1=0,c2=0;float3 pv[12];int k=0;for(int i=0;i<3;i++)for(int q=0;q<4;q++){float u=q&1?-1:1,v=q&2?-1:1;float3 p=pc[i];p=i==0?float3(0,p.y*u,p.z*v):i==1?float3(p.x*u,p.y*v,0):float3(p.x*u,0,p.z*v);float s=dot(d,p);if(s>b1){b2=b1;c2=c1;b1=s;c1=p;}else if(s>b2){b2=s;c2=p;}}
float3 mid=normalize(c1+c2),nr=normalize(cross(c1,c2));if(nr.z+nr.x*.37+nr.y*.11<0)nr=-nr;float lat=dot(d,nr)*11,t=saturate((acos(saturate(b2))-.553)/.55);                 // t: 0 half way between two small panels, 1 at one of them
t=abs(acos(clamp(dot(d,mid),-1,1)));float al=sqrt(max(t*t-pow(lat/11,2),0))*11;                                                                            // al: cm along the seam from its middle
float ta=saturate(al/5.7);float wd=1.6*(1-ta*ta)*(1-.35*ta);float aa=px*.8;
float3 c=float3(.76,.765,.76);
float navy=1-smoothstep(wd-aa,wd+aa,abs(lat)+.0);c=lerp(c,float3(.012,.022,.075),navy);
float acc=smoothstep(wd+.16-aa,wd+.16+aa,lat)*(1-smoothstep(wd+.16+.42*(1-pow(saturate(al/4.4),2))-aa,wd+.16+.42*(1-pow(saturate(al/4.4),2))+aa,lat))*step(al,4.4);c=lerp(c,float3(.72,.10,.015),acc);
float seam=1-smoothstep(.05,.09+aa,x);c*=1-.55*seam*saturate(.12/aa);
float2 e=a.z>a.x&&a.z>a.y?d.xy:a.y>a.x?d.xz:d.yz;float dirt=smoothstep(.52,.8,n.fb(e*7+3)*.6+n.fb(e*23)*.4);c*=lerp(1,float3(.80,.78,.66),dirt*lerp(.55,.8,Wet));
float sm=smoothstep(.63,.72,n.fb(e*float2(9,3)+17));c=lerp(c,float3(.16,.2,.07),sm*lerp(.05,.10,Wet));                                                         // rubbed grass
return c*(.93+.1*n.fb(e*60));""",F3,L=L,Wet=Wt),P.MP_BASE_COLOR)
    nl=m.hl(head+"""float w=.085;float3 nn=d-gd*2.0*(x/w)*exp(-x*x/(w*w))*.62*saturate(.1/px)-gd*exp(-x/.5)*.10;
float3 k=L*26;float fd=saturate(1.4-px*26*.55);float3 g=float3(cos(k.x)*cos(k.y)-sin(k.z)*sin(k.x),cos(k.y)*cos(k.z)-sin(k.x)*sin(k.y),cos(k.z)*cos(k.x)-sin(k.y)*sin(k.z));nn+=g*.075*fd;
if(Wet>.01){float2 e=(a.z>a.x&&a.z>a.y?L.xy:a.y>a.x?L.xz:L.yz)*2.6;float2 f=floor(e);float r=frac(sin(dot(f,float2(12.99,78.23)))*43758.5),r2=frac(r*37.7);float2 o=frac(e)-.5-float2(r-.5,r2-.5)*.5;float R=.12+.2*r2;float l=length(o)/R;if(l<1&&r>.45){float3 tx=a.z>a.x&&a.z>a.y?float3(o,0):a.y>a.x?float3(o.x,0,o.y):float3(0,o);nn+=tx/R*.55*Wet*saturate(1.2-px*3);}}
return normalize(nn);""",F3,L=L,Wet=Wt)
    t=m.e('Transform',transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); assert M.connect_material_expressions(nl,'',t,''); m.out(t,P.MP_NORMAL)
    m.out(m.hl(head+'float2 e=a.z>a.x&&a.z>a.y?d.xy:a.y>a.x?d.xz:d.yz;float r=.44+.14*n.fb(e*11)+.1*(1-smoothstep(0,.2,x));return lerp(r,r*.55,Wet);',F1,L=L,Wet=Wt),P.MP_ROUGHNESS)
    m.out(m.hl(head+'return lerp(.35,1,smoothstep(.0,.13+px,x));',F1,L=L),P.MP_AMBIENT_OCCLUSION); m.out(m.e('Constant',r=.42),P.MP_SPECULAR); m.done()
def seat():
    m=Mat('M_Seat',used_with_instanced_static_meshes=True,two_sided=False); W,C=world(m); r=m.e('PerInstanceCustomData',data_index=0); U=m.uv(0)
    m.out(m.hl(NOISE+'float3 w=W/100;float g=dot(T.rgb,float3(.3,.6,.1));float3 c=lerp(T.rgb,g+.05,.08+.3*R*R)*(.72+.42*frac(R*7.3));c*=.85+.25*n.fb(w.xy*9);return c*lerp(.45,1,saturate(U.y*1.6));',F3,W=W,R=r,U=U,T=(m.ve('Color',(.42,.012,.02,1)),'RGB')),P.MP_BASE_COLOR)
    m.out(m.hl('return .38+.2*frac(R*3.7);',F1,R=r),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.45),P.MP_SPECULAR)
    m.out(m.hl('float z=BOWL;float up=saturate((z-R.x)/max(R.y-R.x,1));return lerp(1,R.z,pow(up,.7))*lerp(.35,1,saturate(U.y*1.4));',F1,W=W,R=sky(m),U=U),P.MP_AMBIENT_OCCLUSION); m.done()
def fan():
    for far in(0,1): fan1(far)
def fan1(far):
    # far: colour and shade are worked out per point, no pictures, no backs; that is most of what thousands of small people cost
    # Instance data as the cards had it: rgb shirt, 3 away fan, 4 random. UV1 and UV2.x: the way to the other pose in metres. UV2.y region:
    # 0 trousers, 1 top, 2 shoes, 3 hands, 4 head, 5 hair, 6 scarf. Vertex colour: r shade, g hand that claps when sitting, b when up
    m=Mat('M_FanFar' if far else 'M_Fan',used_with_instanced_static_meshes=True,two_sided=not far); d=[m.e('PerInstanceCustomData',data_index=i) for i in range(5)]
    vc=m.e('VertexColor'); U0,U1,U2=m.uv(0),m.uv(1),m.uv(2); T=m.sc('CrowdT'); Ev=(m.ve('CrowdE',(.2,.2,0,0)),'RGBA'); Bt=(m.ve('CrowdB',(0,0,0,0)),'RGBA'); lp=m.e('LocalPosition')
    off=m.hl('''float ch=lerp(E.z,E.w,A),bt=lerp(Bt.x,Bt.y,A),ex=max(lerp(E.x,E.y,A),ch*.55);
float s=T*.35+Ph*3,k0=step(1.12-ex*1.12,frac(Ph*7.31+floor(s)*.37)),k1=step(1.12-ex*1.12,frac(Ph*7.31+(floor(s)+1)*.37));
float up=lerp(k0,k1,smoothstep(.86,1,frac(s)));float3 D=float3(U1.x,U1.y,U2.x)*100*up;
float clap=sin(T*(9+Ph*3)+Ph*40);float hand=V.g*(1-up)*step(frac(Ph*5.7+floor(T*.13+Ph*5)*.31),.55)+V.b*up;D.x+=-sign(L.x+D.x)*(clap*.5+.5)*hand*9;
float hgt=saturate((L.z+D.z)/120);D.x+=sin(T*(.7+Ph)+Ph*9)*2.2*hgt+ch*up*sin(bt*1.5708+Ph*.4)*9*hgt;D.y+=sin(T*(.5+Ph*.6)+Ph*17)*1.6*hgt;
D.z+=up*max(0,sin(T*(5+Ph*4)+Ph*40))*ex*20+up*ch*abs(sin(bt*3.14159+Ph*.5))*14;return D;''',F3,T=T,E=Ev,Bt=Bt,A=d[3],Ph=d[4],U1=U1,U2=U2,V=(vc,''),L=lp)
    tr=m.e('Transform',transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); assert M.connect_material_expressions(off,'',tr,''); m.out(tr,P.MP_WORLD_POSITION_OFFSET)
    def vi(x): v=m.e('VertexInterpolator'); assert M.connect_material_expressions(x,'',v,''); return v
    shirt=(vi if not far else lambda x:x)(m.hl('return float3(R,G,B);',F3,R=d[0],G=d[1],B=d[2])); ph=(vi if not far else lambda x:x)(m.hl('return float2(P,A);',F2,P=d[4],A=d[3]))
    I=dict(Skin=(m.ve('Skin',(.4,.2,.12,1)),'RGB'),Hair=(m.ve('Hair',(.02,.013,.009,1)),'RGB')); code='''int r=(int)round(U2.y);float a=frac(Q.x*13.7),b=frac(Q.x*31.3),h=frac(Q.x*57.9);float3 c;
if(r==0)c=a<.42?float3(.035,.05,.095):a<.7?float3(.018,.019,.023):a<.85?float3(.12,.1,.075):float3(.09,.095,.1);
else if(r==1){float gr=dot(S,float3(.3,.6,.1));c=lerp(S,gr,.22+.25*h)*(.52+.36*a);float hoop=step(.5,frac(P.z*.09));c*=lerp(1,.62,hoop*step(.86,b));float j=frac(Q.x*83.1);if(j<.33)c=(j<.08?float3(.02,.024,.034):j<.15?float3(.055,.057,.062):j<.2?float3(.028,.035,.024):j<.25?float3(.15,.12,.085):float3(.03,.045,.085))*(.8+.5*a);}
else if(r==2)c=b<.5?float3(.5,.5,.5):float3(.03,.03,.03);
else if(r==3)c=Skin.rgb*(.86+.28*a);else if(r==4)c=F*(.86+.28*a);
else if(r==5)c=Hair.rgb*(h<.55?1:h<.8?2.2:h<.93?float3(5,3.6,2.2):float3(8,8,8));
else if(r==7)c=float3(.075,.055,.048);
else c=lerp(Q.y>.5?float3(.11,.3,.55):float3(.5,.006,.012),.62,step(.5,frac(P.x*.055)));
return min(c,.5)*NOI;'''
    W,_=world(m)
    if far:
        c=vi(m.hl(code.replace('NOI','1').replace('*F*','*Skin.rgb*').replace('c=F*','c=Skin.rgb*'),F3,U0=U0,U2=U2,Q=ph,S=shirt,P=lp,**I)); m.out(c,P.MP_BASE_COLOR)
        m.out(vi(m.hl('float z=BOWL;float up=saturate((z-R.x)/max(R.y-R.x,1));return lerp(1,R.z,pow(up,.7))*V.r;',F1,W=W,R=sky(m),V=(vc,''))),P.MP_AMBIENT_OCCLUSION)
        m.out(m.e('Constant',r=.85),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.2),P.MP_SPECULAR); m.done(); return
    face=m.tex('Face','/Game/VF/Players/T_Head_P_BC',U0); m.out(m.hl(NOISE+code.replace('NOI','(.94+.12*n.vn(P.xz*.6))'),F3,U0=U0,U2=U2,Q=ph,S=shirt,P=lp,F=(face,'RGB'),**I),P.MP_BASE_COLOR)
    m.out(m.hl('float z=BOWL;float up=saturate((z-R.x)/max(R.y-R.x,1));return lerp(1,R.z,pow(up,.7))*V.r;',F1,W=W,R=sky(m),V=(vc,'')),P.MP_AMBIENT_OCCLUSION)
    m.out(m.hl('int r=(int)round(U2.y);return r==3||r==4?.55:.88;',F1,U2=U2),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.25),P.MP_SPECULAR); m.done()
def fancard():
    # a far fan is one square turned to the camera. The picture (cards.mjs) has 10 rows of people, in each 16 directions sitting and 16 up.
    # shape: normal to the right and up, shade, cover. cloth: how much is top, skin, trousers, hair; what is missing is scarf. Colours by the same rules as M_Fan
    m=Mat('M_FanCard',blend='MASKED',used_with_instanced_static_meshes=True,two_sided=True,tangent_space_normal=False,opacity_mask_clip_value=.42); d=[m.e('PerInstanceCustomData',data_index=i) for i in range(5)]
    U1,U2,U3=m.uv(1),m.uv(2),m.uv(0); T=m.sc('CrowdT'); Ev=(m.ve('CrowdE',(.2,.2,0,0)),'RGBA'); Bt=(m.ve('CrowdB',(0,0,0,0)),'RGBA'); W,C=world(m)
    SI=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE; TW=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD; PS=unreal.MaterialPositionTransformSource
    def axis(*v): t=m.e('Transform',transform_source_type=SI,transform_type=TW); assert M.connect_material_expressions(m.e('Constant3Vector',constant=unreal.LinearColor(*v,1)),'',t,''); return t
    X,Y,Z=axis(1,0,0),axis(0,1,0),axis(0,0,1); o=m.e('TransformPosition',transform_source_type=PS.TRANSFORMPOSSOURCE_INSTANCE,transform_type=PS.TRANSFORMPOSSOURCE_WORLD); assert M.connect_material_expressions(m.e('Constant3Vector',constant=unreal.LinearColor(0,0,0,1)),'',o,'')
    def vi(x): v=m.e('VertexInterpolator'); assert M.connect_material_expressions(x,'',v,''); return v
    up='''float ch=lerp(E.z,E.w,A),bt=lerp(Bt.x,Bt.y,A),ex=max(lerp(E.x,E.y,A),ch*.55);
float s=T*.35+Ph*3,k0=step(1.12-ex*1.12,frac(Ph*7.31+floor(s)*.37)),k1=step(1.12-ex*1.12,frac(Ph*7.31+(floor(s)+1)*.37));
float up=lerp(k0,k1,smoothstep(.86,1,frac(s))),b=step(.5,up);float2 c=lerp(U1,U2,b);float3 V=C-O;V.z=0;V=normalize(V);float3 Rt=float3(V.y,-V.x,0);
'''
    I=dict(T=T,E=Ev,Bt=Bt,A=d[3],Ph=d[4],U1=U1,U2=U2,U3=U3,C=C,O=o,X=X,Y=Y,Z=Z)
    m.out(m.hl(up+'''float hgt=saturate(c.y/1.2);float2 D=float2(sin(T*(.7+Ph)+Ph*9)*2.2*hgt+ch*up*sin(bt*1.5708+Ph*.4)*9*hgt,sin(T*(.5+Ph*.6)+Ph*17)*1.6*hgt);
float dz=up*max(0,sin(T*(5+Ph*4)+Ph*40))*ex*20+up*ch*abs(sin(bt*3.14159+Ph*.5))*14;
return O+V*12+Rt*c.x*100*length(X)+Z*(c.y*100+dz)+X*D.x+Y*D.y-W;''',F3,W=W,**I),P.MP_WORLD_POSITION_OFFSET)
    uv=vi(m.hl(up+'''float th=atan2(dot(V,X),dot(V,Y));float k=clamp(round(th/.261799+7.5),0,15);
return float2((k+b*16+(c.x+.75)/1.5)/32,(U3.x+1-c.y/2.4)/10);''',F2,**I)); N=vi(m.hl('float3 V=C-O;V.z=0;return normalize(V);',F3,C=C,O=o))
    m.c['uvc']=uv; Sh=m.tex('Shape',O+'T_CardShape',uv); Cl=m.tex('Cloth',O+'T_CardCloth',uv); H='float a=frac(P*13.7),b=frac(P*31.3),h=frac(P*57.9);'
    top=vi(m.hl(H+'''float3 S=float3(R,G,B);float gr=dot(S,float3(.3,.6,.1));float3 c=lerp(S,gr,.22+.25*h)*(.52+.36*a);c*=lerp(1,.81,step(.86,b));float j=frac(P*83.1);if(j<.33)c=(j<.08?float3(.02,.024,.034):j<.15?float3(.055,.057,.062):j<.2?float3(.028,.035,.024):j<.25?float3(.15,.12,.085):float3(.03,.045,.085))*(.8+.5*a);return min(c,.5);''',F3,R=d[0],G=d[1],B=d[2],P=d[4]))
    leg=vi(m.hl(H+'return a<.42?float3(.035,.05,.095):a<.7?float3(.018,.019,.023):a<.85?float3(.12,.1,.075):float3(.09,.095,.1);',F3,P=d[4])); skin=vi(m.hl(H+'return S*(.86+.28*a);',F3,P=d[4],S=(m.ve('Skin',(.4,.2,.12,1)),'RGB')))
    hair=vi(m.hl(H+'return min(H0*(h<.55?1:h<.8?2.2:h<.93?float3(5,3.6,2.2):float3(8,8,8)),.5);',F3,P=d[4],H0=(m.ve('Hair',(.02,.013,.009,1)),'RGB'))); sc=vi(m.hl('return lerp(A>.5?float3(.11,.3,.55):float3(.5,.006,.012),.5,.5);',F3,A=d[3]))
    m.out(m.hl('float4 w=Cl/max(Sh.a,.05);float r=saturate(1-dot(w,1));return (Tp*w.r+Sk*w.g+Lg*w.b+Hr*w.a+Sc*r)/max(dot(w,1)+r,.01)*lerp(.72,.95,Sh.b);',F3,Cl=(Cl,'RGBA'),Sh=(Sh,'RGBA'),Tp=top,Sk=skin,Lg=leg,Hr=hair,Sc=sc),P.MP_BASE_COLOR)
    if '-VFDbg' in CMD: m.out(m.e('Constant',r=1),P.MP_OPACITY_MASK); m.out(m.hl('return float3(frac(U*float2(32,10)),0);',F3,U=uv),P.MP_EMISSIVE_COLOR)
    else: m.out(Sh,P.MP_OPACITY_MASK,'A'); m.out(m.e('Constant3Vector'),P.MP_EMISSIVE_COLOR)   # said out loud, or the test picture's old node stays joined
    m.out(m.hl('float2 n=Sh.rg*2-1;float y=sqrt(saturate(1-dot(n,n)));float3 v=normalize(N);return normalize(float3(v.y,-v.x,0)*n.x+v*y+float3(0,0,1)*n.y);',F3,Sh=(Sh,'RGBA'),N=N),P.MP_NORMAL)
    ao=vi(m.hl('float z=BOWL;float up=saturate((z-R.x)/max(R.y-R.x,1));return lerp(1,R.z,pow(up,.7));',F1,W=o,R=sky(m)))
    m.out(m.hl('return A*S;',F1,A=ao,S=(Sh,'B')),P.MP_AMBIENT_OCCLUSION); m.out(m.e('Constant',r=.85),P.MP_ROUGHNESS); m.out(m.e('Constant',r=.2),P.MP_SPECULAR); m.done()
def check():
    for a in E.list_assets(O[:-1],False,False):
        if '/M_' not in a: continue
        x=E.load_asset(a)
        if isinstance(x,unreal.Material): s=M.get_statistics(x); L('stat',x.get_name(),'ps',s.num_pixel_shader_instructions,'vs',s.num_vertex_shader_instructions,'samplers',s.num_samplers,'' if s.num_pixel_shader_instructions>0 else 'DID NOT COMPILE')
only=[x for x in CMD.split() if x.startswith('-VFOnly=')]; only=only[0][8:].split(',') if only else None
for f in(shared,textures,turf,rain,concrete,metal,band,poly,flag,ball,seat,fan,fancard,check):
    if only and f.__name__ not in only+['check','shared']: continue
    try: f()
    except Exception: L('FAILED',f.__name__,traceback.format_exc().replace('\n',' | '))
L('DONE')
