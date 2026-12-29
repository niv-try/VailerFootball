# Builds /Game/VF: imports the characters and creates the master materials. Safe to run again.
# UnrealEditor-Cmd.exe VailerMatch.uproject -run=pythonscript -script=Tools/setup.py [-VFMaterialsOnly]
import os, glob, unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
E = unreal.EditorAssetLibrary
M = unreal.MaterialEditingLibrary
P = unreal.MaterialProperty
AT = unreal.AssetToolsHelpers.get_asset_tools()
CMD = unreal.SystemLibrary.get_command_line()
WHITE = E.load_asset('/Engine/EngineResources/WhiteSquareTexture')
fails = []

NOISE = '''struct VfNoise{
 float hn(float2 p){return frac(sin(dot(p,float2(127.1,311.7)))*43758.5453);}
 float vn(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(hn(i),hn(i+float2(1,0)),f.x),lerp(hn(i+float2(0,1)),hn(i+float2(1,1)),f.x),f.y);}
};VfNoise n;
'''
PITCH = '''struct G{
 float ln(float d,float w){float a=max(fwidth(d)*.75,.004);return 1-smoothstep(w-a,w+a,abs(d));}
 float marks(float2 p){float2 q=abs(p);float ax=52.5-q.x;float r=0;float inX=step(q.x,52.56),inY=step(q.y,34.06);
 r=max(r,ln(q.y-34,.06)*inX);r=max(r,ln(q.x-52.5,.06)*inY);r=max(r,ln(p.x,.06)*inY);float dc=length(p);r=max(r,ln(dc-9.15,.06));r=max(r,1-smoothstep(.16,.2,dc));
 r=max(r,ln(ax-16.5,.06)*step(q.y,20.22));r=max(r,ln(q.y-20.16,.06)*step(-.06,ax)*step(ax,16.56));r=max(r,ln(ax-5.5,.06)*step(q.y,9.22));r=max(r,ln(q.y-9.16,.06)*step(-.06,ax)*step(ax,5.56));
 float ds=length(float2(ax-11,p.y));r=max(r,1-smoothstep(.13,.17,ds));r=max(r,ln(ds-9.15,.06)*step(16.5,ax));r=max(r,ln(length(float2(ax,34-q.y))-1,.06)*inX*inY);
 float2 t=float2(abs(abs(p.x)-13),p.y+36.85);float dash=step(.45,frac(p.x*1.1));r=max(r,.75*ln(abs(t.y)-1.85,.05)*step(t.x,6)*dash);r=max(r,.75*ln(t.x-6,.05)*step(abs(t.y),1.85)*step(.45,frac(p.y*1.1)));return r;}
};G g0;
float2 p=W.xy/100;float3 dv=C-W;float dist=length(dv)/100;float vz=dv.y/max(length(dv),1);
float d1=Texture2DSample(Map,MapSampler,p*.62).g,d2=Texture2DSample(Map,MapSampler,p.yx*.093+.3).g,d3=Texture2DSample(Map,MapSampler,p*.0133+.61).g;
d1=pow(d1,.4545);d2=pow(d2,.4545);d3=pow(d3,.4545);
float st=(p.x+52.5)/5.8333;float sd=frac(st*.5)-.5;float dir=sign(sd);float e=min(frac(st),1-frac(st))*5.8333;dir*=smoothstep(0,.22+fwidth(p.x),e);
float cr=frac((p.y+34)/11.3334*.5)-.5;float mow=.5+dir*(.33+.17*vz)+sign(cr)*.05;float3 g=lerp(B.rgb,A.rgb,mow);
float nr=1-smoothstep(14,60,dist);g*=lerp(1,.55+d1*.9,.35+.5*nr);g*=.88+.24*d2;g*=.88+.24*d3;
float wear=smoothstep(7,.5,length(float2(abs(p.x)-50,p.y*.55)))*.2+smoothstep(4,0,length(float2(abs(p.x)-41.5,p.y)))*.1+smoothstep(1.2,0,abs(p.y+36.6))*.16;g=lerp(g,float3(.33,.27,.15)*(.6+d1*.8),wear*smoothstep(.35,.7,d2+d1*.35));
float inn=step(abs(p.x),57.5)*step(abs(p.y),39);g=lerp(float3(.03,.045,.03),g,inn);float mk=g0.marks(p)*(.8+.2*d1);return lerp(g,float3(.8,.83,.77),mk*.93);
'''
SKY = '''struct S{
 float h(float2 p){float3 q=frac(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return frac((q.x+q.y)*q.z);}
 float n(float2 p){float2 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(h(i),h(i+float2(1,0)),f.x),lerp(h(i+float2(0,1)),h(i+float2(1,1)),f.x),f.y);}
 float fb(float2 p){float a=.5,s=0;for(int i=0;i<5;i++){s+=a*n(p);p=float2(1.6*p.x-1.2*p.y,1.2*p.x+1.6*p.y)+3.7;a*=.5;}return s;}
};S s;
float3 d=normalize(W-C);
// what the sky light sees: not the black sky but the glow of a floodlit stadium, and the pitch below
if(View.RenderingReflectionCaptureMask>0)return lerp(float3(.12,.15,.10),float3(.17,.18,.20),smoothstep(-.2,.2,d.z));
float y=max(d.z,0);float3 c=lerp(float3(.020,.027,.042),float3(.0022,.0038,.0095),smoothstep(0,.42,y));c=lerp(c,float3(.0006,.001,.003),smoothstep(.35,1,y));
float2 sp=float2(atan2(d.y,d.x)*300,acos(d.z)*300);c+=step(.9984,s.h(floor(sp)))*smoothstep(.5,.1,length(frac(sp)-.5))*pow(s.h(floor(sp)+9),3)*.42*smoothstep(.08,.4,y);
float2 p=d.xy/(y+.16)*1.15;float2 w=float2(s.fb(p+7),s.fb(p+12.2));float k=s.fb(p*1.1+7+w*.6);c=lerp(c,lerp(float3(.004,.006,.012),float3(.05,.058,.075),k*(1-y*.6)),smoothstep(.5,.85,k)*.5*smoothstep(0,.12,y));return c*.8;
'''

def mat(name, blend='OPAQUE', shade='DEFAULT_LIT', two=True, use=(), **props):
    path = '/Game/VF/' + name
    if E.does_asset_exist(path):
        m = E.load_asset(path)
        M.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(name, '/Game/VF', unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', getattr(unreal.BlendMode, 'BLEND_' + blend))
    m.set_editor_property('shading_model', getattr(unreal.MaterialShadingModel, 'MSM_' + shade))
    m.set_editor_property('two_sided', two)
    for u in use:
        m.set_editor_property('used_with_' + u, True)
    for k, v in props.items():
        m.set_editor_property(k, v)
    return m

class B:
    '''Small graph helper around one material.'''
    def __init__(s, m): s.m = m; s.y = 0; s.c = {}
    def e(s, cls, **kw):
        s.y += 120
        x = M.create_material_expression(s.m, getattr(unreal, 'MaterialExpression' + cls), -900, s.y)
        for k, v in kw.items(): x.set_editor_property(k, v)
        return x
    def once(s, key, f):
        if key not in s.c: s.c[key] = f()
        return s.c[key]
    def sc(s, n, v=0.0): return s.once(n, lambda: s.e('ScalarParameter', parameter_name=n, default_value=v))
    def ve(s, n, v=(1, 1, 1, 1)): return s.once(n, lambda: s.e('VectorParameter', parameter_name=n, default_value=unreal.LinearColor(*v)))
    def ve4(s, n, v=(1, 1, 1, 1)):
        def f():
            a = s.e('AppendVector'); p = s.ve(n, v)
            M.connect_material_expressions(p, '', a, 'A'); M.connect_material_expressions(p, 'A', a, 'B'); return a
        return s.once(n + '4', f)
    def hl(s, code, out, *ins):
        o = {1: 'CMOT_FLOAT1', 2: 'CMOT_FLOAT2', 3: 'CMOT_FLOAT3', 4: 'CMOT_FLOAT4'}[out]
        x = s.e('Custom', code=code, output_type=getattr(unreal.CustomMaterialOutputType, o))
        ci = []
        for n, *_ in ins:
            i = unreal.CustomInput(); i.set_editor_property('input_name', n); ci.append(i)
        x.set_editor_property('inputs', ci, unreal.PropertyAccessChangeNotifyMode.NEVER)  # not wired yet: do not compile now
        for n, src, *pin in ins:
            if not M.connect_material_expressions(src, pin[0] if pin else '', x, n): fails.append('%s: %s' % (s.m.get_name(), n))
        return x
    def tc(s, i=0): return s.once('tc%d' % i, lambda: s.e('TextureCoordinate', coordinate_index=i))
    def uv(s): return s.once('uv', lambda: s.hl('float2 u=U*X.xy+X.zw;u.x+=T*S;return float2(u.x,1-u.y);', 2, ('U', s.tc()), ('X', s.ve4('UV', (1, 1, 0, 0))), ('T', s.e('Time')), ('S', s.sc('Scroll'))))
    def tex(s, uv=None):
        t = s.e('TextureSampleParameter2D', parameter_name='Map', texture=WHITE)
        M.connect_material_expressions(uv or s.uv(), '', t, 'UVs'); return t
    def obj(s): return s.e('TextureObjectParameter', parameter_name='Map', texture=WHITE)
    def out(s, x, prop, pin=''):
        if not M.connect_material_property(x, pin, prop): fails.append('%s -> %s' % (s.m.get_name(), prop))
    def done(s):
        M.recompile_material(s.m); E.save_loaded_asset(s.m)

SM, IS, SK = 'static_lighting', 'instanced_static_meshes', 'skeletal_mesh'

def materials():
    b = B(mat('M_Std')); t = b.tex()
    b.out(b.hl('return T.rgb*C.rgb;', 3, ('T', t), ('C', b.ve('Color'))), P.MP_BASE_COLOR)
    b.out(b.sc('Rough', .9), P.MP_ROUGHNESS); b.out(b.sc('Metal'), P.MP_METALLIC); b.out(b.ve('Emis', (0, 0, 0, 0)), P.MP_EMISSIVE_COLOR); b.done()
    def slide(b):
        w = b.e('PreviousFrameSwitch'); z = b.e('Constant3Vector'); p = b.hl('return V.xyz*D;', 3, ('V', b.ve4('Slide', (0, 0, 0, 0))), ('D', b.e('DeltaTime')))
        assert unreal.MaterialEditingLibrary.connect_material_expressions(z, '', w, 'Current Frame') and unreal.MaterialEditingLibrary.connect_material_expressions(p, '', w, 'Previous Frame'), 'slide'
        return w
    for n, bl, kw in (('M_Unlit', 'OPAQUE', {'has_pixel_animation': False}), ('M_Alpha', 'TRANSLUCENT', {}), ('M_Add', 'ADDITIVE', {}), ('M_Top', 'TRANSLUCENT', {'disable_depth_test': True, 'translucency_pass': unreal.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR})):
        b = B(mat(n, bl, 'UNLIT', **kw)); t = b.tex()
        b.out(b.hl('return T.rgb*C.rgb*G;', 3, ('T', t), ('C', b.ve('Color')), ('G', b.sc('Gain', 1))), P.MP_EMISSIVE_COLOR)
        # rings and marks lie on the pitch, lower than the grass: slide them along the line of sight, which moves nothing on the screen
        # Slide: a picture that wanders over its board tells the smoothing where it was a frame ago, or its letters smear
        if n != 'M_Top': b.out(b.hl('return V+(W.z<12?normalize(C-W)*min(35,length(C-W)*.05):0);', 3, ('V', slide(b)), ('W', b.e('WorldPosition')), ('C', b.e('CameraPositionWS'))), P.MP_WORLD_POSITION_OFFSET)
        if bl != 'OPAQUE': b.out(b.hl('return A*O;', 1, ('A', t, 'A'), ('O', b.sc('Op', 1))), P.MP_OPACITY)
        b.done()
    # net: white mesh that bulges where the ball hits it. Hit = ball in goal space, w = strength
    b = B(mat('M_Net', 'TRANSLUCENT', 'UNLIT')); t = b.tex()
    b.out(b.hl('return float3(.8,.82,.84)*G;', 3, ('G', b.sc('Gain', 1))), P.MP_EMISSIVE_COLOR); b.out(b.hl('return A*O;', 1, ('A', t, 'A'), ('O', b.sc('Op', .6))), P.MP_OPACITY)
    b.out(b.hl('float3 l=float3(W.x-X,W.y,W.z)/100;float d=length(l-float3(H.x,H.z,H.y));return float3(sign(H.x+.0001)*H.w*exp(-d*d*.55),0,H.w*.25*sin(d*3)*exp(-d*.5))*100*saturate(abs(l.x)*2)*saturate(l.z*3);', 3, ('W', b.e('WorldPosition')), ('X', b.sc('GoalX')), ('H', b.ve4('Hit', (0, 0, 0, 0)))), P.MP_WORLD_POSITION_OFFSET); b.done()
    for n, inst in (('M_Pitch', 0), ('M_Grass', 1)):
        b = B(mat(n, use=(IS,) if inst else (), tangent_space_normal=not inst))
        c = b.hl(PITCH, 3, ('W', b.e('WorldPosition')), ('C', b.e('CameraPositionWS')), ('A', b.ve('GrassA')), ('B', b.ve('GrassB')), ('Map', b.obj()))
        if inst:
            # U.x: when this blade gives way as the camera moves off, U.y: root to tip. Far away a blade is exactly the pitch below it
            c = b.hl('float f=1-smoothstep(4,12.5,length(C-W)/100);float r=frac(U.x*57.3);return B*lerp(1,lerp(.72,1.22,U.y)*(.9+.2*r)*lerp(float3(1,1,1),float3(1.06,1.0,.86),frac(r*7.1)),f);', 3, ('B', c), ('U', b.tc()), ('W', b.e('WorldPosition')), ('C', b.e('CameraPositionWS')))
            b.out(b.hl('float d=length(C-W)/100;float keep=lerp(1,.344,smoothstep(2.5,5,d))*(1-smoothstep(8,13.5,d));float h=1-smoothstep(5,13.5,d);return float3(0,0,U.x>keep?-W.z-3:-W.z*(1-h));', 3, ('U', b.tc()), ('W', b.e('WorldPosition')), ('C', b.e('CameraPositionWS'))), P.MP_WORLD_POSITION_OFFSET)
            # lit like the ground, a little by its own lean. A world space normal is not turned over on the back of a blade
            b.out(b.hl('return normalize(float3(N.xy*.35,1));', 3, ('N', b.e('VertexNormalWS'))), P.MP_NORMAL)
        b.out(c, P.MP_BASE_COLOR); b.out(b.sc('Rough', .95), P.MP_ROUGHNESS); b.out(b.sc('Spec', .06), P.MP_SPECULAR); b.done()
    b = B(mat('M_Sky', 'OPAQUE', 'UNLIT', is_sky=True))
    b.out(b.hl(SKY, 3, ('W', b.e('WorldPosition')), ('C', b.e('CameraPositionWS'))), P.MP_EMISSIVE_COLOR); b.done()
    # crowd: photographed fans on cards. Instance data: rgb shirt, 3 = away fan, 4 = random phase
    b = B(mat('M_Crowd', 'MASKED', use=(IS,), opacity_mask_clip_value=.42)); d = [b.e('PerInstanceCustomData', data_index=i) for i in range(5)]
    I = [('T', b.sc('CrowdT')), ('E', b.ve4('CrowdE', (.2, .2, 0, 0))), ('Bt', b.ve4('CrowdB', (0, 0, 0, 0))), ('A', d[3]), ('Ph', d[4]), ('U', b.tc())]
    up = 'float ch=lerp(E.z,E.w,A),bt=lerp(Bt.x,Bt.y,A),ex=max(lerp(E.x,E.y,A),ch*.55);float up=step(1.12-ex*1.12,frac(Ph*7.31+floor(T*.35+Ph*3)*.37));'
    off = b.hl(up + 'float2 q=float2(U.x-.5,U.y),k=lerp(float2(.71,1.42),float2(1.175,2.35),up);float2 r=q*k;r.y+=up*max(0,sin(T*(5+Ph*4)+Ph*40))*ex*.38+up*ch*abs(sin(bt*3.14159+Ph*.5))*.2;r.x+=(sin(T*(.7+Ph)+Ph*9)*.025+ch*up*sin(bt*1.5708+Ph*.4)*.09)*U.y;return float3(r.x-q.x,0,r.y-q.y)*100;', 3, *I)
    tr = b.e('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); M.connect_material_expressions(off, '', tr, '')
    b.out(tr, P.MP_WORLD_POSITION_OFFSET)
    def vi(x):
        v = b.e('VertexInterpolator'); M.connect_material_expressions(x, '', v, ''); return v
    uv = vi(b.hl(up + 'float vr=floor(frac(Ph*91.7)*16);return float2((U.x+vr)/16,1-(U.y+1-up)/2);', 2, *I)); col = vi(b.hl('return float3(R,G,B);', 3, ('R', d[0]), ('G', d[1]), ('B', d[2]))); t = b.tex(uv)
    b.out(b.hl('float mk=saturate((min(T.r,T.b)-T.g)*3.2);return lerp(T.rgb*clamp(dot(C,float3(.6,.6,.6))+.35,.45,1),C*(.25+T.r*.95),mk);', 3, ('T', t), ('C', col)), P.MP_BASE_COLOR); b.out(t, P.MP_OPACITY_MASK, 'A'); b.out(b.sc('Rough', .95), P.MP_ROUGHNESS); b.out(b.sc('Spec', .1), P.MP_SPECULAR); b.done()
    b = B(mat('M_Flag', use=(IS,))); d = [b.e('PerInstanceCustomData', data_index=i) for i in range(5)]
    off = b.hl('float k=U.x,ex=max(E.x,E.y);float f=Ph*30;return float3(sin(T*2.1+f)*.4*(.4+k)*(.4+ex),sin(T*(4+ex*3)+k*5+f)*.28*k,cos(T*1.7+f)*.12*(.4+k)*(.4+ex))*100;', 3, ('U', b.tc()), ('T', b.sc('CrowdT')), ('E', b.ve4('CrowdE', (.2, .2, 0, 0))), ('Ph', d[4]))
    tr = b.e('Transform', transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD); M.connect_material_expressions(off, '', tr, ''); b.out(tr, P.MP_WORLD_POSITION_OFFSET)
    t = b.tex(); b.out(b.hl('return T.rgb*C;', 3, ('T', t), ('C', vi(b.hl('return float3(R,G,B);', 3, ('R', d[0]), ('G', d[1]), ('B', d[2]))))), P.MP_BASE_COLOR); b.out(b.sc('Rough', .8), P.MP_ROUGHNESS); b.done()
    # characters. UV1: x beard mask (-1 on hands), y short-hair mask
    b = B(mat('M_Skin', shade='PREINTEGRATED_SKIN', two=False, use=(SK,))); t = b.tex()
    I = [('U', b.uv()), ('F', b.tc(1)), ('Be', b.sc('Beard')), ('Sc', b.sc('Scalp', 1))]
    pre = NOISE + 'float n1=n.vn(U*2100),n2=n.vn(U*760);float bd=smoothstep(.12,.75,F.x+(n2-.5)*.35)*Be*lerp(.72,1.1,n1),hr=smoothstep(.3,.7,F.y+(n1-.5)*.45)*Sc*lerp(.82,1,n2);float k=saturate(max(bd,hr));float gl=step(.5,-F.x)*Gl.w;'
    G = ('Gl', b.ve4('Glove', (0, 0, 0, 0)))
    b.out(b.hl(pre + 'float3 c=T.rgb*C.rgb*(.94+.12*n2);c*=lerp(1,.6,saturate(dot(c,float3(.3,.55,.15))*1.8));c=lerp(c,H.rgb*(.55+.7*n1),k);return lerp(c,Gl.rgb,gl);', 3, ('T', t), ('C', b.ve('Color')), ('H', b.ve('Hair', (.05, .03, .02, 1))), G, *I), P.MP_BASE_COLOR)
    b.out(b.hl(pre + 'return lerp(lerp(R,.85,k)*(.88+.24*n1),.8,gl);', 1, ('R', b.sc('Rough', .5)), G, *I), P.MP_ROUGHNESS)
    b.out(b.hl(pre + 'return T.rgb*float3(.5,.2,.14)*(1-k)*(1-gl);', 3, ('T', t), G, *I), P.MP_SUBSURFACE_COLOR); b.out(b.sc('Thin', .55), P.MP_OPACITY); b.done()
    b = B(mat('M_Cloth', use=(SK,), tangent_space_normal=False)); t = b.tex()
    # polyester: a soft sheen at the outline, and a knit that shows only up close
    b.out(b.hl('float f=pow(1-saturate(dot(normalize(N),normalize(C-W))),3);float k=1-smoothstep(1.5,5,length(C-W)/100);float2 q=frac(U*float2(420,300))-.5;return T.rgb*Co.rgb*(1+f*.45)*lerp(1,1.06-dot(q,q)*.42,k);', 3, ('T', t), ('Co', b.ve('Color')), ('U', b.tc()), ('N', b.e('VertexNormalWS')), ('W', b.e('WorldPosition')), ('C', b.e('CameraPositionWS'))), P.MP_BASE_COLOR); b.out(b.sc('Rough', .82), P.MP_ROUGHNESS); b.out(b.sc('Spec', .3), P.MP_SPECULAR)
    b.out(b.hl(NOISE + 'float2 q=U*14;float a=n.vn(q*float2(1,.35)+n.vn(q*.7)*2.4),bb=n.vn(q*float2(1,.35)+float2(.07,0)+n.vn((q+float2(.07,0))*.7)*2.4),c=n.vn((q+float2(0,.07))*float2(1,.35)+n.vn((q+float2(0,.07))*.7)*2.4);float3 dx=normalize(ddx(W)),dy=normalize(ddy(W));return normalize(N+(dx*(a-bb)-dy*(a-c))*5);', 3, ('U', b.tc()), ('W', b.e('WorldPosition')), ('N', b.e('VertexNormalWS'))), P.MP_NORMAL); b.done()
    b = B(mat('M_Hair', 'MASKED', use=(SK,), opacity_mask_clip_value=.35, dithered_lod_transition=False)); t = b.tex()
    b.out(b.hl(NOISE + 'float s=n.vn(U*float2(260,9))*.6+n.vn(U*float2(90,5)+3)*.4;return T.rgb*C.rgb*(.6+.8*s);', 3, ('T', t), ('C', b.ve('Color')), ('U', b.tc())), P.MP_BASE_COLOR); b.out(t, P.MP_OPACITY_MASK, 'A'); b.out(b.sc('Rough', .6), P.MP_ROUGHNESS); b.out(b.sc('Spec', .35), P.MP_SPECULAR); b.done()
    b = B(mat('M_Eye', use=(SK,))); t = b.tex(); b.out(b.hl('return T.rgb*C.rgb;', 3, ('T', t), ('C', b.ve('Color'))), P.MP_BASE_COLOR); b.out(b.sc('Rough', .12), P.MP_ROUGHNESS); b.done()

def chars():
    files = sorted(glob.glob(os.path.join(ROOT, 'Import', 'Chars', '*.glb'))); tasks = []
    for f in files:
        n = os.path.splitext(os.path.basename(f))[0]
        if E.does_directory_exist('/Game/VF/Chars/' + n): continue
        t = unreal.AssetImportTask()
        for k, v in dict(filename=f, destination_path='/Game/VF/Chars/' + n, destination_name=n, automated=True, save=True, replace_existing=True).items(): t.set_editor_property(k, v)
        tasks.append(t)
    for i in range(0, len(tasks), 12): AT.import_asset_tasks(tasks[i:i + 12])
    # one stable path per part: /Game/VF/Parts/<name>
    ok = 0
    for f in files:
        n = os.path.splitext(os.path.basename(f))[0]; dst = '/Game/VF/Parts/' + n
        if E.does_asset_exist(dst): ok += 1; continue
        for a in E.list_assets('/Game/VF/Chars/' + n, True, False):
            o = E.load_asset(a)
            if isinstance(o, unreal.SkeletalMesh):
                try: unreal.SkeletalMeshEditorSubsystem.regenerate_lod(o, 4, True, False)
                except Exception as x: unreal.log_warning('VF lod %s %s' % (n, x))
                E.rename_loaded_asset(o, dst); E.save_loaded_asset(o); ok += 1; break
        else: fails.append('no skeletal mesh in ' + n)
    unreal.log('VF parts %d of %d' % (ok, len(files)))

def check():
    # recompile_material does not wait for the shaders, so ask for the statistics, which does. A material that failed has none
    for a in sorted(E.list_assets('/Game/VF', False, False)):
        m = E.load_asset(a)
        if not isinstance(m, unreal.Material): continue
        s = M.get_statistics(m); n = s.num_pixel_shader_instructions
        unreal.log('VF material %s: %d vs, %d ps, %d samplers' % (m.get_name(), s.num_vertex_shader_instructions, n, s.num_samplers))
        if n <= 0: fails.append('shader of %s did not compile' % m.get_name())

materials()
if '-VFMaterialsOnly' not in CMD: chars()
check()
E.save_directory('/Game/VF', False, True)
unreal.log('VF SETUP DONE, problems: %d %s' % (len(fails), fails))
