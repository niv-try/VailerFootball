# Makes the invented athletes /Game/MHTest/H_*: a blend of Epic's preset faces, one common athletic body, skin, brows. Epic's cloud adds rig and
# textures, then the optimised assembly runs here. Needs the full editor (runed.ps1). Characters that are already built are skipped.
import unreal, time, traceback
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a))
S=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); E=unreal.EditorAssetLibrary
R='/MetaHumanCharacter/Optional/'
MEN='Bo Bruce Cameron Dominic Isaiah Jorge Kelvin Mateo Mikel Omari Orlando Trey Victor'.split()
# name: blend, skin u (light to dark), skin v, face texture, body texture, brows
HEADS={
'H_J':({'Mikel':.55,'Omari':.2,'Isaiah':.25},.90,.80,37,1,'M_Thick'),
'H_A':({'Victor':.6,'Kelvin':.15,'Orlando':.25},.15,.36,28,2,'M_Natural'),
'H_G':({'Isaiah':.45,'Orlando':.3,'Mateo':.25},.57,.62,27,2,'M_Full'),
'H_C':({'Kelvin':.35,'Victor':.3,'Mateo':.35},.26,.32,27,2,'M_Dense'),
'H_H':({'Trey':.45,'Mateo':.3,'Cameron':.25},.72,.70,37,2,'M_Natural'),
'H_B':({'Orlando':.7,'Bruce':.15,'Cameron':.15},.23,.42,85,2,'M_SlightArch'),
'H_K':({'Cameron':.6,'Trey':.2,'Mikel':.2},.93,.92,94,2,'M_Natural'),
'H_E':({'Mateo':.65,'Orlando':.2,'Dominic':.15},.42,.50,36,1,'M_Thick'),
'H_D':({'Bruce':.4,'Mateo':.35,'Isaiah':.25},.30,.50,20,2,'M_Messy'),
'H_I':({'Omari':.6,'Trey':.2,'Cameron':.2},.85,.90,94,5,'M_Full'),
'H_F':({'Mateo':.3,'Trey':.4,'Jorge':.1,'Victor':.2},.54,.60,20,2,'M_FlatThick'),
}
WANT={'height':182.0,'masculine/feminine':-1.0,'muscularity':0.8,'fat':-1.3,'chest':101.0,'waist':80.0,'hip':98.0}
PUSH=1.22                                              # away from the average face, so that the blends stay different people
def coeffs():
    o={}
    for n in MEN:
        x=unreal.load_asset(R+'Presets/'+n); assert S.try_add_object_to_edit(x); o[n]=list(S.get_face_model_coefficients(x)); S.remove_object_to_edit(x)
    return o
def make(N,C,mean):
    mix,u,v,ft,bt,brow=HEADS[N]; p='/Game/MHTest/'+N
    if E.does_asset_exist('/Game/MHTest/Built/%s/Face/SKM_%s_FaceMesh'%(N,N)): L('have',N); return
    if E.does_asset_exist(p): E.delete_asset(p)        # left over from a run that stopped in the middle
    c=[m+PUSH*(sum(w*C[n][i] for n,w in mix.items())-m) for i,m in enumerate(mean)]
    ch=unreal.AssetToolsHelpers.get_asset_tools().create_asset(N,'/Game/MHTest',unreal.MetaHumanCharacter,unreal.new_object(type=unreal.MetaHumanCharacterFactoryNew))
    assert S.try_add_object_to_edit(ch); S.set_face_model_coefficients(ch,c); S.commit_face_state(ch)
    cs=list(S.get_body_constraints(ch))
    for q in cs:
        k=str(q.name).lower(); q.is_active=k in WANT
        if k in WANT: q.target_measurement=WANT[k]
    S.set_body_constraints(ch,cs); S.commit_body_state(ch)
    s=ch.get_editor_property('skin_settings'); k=s.skin; k.u=u; k.v=v; k.face_texture_index=ft; k.body_texture_index=bt; k.show_top_underwear=False; s.skin=k; S.commit_skin_settings(ch,s)
    col=ch.internal_collection
    for sl,q in(('Eyebrows','Grooms/Bindings/Eyebrows/WI_Eyebrows_'+brow),('Eyelashes','Grooms/Bindings/Eyelashes/WI_Eyelashes_S_Fine')):
        key=col.try_add_item_from_wardrobe_item(slot_name=sl,wardrobe_item=unreal.load_asset(R+q)); assert key,q
        assert col.default_instance.try_add_slot_selection(selection=unreal.MetaHumanPipelineSlotSelection(slot_name=sl,selected_item=key)),q
    t=time.time()
    a=unreal.MetaHumanCharacterAutoRiggingRequestParams(); a.blocking=True; a.report_progress=False; a.rig_type=unreal.MetaHumanRigType.JOINTS_ONLY; S.request_auto_rigging(character=ch,params=a)
    q=unreal.MetaHumanCharacterTextureRequestParams(); q.blocking=True; q.report_progress=False; S.request_texture_sources(character=ch,params=q)
    ok=S.can_build_meta_human(ch,True); L('CLOUD',N,round(time.time()-t),'s ok',ok); assert ok; E.save_loaded_asset(ch,False)
    b=unreal.MetaHumanCharacterEditorBuildParameters(); b.pipeline_type=unreal.MetaHumanDefaultPipelineType.OPTIMIZED; b.pipeline_quality=unreal.MetaHumanQualityLevel.HIGH
    b.absolute_build_path='/Game/MHTest/Built'; b.common_folder_path='/Game/MHTest/Common'; b.enable_wardrobe_item_validation=False; t=time.time()
    try: S.build_meta_human(character=ch,params=b)
    except RuntimeError as e: L('NOTE',N,str(e)[:160].replace('\n',' | '))
    S.remove_object_to_edit(ch); E.save_directory('/Game/MHTest',only_if_is_dirty=True); L('BUILT',N,round(time.time()-t),'s')
C=coeffs(); mean=[sum(c[i] for c in C.values())/len(C) for i in range(len(C['Mateo']))]; bad=0
for N in HEADS:
    try: make(N,C,mean)
    except Exception:
        L('FAILED',N,traceback.format_exc().replace('\n',' | ')); bad+=1
        if bad>1: break                                # two in a row: the sign-in or the service, no point in asking again
L('DONE')
