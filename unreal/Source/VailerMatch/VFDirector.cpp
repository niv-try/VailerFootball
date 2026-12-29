#include "VFDirector.h"
#include "VFLink.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Async/ParallelFor.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Camera/PlayerCameraManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Modules/ModuleManager.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "ShaderCompiler.h"
#include "StaticMeshResources.h"
#include "PhysicsEngine/BodySetup.h"
#include "TextureResource.h"
#include "UnrealClient.h"
#include "Widgets/SWindow.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include <dwmapi.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

DEFINE_LOG_CATEGORY_STATIC(LogVF, Log, All);

namespace
{
	/** The game is right handed, Y up, in metres. Unreal is left handed, Z up, in centimetres. */
	FVector Pt(double X, double Y, double Z) { return FVector(X, Z, Y) * 100.0; }
	FQuat Qt(double X, double Y, double Z, double W) { return FQuat(-X, -Z, -Y, W); }

	FTransform Xf(const float* E)
	{
		FMatrix M = FMatrix::Identity;
		const int32 S[3] = {0, 2, 1};
		for (int32 C = 0; C < 3; ++C)
		{
			for (int32 R = 0; R < 3; ++R)
			{
				M.M[C][R] = E[S[C] * 4 + S[R]];
			}
		}
		for (int32 R = 0; R < 3; ++R)
		{
			M.M[3][R] = E[12 + S[R]] * 100.0;
		}
		FTransform T;
		T.SetFromMatrix(M);
		return T;
	}

	TArray<float> Nums(const FJsonObject& J, const TCHAR* Key)
	{
		TArray<float> R;
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (J.TryGetArrayField(Key, A))
		{
			for (const TSharedPtr<FJsonValue>& V : *A)
			{
				R.Add(static_cast<float>(V->AsNumber()));
			}
		}
		return R;
	}

	double Num(const FJsonObject& J, const TCHAR* Key, double Def = 0)
	{
		double V;
		return J.TryGetNumberField(Key, V) ? V : Def;
	}

	bool Flag(const FJsonObject& J, const TCHAR* Key)
	{
		bool B;
		if (J.TryGetBoolField(Key, B))
		{
			return B;
		}
		return Num(J, Key) != 0;
	}

	FString Str(const FJsonObject& J, const TCHAR* Key)
	{
		FString S;
		J.TryGetStringField(Key, S);
		return S;
	}

	void CVar(const TCHAR* Name, float V)
	{
		if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			C->Set(V, ECVF_SetByCode);
		}
	}

	struct FReader
	{
		const uint8* D;
		int64 N, O = 0;
		bool Ok(int64 K) const { return O + K <= N; }
		template <class T> T Get()
		{
			T V{};
			if (Ok(sizeof(T)))
			{
				FMemory::Memcpy(&V, D + O, sizeof(T));
			}
			O += sizeof(T);
			return V;
		}
		float F() { return Get<float>(); }
		uint32 U() { return Get<uint32>(); }
	};
}

AVFDirector::AVFDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Camera->bConstrainAspectRatio = false;
}

void AVFDirector::BeginPlay()
{
	Super::BeginPlay();
	int32 Port = 0;
	FString Token;
	FParse::Value(FCommandLine::Get(), TEXT("VFPort="), Port);
	FParse::Value(FCommandLine::Get(), TEXT("VFToken="), Token);
	bOverlay = FParse::Param(FCommandLine::Get(), TEXT("VFOverlay"));
#if !UE_BUILD_SHIPPING
	if (FParse::Value(FCommandLine::Get(), TEXT("VFClip="), ClipDir)) { ClipBegin(); }
#endif

	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->SetViewTarget(this);
	}
	Quad = Build({{-50, 0, -50}, {50, 0, -50}, {50, 0, 50}, {-50, 0, 50}}, {{0, 1, 0}, {0, 1, 0}, {0, 1, 0}, {0, 1, 0}}, {{0, 0}, {1, 0}, {1, 1}, {0, 1}}, {0, 1, 2, 0, 2, 3}, nullptr);
	GEngine->Exec(GetWorld(), TEXT("t.MaxFPS 20"));
	GEngine->Exec(GetWorld(), TEXT("DisableAllScreenMessages"));
	SetQuality(Quality);
	if (Port > 0)
	{
		Link = MakeShared<FVFLink>(Port, Token);
	}
	UE_LOG(LogVF, Log, TEXT("director up, port %d"), Port);
}

void AVFDirector::EndPlay(const EEndPlayReason::Type Reason)
{
	Link.Reset();
	Super::EndPlay(Reason);
}

// ---- messages

void AVFDirector::Message(const TArray<uint8>& M)
{
	if (M.Num() < 5)
	{
		return;
	}
	if (M[0] == 2)
	{
		ReadFrame(M.GetData(), M.Num());
		return;
	}
	uint32 N = 0;
	FMemory::Memcpy(&N, M.GetData() + 1, 4);
	if (M[0] == 3) { ReadRoom(M.GetData(), M.Num()); return; }
	if (5 + static_cast<int64>(N) > M.Num())
	{
		return;
	}
	const FUTF8ToTCHAR Text(reinterpret_cast<const ANSICHAR*>(M.GetData() + 5), N);
	TSharedPtr<FJsonObject> J;
	const TSharedRef<TJsonReader<>> R = TJsonReaderFactory<>::Create(FString(Text.Length(), Text.Get()));
	if (FJsonSerializer::Deserialize(R, J) && J.IsValid())
	{
		Json(*J, M.GetData() + 5 + N, M.Num() - 5 - N);
	}
}

void AVFDirector::Json(const FJsonObject& J, const uint8* Data, int64 N)
{
	const FString K = Str(J, TEXT("k"));
	const uint32 Id = static_cast<uint32>(Num(J, TEXT("id")));
	if (RoomJson(K, J, Data, N)) { return; }
	if (K == TEXT("begin")) { Begin(J); }
	else if (K == TEXT("geo")) { Geometry(J, Data, N); }
	else if (K == TEXT("tex")) { Texture(J, Data, N); }
	else if (K == TEXT("mat")) { Material(J); }
	else if (K == TEXT("mesh")) { Mesh(J, Data, N); }
	else if (K == TEXT("char")) { Character(J); }
	else if (K == TEXT("del") || K == TEXT("chardel")) { Remove(Id); }
	else if (K == TEXT("win")) { Window(J); }
	else if (K == TEXT("quality")) { SetQuality(static_cast<int32>(Num(J, TEXT("v"), Quality))); }
	else if (K == TEXT("rain")) { SetRain(Flag(J, TEXT("v"))); }
	else if (K == TEXT("ready"))
	{
		bReady = true;
		RoomPreload();
		if ((NewStand & 1) && Fans.Num() && StandBuild())
		{
			for (const uint32 O : OldObjs) { Remove(O); }
		}
		OldObjs.Empty(); Fans.Empty(); OldGeos.Empty(); Benches.Empty(); Flags.Empty();
		UE_LOG(LogVF, Log, TEXT("scene: %d meshes, %d characters, %d materials"), Objs.Num(), Chars.Num(), Mats.Num());
	}
	else if (K == TEXT("end")) { Clear(); GEngine->ForceGarbageCollection(true); }
#if !UE_BUILD_SHIPPING
	else if (K == TEXT("exec"))
	{
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.Parade"))) { FVFAthlete::Parade = 0; return; }
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.Heads "))) { HeadEvery = FCString::Atof(*Str(J, TEXT("cmd")).Mid(9)); return; }
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.HeadBounds "))) { UVFLead::bShared = FCString::Atoi(*Str(J, TEXT("cmd")).Mid(14)) != 0; return; }
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.Hide ")))
		{
			// what does it cost? 1 people of the new stand, 2 its seats, 4 its walls, 8 characters, 16 the old crowd
			const int32 Bits = FCString::Atoi(*Str(J, TEXT("cmd")).Mid(8));
			for (UStaticMeshComponent* S : StandParts)
			{
				const FString Nm = S->GetStaticMesh() ? S->GetStaticMesh()->GetName() : FString();
				S->SetVisibility(!(Bits & (Nm.StartsWith(TEXT("SM_Fan")) ? 1 : Nm.StartsWith(TEXT("SM_Seat")) ? 2 : 4)));
			}
			for (TPair<uint32, TObjectPtr<UStaticMeshComponent>>& O : Objs) { if (O.Value->IsA<UInstancedStaticMeshComponent>()) { O.Value->SetVisibility(!(Bits & 16)); } }
			for (TPair<uint32, FVFChar>& P : Chars) { P.Value.Lead->SetVisibility(!(Bits & 8) && P.Value.bShown, true); }
			return;
		}
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.Tune "))) { TArray<FString> V; Str(J, TEXT("cmd")).Mid(8).ParseIntoArray(V, TEXT(" ")); for (int32 I = 0; I < FMath::Min(V.Num(), 4); ++I) { Tune[I] = FCString::Atof(*V[I]); } return; }
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.Slide "))) { SlideBy = FCString::Atof(*Str(J, TEXT("cmd")).Mid(9)); return; }
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.Stand "))) { NewStand = FCString::Atoi(*Str(J, TEXT("cmd")).Mid(9)); return; }
		if (Str(J, TEXT("cmd")).StartsWith(TEXT("VF.New "))) { NewWho = FCString::Atoi(*Str(J, TEXT("cmd")).Mid(7)); return; }
		// the viewport first: it owns the screenshot commands, and passes the rest on
		const FString Cmd = Str(J, TEXT("cmd"));
		if (!GEngine->GameViewport || !GEngine->GameViewport->Exec(GetWorld(), *Cmd, *GLog)) { GEngine->Exec(GetWorld(), *Cmd); }
	}
#endif
	else if (K == TEXT("quit")) { FPlatformMisc::RequestExit(false); }
}

void AVFDirector::Clear()
{
	RoomClear();
	TArray<uint32> Ids;
	Objs.GetKeys(Ids);
	for (const uint32 I : Ids) { Remove(I); }
	Ids.Reset();
	Chars.GetKeys(Ids);
	for (const uint32 I : Ids) { Remove(I); }
	for (USceneComponent* C : TArray<USceneComponent*>{Sun, Sky, Air, Clouds, Fog, Post, Dome})
	{
		if (C) { C->DestroyComponent(); }
	}
	for (USpotLightComponent* F : Floods) { F->DestroyComponent(); }
	for (UInstancedStaticMeshComponent* T : Turf) { T->DestroyComponent(); }
	for (UStaticMeshComponent* S : StandParts) { S->DestroyComponent(); }
	StandParts.Empty(); NearParts.Empty(); Benches.Empty(); Flags.Empty(); Fans.Empty(); OldGeos.Empty(); OldObjs.Empty(); NearObj = 0; Board.SetScale3D(FVector::ZeroVector);
	Sun = nullptr; Sky = nullptr; Air = nullptr; Clouds = nullptr; Fog = nullptr; Post = nullptr; Dome = nullptr;
	Floods.Empty(); Turf.Empty(); Geos.Empty(); Texs.Empty(); Mats.Empty(); CrowdMats.Empty(); TexUsers.Empty(); Kinds.Empty(); Corners.Empty(); Scrolls.Empty(); Frames.Empty(); Marks.Empty();
	Nets[0] = Nets[1] = nullptr;
	for (UStaticMeshComponent* S : Drops) { S->DestroyComponent(); }
	Drops.Empty();
	for (FIntPoint& G : GrassAt) { G = FIntPoint(MAX_int32, 0); }
	Blades = -1;
	bClock = bLive = bReady = false;
}

void AVFDirector::Begin(const FJsonObject& J)
{
	Clear();
	bLive = true;
	bNight = Flag(J, TEXT("night"));
	const float Bias = bNight ? 0.55f : 0.75f;
	Gain = FMath::Pow(2.f, -Bias) * 1.15f;
	const TArray<float> S = Nums(J, TEXT("sun"));
	const FVector From = S.Num() == 3 ? Pt(S[0], S[1], S[2]) : FVector(-1, -1, 1);

	Post = Add<UPostProcessComponent>();
	Post->bUnbound = true;
	FPostProcessSettings& P = Post->Settings;
	P.bOverride_AutoExposureMethod = true; P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true; P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true; P.AutoExposureBias = Bias;
	P.bOverride_BloomIntensity = true; P.BloomIntensity = bNight ? 0.62f : 0.3f;
	P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.25f;
	P.bOverride_MotionBlurAmount = true; P.MotionBlurAmount = ClipDir.IsEmpty() ? 0.f : ClipBlur;
	P.bOverride_AmbientOcclusionIntensity = true; P.AmbientOcclusionIntensity = 0.85f;
	P.bOverride_AmbientOcclusionRadius = true; P.AmbientOcclusionRadius = 120;
	P.bOverride_ColorSaturation = true; P.ColorSaturation = FVector4(1, 1, 1, 1.02);
	P.bOverride_ColorContrast = true; P.ColorContrast = FVector4(1, 1, 1, 1.06);
	P.bOverride_DynamicGlobalIlluminationMethod = true; P.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::None;
	P.bOverride_ReflectionMethod = true; P.ReflectionMethod = EReflectionMethod::ScreenSpace;
	Post->RegisterComponent();

	Sun = Add<UDirectionalLightComponent>();
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetWorldRotation((-From).Rotation());
	Sun->SetIntensity(bNight ? 0.05f : 4.6f);
	Sun->SetLightColor(bNight ? FLinearColor(0.55f, 0.68f, 1.f) : FLinearColor(1.f, 0.92f, 0.8f));
	Sun->LightSourceAngle = 0.6f;
	Sun->DynamicShadowDistanceMovableLight = 14000;
	Sun->DynamicShadowCascades = 3;
	Sun->CascadeDistributionExponent = 2.6f;
	Sun->ContactShadowLength = 0.02f;
	Sun->bAtmosphereSunLight = !bNight;
	Sun->SetCastShadows(!bNight);
	Sun->RegisterComponent();

	{
		Dome = Add<UStaticMeshComponent>();
		Dome->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
		Dome->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/VF/M_Sky.M_Sky")));
		Dome->SetWorldScale3D(FVector(-900));
		Dome->SetCastShadow(false);
		Dome->RegisterComponent();
	}
	if (bNight)
	{
		const float X = 105 / 2.f + 36, Z = 68 / 2.f + 34;
		for (const FVector2f C : {FVector2f(1, 1), FVector2f(1, -1), FVector2f(-1, 1), FVector2f(-1, -1)})
		{
			USpotLightComponent* L = Add<USpotLightComponent>();
			L->SetMobility(EComponentMobility::Movable);
			const FVector At = Pt(C.X * X, 52, C.Y * Z);
			L->SetWorldLocation(At);
			L->SetWorldRotation((Pt(C.X * 12, 0, C.Y * 6) - At).Rotation());
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity((C.Y < 0 ? 31000 : 19000) * Tune[0]); // stronger from the camera side: faces and kits get shape, and one shadow leads
			L->SetLightColor(FLinearColor(1.f, 0.985f, 0.965f));
			L->SetShadowBias(0.1f);
			L->SetShadowSlopeBias(0.3f);
			L->SetAttenuationRadius(26000);
			L->SetOuterConeAngle(35);
			L->SetInnerConeAngle(10);
			L->ContactShadowLength = 0.02f;
			L->SetSourceRadius(60);
			L->SetCastShadows(true);
			L->RegisterComponent();
			Floods.Add(L);
		}
	}
	else
	{
		Air = Add<USkyAtmosphereComponent>();
		Air->RegisterComponent();
		Clouds = Add<UVolumetricCloudComponent>();
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst")))
		{
			Clouds->SetMaterial(M);
		}
		Clouds->RegisterComponent();
	}
	Fog = Add<UExponentialHeightFogComponent>();
	Fog->SetFogDensity(bNight ? 0.011f : 0.006f);
	Fog->SetFogInscatteringColor(bNight ? FLinearColor(0.022f, 0.028f, 0.042f) : FLinearColor(0.055f, 0.07f, 0.085f));
	Fog->RegisterComponent();
	Sky = Add<USkyLightComponent>();
	Sky->SetMobility(EComponentMobility::Movable);
	Sky->bRealTimeCapture = true;
	Sky->bLowerHemisphereIsBlack = false;
	Sky->SetIntensity(bNight ? 1.3f * Tune[1] : 2.5f * Tune[3]);
	Sky->SetLightColor(bNight ? FLinearColor::White : FLinearColor(1.f, 0.9f, 0.78f)); // stands and pitch throw warm light back up, which the capture does not see
	Sky->RegisterComponent();

	for (int32 I = 0; I < 3; ++I)
	{
		UInstancedStaticMeshComponent* T = Add<UInstancedStaticMeshComponent>();
		T->SetMobility(EComponentMobility::Movable);
		T->SetCastShadow(false);
		T->bCastContactShadow = false;
		T->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		T->RegisterComponent();
		Turf.Add(T);
	}
	for (int32 I = 0; I < 3; ++I)
	{
		UStaticMeshComponent* Dp = Add<UStaticMeshComponent>();
		Dp->SetMobility(EComponentMobility::Movable);
		Dp->SetCastShadow(false);
		Dp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Dp->SetBoundsScale(100);	// the drops follow the camera inside the material
		Dp->SetTranslucentSortPriority(5);
		Dp->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, I < 2 ? TEXT("/Game/VF/Stadium/M_Rain.M_Rain") : TEXT("/Game/VF/Stadium/M_Splash.M_Splash"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		Dp->SetVisibility(false);
		Dp->RegisterComponent();
		Drops.Add(Dp);
	}
	World(TEXT("Night"), bNight);
	bRain = Flag(J, TEXT("rain"));
	SetQuality(static_cast<int32>(Num(J, TEXT("q"), Quality)));
	SetRain(bRain);
}

void AVFDirector::World(const TCHAR* Name, float V)
{
	if (!Shared) { Shared = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/VF/Stadium/MPC_VF.MPC_VF"), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	if (UMaterialParameterCollectionInstance* I = Shared ? GetWorld()->GetParameterCollectionInstance(Shared) : nullptr) { I->SetScalarParameterValue(Name, V); }
}

// Rain can start and stop at any moment. Only the picture: nothing in the match knows about it
void AVFDirector::SetRain(bool bOn)
{
	bRain = bOn;
	World(TEXT("Wet"), bOn);
	if (!Sun) { return; }
	if (!bNight)
	{
		// the sun behind cloud: weak, white, with hardly a shadow
		Sun->SetIntensity(bOn ? 0.75f : 4.6f);
		Sun->SetLightColor(bOn ? FLinearColor(0.9f, 0.96f, 1.f) : FLinearColor(1.f, 0.92f, 0.8f));
		Sun->SetShadowAmount(bOn ? 0.55f : 1.f);
		Sun->LightSourceAngle = bOn ? 6.f : 0.6f;
		Air->SetVisibility(!bOn);
		Clouds->SetVisibility(!bOn);
		SkyFull = bOn ? 0.8f : 2.5f * Tune[3];
		if (SkyWake < 0) { Sky->SetIntensity(SkyFull); }
		Sky->SetLightColor(bOn ? FLinearColor(0.97f, 1.f, 1.f) : FLinearColor(1.f, 0.9f, 0.78f));
	}
	if (Dome)
	{
		Dome->SetVisibility(bNight || bOn);
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, bOn ? TEXT("/Game/VF/Stadium/M_Overcast.M_Overcast") : TEXT("/Game/VF/M_Sky.M_Sky"), nullptr, LOAD_NoWarn | LOAD_Quiet)) { Dome->SetMaterial(0, M); }
	}
	Fog->SetFogDensity((bNight ? 0.011f : 0.006f) * (bOn ? 2.6f : 1.f));
	Fog->SetFogInscatteringColor(bOn ? (bNight ? FLinearColor(0.05f, 0.058f, 0.07f) : FLinearColor(0.30f, 0.33f, 0.36f)) : bNight ? FLinearColor(0.022f, 0.028f, 0.042f) : FLinearColor(0.055f, 0.07f, 0.085f));
	for (int32 I = 0; I < Drops.Num(); ++I)
	{
		if (bOn && !Drops[I]->GetStaticMesh())
		{
			const float Part = Quality == 0 ? 0.35f : Quality == 1 ? 0.6f : 1.f;
			UMaterialInterface* M = Drops[I]->GetMaterial(0);
			Drops[I]->SetStaticMesh(RainMesh(static_cast<int32>((I == 0 ? 7000 : I == 1 ? 26000 : 2600) * Part), I == 0 ? 1600.f : I == 1 ? 9000.f : 1800.f, 31 + I));
			Drops[I]->SetMaterial(0, M);
		}
		Drops[I]->SetVisibility(bOn && (I < 2 || Quality > 0));
	}
}

// The picture stays complete at every level: only its fineness changes. Works before, during and between matches
void AVFDirector::SetQuality(int32 Q)
{
	Quality = FMath::Clamp(Q, 0, 3);
	const auto Pick = [this](float Light, float Medium, float High, float Best) { return Quality == 0 ? Light : Quality == 1 ? Medium : Quality == 2 ? High : Best; };
	CVar(TEXT("r.ScreenPercentage"), Pick(58, 67, 74, 86));
	// the history of the picture was twice as wide and high as the screen at levels 2 and 3: 4.5 ms of 16, the dearest single thing there was
	CVar(TEXT("r.TSR.History.ScreenPercentage"), Pick(100, 100, 100, 100)); // 140 at the best level cost about 1.7 ms and looked the same (29 Dec, coach camera, night)
	CVar(TEXT("r.TSR.History.UpdateQuality"), Pick(1, 2, 2, 3));
	CVar(TEXT("r.GTAO.Downsample"), Pick(1, 1, 1, 0));
	CVar(TEXT("r.Shadow.MaxResolution"), Pick(2048, 2048, 2048, 2048));
	CVar(TEXT("r.Shadow.MaxCSMResolution"), Pick(1024, 1024, 2048, 2048));
	CVar(TEXT("r.Shadow.CSM.MaxCascades"), Pick(2, 3, 3, 3));
	CVar(TEXT("r.ShadowQuality"), Pick(2, 3, 5, 5));
	CVar(TEXT("r.ContactShadows"), Pick(0, 1, 1, 1));
	CVar(TEXT("r.AmbientOcclusionLevels"), Pick(0, -1, -1, -1));
	CVar(TEXT("r.SSR.Quality"), Pick(0, 0, 1, 2));
	for (int32 I = 0; I < Floods.Num(); ++I)
	{
		Floods[I]->SetCastShadows(Quality > 0 || Floods[I]->GetComponentLocation().Y < 0); // light: only the two leading floods throw shadows
	}
	// three layers of blades on top of one another: everywhere, around the camera, right before it. Blades per square metre
	const float Thick = Pick(0, 0.35f, 0.6f, 1);
	const float Much[3] = {1700, 6500, 17000};
	for (int32 I = 0; I < Turf.Num() && Thick > 0; ++I)
	{
		const float Size = I == 2 ? 50 : 100;
		Turf[I]->SetStaticMesh(GrassPatch(I, FMath::RoundToInt(Much[I] * Thick * Size * Size / 10000), Size, 7 + I));
	}
	for (UStaticMeshComponent* S : Drops) { S->SetStaticMesh(nullptr); }
	if (bRain && Drops.Num()) { SetRain(true); }
	UE_LOG(LogVF, Log, TEXT("quality %d"), Quality);
}

// ---- meshes, textures and materials

UStaticMesh* AVFDirector::Build(const TArray<FVector3f>& P, const TArray<FVector3f>& N, const TArray<FVector2f>& U, const TArray<uint32>& I, UMaterialInterface* Mat, const TArray<FVector2f>* U1)
{
	return BuildFrom(Pack(P, N, U, I, U1), Mat);
}

TUniquePtr<FStaticMeshRenderData> AVFDirector::Pack(const TArray<FVector3f>& P, const TArray<FVector3f>& N, const TArray<FVector2f>& U, const TArray<uint32>& I, const TArray<FVector2f>* U1)
{
	TArray<uint32> Ix;
	Ix.Reserve(I.Num());
	for (int32 T = 0; T + 2 < I.Num(); T += 3) { if (I[T] != I[T + 1] && I[T + 1] != I[T + 2] && I[T] != I[T + 2]) { Ix.Append(&I[T], 3); } }
	if (!P.Num() || !Ix.Num()) { return nullptr; }
	TUniquePtr<FStaticMeshRenderData> D = MakeUnique<FStaticMeshRenderData>();
	D->AllocateLODResources(1);
	FStaticMeshLODResources& L = D->LODResources[0];
	L.VertexBuffers.PositionVertexBuffer.Init(P);
	L.VertexBuffers.StaticMeshVertexBuffer.Init(P.Num(), U1 ? 2 : 1);
	L.VertexBuffers.ColorVertexBuffer.InitFromSingleColor(FColor::White, P.Num());
	FBox3f Box(ForceInit);
	for (int32 V = 0; V < P.Num(); ++V)
	{
		const FVector3f Nn = N.IsValidIndex(V) ? N[V].GetSafeNormal(UE_SMALL_NUMBER, FVector3f::UpVector) : FVector3f::UpVector;
		const FVector3f Tx = FVector3f::CrossProduct(FMath::Abs(Nn.Z) < 0.9f ? FVector3f::UpVector : FVector3f::ForwardVector, Nn).GetSafeNormal();
		L.VertexBuffers.StaticMeshVertexBuffer.SetVertexTangents(V, Tx, FVector3f::CrossProduct(Nn, Tx).GetSafeNormal(), Nn);
		L.VertexBuffers.StaticMeshVertexBuffer.SetVertexUV(V, 0, U.IsValidIndex(V) ? U[V] : FVector2f::ZeroVector);
		if (U1) { L.VertexBuffers.StaticMeshVertexBuffer.SetVertexUV(V, 1, (*U1)[V]); }
		Box += P[V];
	}
	FStaticMeshSection& S = L.Sections.AddDefaulted_GetRef();
	S.MaterialIndex = 0;
	S.FirstIndex = 0;
	S.NumTriangles = Ix.Num() / 3;
	S.MinVertexIndex = 0;
	S.MaxVertexIndex = P.Num() - 1;
	S.bEnableCollision = false;
	S.bCastShadow = true;
	L.IndexBuffer.SetIndices(Ix, P.Num() > MAX_uint16 ? EIndexBufferStride::Force32Bit : EIndexBufferStride::Force16Bit);
	L.bHasColorVertexData = true;
	double R = 0;
	for (const FVector3f& V : P) { R = FMath::Max(R, static_cast<double>((V - Box.GetCenter()).SizeSquared())); }
	D->Bounds = FBoxSphereBounds(FVector(Box.GetCenter()), FVector(Box.GetExtent()), FMath::Sqrt(R));
	D->ScreenSize[0].Default = 1;
	return D;
}

UStaticMesh* AVFDirector::BuildFrom(TUniquePtr<FStaticMeshRenderData>&& D, UMaterialInterface* Mat)
{
	if (!D) { return nullptr; }
	UStaticMesh* M = NewObject<UStaticMesh>(this);
#if WITH_EDITORONLY_DATA
	M->GetStaticMaterials().Add(FStaticMaterial(Mat, TEXT("M"), TEXT("M")));
#else
	M->GetStaticMaterials().Add(FStaticMaterial(Mat, TEXT("M")));	// the packed game has no imported slot name
	M->GetStaticMaterials().Last().UVChannelData = FMeshUVChannelInfo(1.f);	// nobody fills it in there, and asking for it stops the game with a report
#endif
	M->NeverStream = true;
	M->bDoFastBuild = true;
	M->bSupportRayTracing = false;
	M->SetRenderData(MoveTemp(D));
	M->InitResources();
	M->CalculateExtendedBounds();
	M->CreateBodySetup();
	M->GetBodySetup()->InvalidatePhysicsData();
	return M;
}

void AVFDirector::Geometry(const FJsonObject& J, const uint8* D, int64 Size)
{
	const int32 N = static_cast<int32>(Num(J, TEXT("n"))), Ni = static_cast<int32>(Num(J, TEXT("ni")));
	const bool bUv = Flag(J, TEXT("uv"));
	if (N <= 0 || Ni <= 0 || Size < static_cast<int64>(N) * (bUv ? 32 : 24) + static_cast<int64>(Ni) * 4)
	{
		return;
	}
	TArray<float> F;
	F.SetNumUninitialized(N * (bUv ? 8 : 6));
	FMemory::Memcpy(F.GetData(), D, F.Num() * 4);
	TArray<FVector3f> P, Nr;
	TArray<FVector2f> U;
	TArray<uint32> I;
	P.Reserve(N); Nr.Reserve(N);
	for (int32 K = 0; K < N; ++K)
	{
		P.Add(FVector3f(F[K * 3], F[K * 3 + 2], F[K * 3 + 1]) * 100.f);
		const float* Q = &F[(N + K) * 3];
		Nr.Add(FVector3f(Q[0], Q[2], Q[1]));
		if (bUv)
		{
			U.Add(FVector2f(F[N * 6 + K * 2], F[N * 6 + K * 2 + 1]));
		}
	}
	I.SetNumUninitialized(Ni);
	FMemory::Memcpy(I.GetData(), D + F.Num() * 4, static_cast<int64>(Ni) * 4);
	for (const uint32 X : I)
	{
		if (X >= static_cast<uint32>(N))
		{
			return;
		}
	}
	const uint32 GeoId = static_cast<uint32>(Num(J, TEXT("id")));
	Geos.Add(GeoId, Build(P, Nr, U, I, nullptr));
	if (N <= 64) { Corners.Add(GeoId, P); }
	if ((NewStand & 1) && StandOld(P)) { OldGeos.Add(GeoId); }
}

// Boards and the scoreboard arrive only 64 to 224 pixels high. Enlarged four times with steeper edges their letters stay clean up close
static FImage Enlarge(const FImage& S)
{
	constexpr int32 Z = 4;
	const int32 W = S.SizeX, H = S.SizeY;
	FImage Out;
	Out.Init(W * Z, H * Z, ERawImageFormat::BGRA8, EGammaSpace::sRGB);
	const uint8* A = reinterpret_cast<const uint8*>(S.AsBGRA8().GetData());
	uint8* B = reinterpret_cast<uint8*>(Out.AsBGRA8().GetData());
	float Wt[Z][4];
	for (int32 K = 0; K < Z; ++K)
	{
		const float T = (K + 0.5f) / Z + (K < Z / 2 ? 0.5f : -0.5f);
		Wt[K][0] = ((-0.5f * T + 1) * T - 0.5f) * T;
		Wt[K][1] = (1.5f * T - 2.5f) * T * T + 1;
		Wt[K][2] = ((-1.5f * T + 2) * T + 0.5f) * T;
		Wt[K][3] = (0.5f * T - 0.5f) * T * T;
	}
	ParallelFor(H * Z, [&](int32 Y)
	{
		const int32 Sy = Y / Z - (Y % Z < Z / 2 ? 1 : 0);
		const uint8* Row[4];
		for (int32 K = 0; K < 4; ++K) { Row[K] = A + FMath::Clamp(Sy + K - 1, 0, H - 1) * static_cast<int64>(W) * 4; }
		uint8* Dst = B + Y * static_cast<int64>(W * Z) * 4;
		for (int32 X = 0; X < W * Z; ++X, Dst += 4)
		{
			const int32 Sx = X / Z - (X % Z < Z / 2 ? 1 : 0);
			int32 At[4];
			for (int32 K = 0; K < 4; ++K) { At[K] = FMath::Clamp(Sx + K - 1, 0, W - 1) * 4; }
			for (int32 Ch = 0; Ch < 4; ++Ch)
			{
				float V = 0, Lo = 255, Hi = 0;
				for (int32 J = 0; J < 4; ++J)
				{
					for (int32 K = 0; K < 4; ++K)
					{
						const float Q = Row[J][At[K] + Ch];
						V += Q * Wt[Y % Z][J] * Wt[X % Z][K];
						Lo = FMath::Min(Lo, Q);
						Hi = FMath::Max(Hi, Q);
					}
				}
				if (Hi > Lo) { V = Lo + (Hi - Lo) * FMath::Clamp(((V - Lo) / (Hi - Lo) - 0.5f) * 2.2f + 0.5f, 0.f, 1.f); }
				Dst[Ch] = static_cast<uint8>(FMath::Clamp(FMath::RoundToInt(V), 0, 255));
			}
		}
	});
	return Out;
}

void AVFDirector::Texture(const FJsonObject& J, const uint8* D, int64 Size)
{
	const uint32 Id = static_cast<uint32>(Num(J, TEXT("id")));
	FImage Img;
	if (Size <= 0 || !FImageUtils::DecompressImage(D, Size, Img))
	{
		UE_LOG(LogVF, Warning, TEXT("texture %u did not decode"), Id);
		return;
	}
	Img.ChangeFormat(ERawImageFormat::BGRA8, EGammaSpace::sRGB);
	if (RoomId(Id) && Img.SizeX == 512 && Img.SizeY == 544) { const TArrayView64<const FColor> A = Img.AsBGRA8(); RoomShirts.Add(Id, TArray<FColor>(A.GetData(), static_cast<int32>(A.Num()))); }
	if (Img.SizeX == 1024 && Img.SizeY == 1024)
	{
		// perhaps a shirt: keep the back panel for the new players
		TArray<FColor>& Mk = Marks.FindOrAdd(Id);
		Mk.SetNumUninitialized(FVFAthlete::CropW * FVFAthlete::CropH);
		const TArrayView64<const FColor> Src = Img.AsBGRA8();
		for (int32 Y = 0; Y < FVFAthlete::CropH; ++Y)
		{
			FMemory::Memcpy(&Mk[Y * FVFAthlete::CropW], &Src[(Y + FVFAthlete::CropY) * 1024 + FVFAthlete::CropX], FVFAthlete::CropW * sizeof(FColor));
		}
		for (TPair<uint32, FVFChar>& C : Chars) { if (C.Value.bNew && C.Value.New.MapId == Id) { C.Value.New.SetMark(Mk); } }
	}
	if (Img.SizeX >= 512 && Img.SizeX <= 4096 && Img.SizeY <= 256 && Img.SizeX >= Img.SizeY * 2)
	{
		Img = Enlarge(Img);
	}
	// a transient texture has only the mips we give it, and without them a pitch or a shirt shimmers from far away
	TArray<FImage> Mips;
	Mips.Add(MoveTemp(Img));
	while (FMath::Max(Mips.Last().SizeX, Mips.Last().SizeY) > 4 && FMath::Min(Mips.Last().SizeX, Mips.Last().SizeY) > 1)
	{
		const FImage& S = Mips.Last();
		FImage Half;
		Half.Init(S.SizeX / 2, S.SizeY / 2, ERawImageFormat::BGRA8, EGammaSpace::sRGB);
		const TArrayView64<const FColor> A = S.AsBGRA8();
		const TArrayView64<FColor> B = Half.AsBGRA8();
		ParallelFor(Half.SizeY, [&](int32 Y)
		{
			for (int32 X = 0; X < Half.SizeX; ++X)
			{
				const FColor C[4] = {A[(Y * 2) * static_cast<int64>(S.SizeX) + X * 2], A[(Y * 2) * static_cast<int64>(S.SizeX) + X * 2 + 1], A[(Y * 2 + 1) * static_cast<int64>(S.SizeX) + X * 2], A[(Y * 2 + 1) * static_cast<int64>(S.SizeX) + X * 2 + 1]};
				B[Y * static_cast<int64>(Half.SizeX) + X] = FColor((C[0].R + C[1].R + C[2].R + C[3].R + 2) / 4, (C[0].G + C[1].G + C[2].G + C[3].G + 2) / 4, (C[0].B + C[1].B + C[2].B + C[3].B + 2) / 4, (C[0].A + C[1].A + C[2].A + C[3].A + 2) / 4);
			}
		}, Half.SizeY < 64 ? EParallelForFlags::ForceSingleThread : EParallelForFlags::None);
		Mips.Add(MoveTemp(Half));
	}
	UTexture2D* T = UTexture2D::CreateTransient(Mips[0].SizeX, Mips[0].SizeY, PF_B8G8R8A8);
	if (!T)
	{
		return;
	}
	T->SRGB = true;
	T->NeverStream = true;
	T->Filter = TF_Default; // the texture group: anisotropic, so that boards and lines stay sharp at a flat angle
	T->LODGroup = TEXTUREGROUP_World;
	T->AddressX = T->AddressY = Flag(J, TEXT("rep")) ? TA_Wrap : TA_Clamp;
	FTexturePlatformData* PD = T->GetPlatformData();
	for (int32 K = 0; K < Mips.Num(); ++K)
	{
		if (K > 0)
		{
			FTexture2DMipMap* Mip = new FTexture2DMipMap(Mips[K].SizeX, Mips[K].SizeY, 1);
			PD->Mips.Add(Mip);
		}
		FTexture2DMipMap& Mip = PD->Mips[K];
		Mip.BulkData.Lock(LOCK_READ_WRITE);
		void* Dst = Mip.BulkData.Realloc(Mips[K].RawData.Num());
		FMemory::Memcpy(Dst, Mips[K].RawData.GetData(), Mips[K].RawData.Num());
		Mip.BulkData.Unlock();
	}
	T->UpdateResource();
	Texs.Add(Id, T);
	TArray<uint32> Users;
	TexUsers.MultiFind(Id, Users);
	for (const uint32 M : Users)
	{
		if (UMaterialInstanceDynamic* X = Mid(M))
		{
			X->SetTextureParameterValue(TEXT("Map"), T);
		}
	}
}

UMaterialInstanceDynamic* AVFDirector::Mid(uint32 Id)
{
	const TObjectPtr<UMaterialInstanceDynamic>* M = Mats.Find(Id);
	return M ? M->Get() : nullptr;
}

UTexture2D* AVFDirector::Tex(uint32 Id)
{
	const TObjectPtr<UTexture2D>* T = Texs.Find(Id);
	return T ? T->Get() : nullptr;
}

UStaticMesh* AVFDirector::NetMesh(const TArray<FVector3f>& In)
{
	// the outline of one side, from the crossbar over the back down to the ground
	float Side = 0;
	for (const FVector3f& V : In) { Side = FMath::Max(Side, V.Y); }
	TArray<FVector2f> Line; // depth, height
	for (const FVector3f& V : In)
	{
		if (V.Y < Side - 1 || (FMath::Abs(V.X) < 1 && V.Z < 1)) { continue; }
		if (!Line.ContainsByPredicate([&V](const FVector2f& Q) { return FMath::Abs(Q.X - V.X) < 1 && FMath::Abs(Q.Y - V.Z) < 1; })) { Line.Add(FVector2f(V.X, V.Z)); }
	}
	Line.Sort([](const FVector2f& A, const FVector2f& B) { return FMath::Abs(A.X) < FMath::Abs(B.X); });
	if (Line.Num() < 3 || Side < 100 || FMath::Abs(Line[0].X) > 1 || Line.Last().Y > 5) { return nullptr; }
	TArray<FVector2f> Fine = {Line[0]};
	for (int32 K = 1; K < Line.Num(); ++K)
	{
		const int32 Steps = FMath::Max(1, FMath::CeilToInt((Line[K] - Line[K - 1]).Size() / 18));
		for (int32 S = 1; S <= Steps; ++S) { Fine.Add(FMath::Lerp(Line[K - 1], Line[K], static_cast<float>(S) / Steps)); }
	}
	constexpr float Mesh = 52.3f; // cm of net in one picture, the same everywhere
	constexpr int32 Across = 40, Deep = 10;
	TArray<FVector3f> P, Nr;
	TArray<FVector2f> U;
	TArray<uint32> I;
	const auto Sheet = [&](int32 Wide, TFunctionRef<void(int32, int32)> Put)
	{
		const uint32 K0 = P.Num();
		for (int32 R = 0; R < Fine.Num(); ++R) { for (int32 X = 0; X <= Wide; ++X) { Put(R, X); } }
		for (int32 R = 0; R + 1 < Fine.Num(); ++R) { for (int32 X = 0; X < Wide; ++X) { const uint32 K = K0 + R * (Wide + 1) + X; I.Append({K, K + 1, K + Wide + 1, K + 1, K + Wide + 2, K + Wide + 1}); } }
	};
	float Run = 0;
	Sheet(Across, [&](int32 R, int32 X)
	{
		if (R && !X) { Run += (Fine[R] - Fine[R - 1]).Size(); }
		const float Y = FMath::Lerp(-Side, Side, static_cast<float>(X) / Across);
		P.Add(FVector3f(Fine[R].X, Y, Fine[R].Y)); Nr.Add(FVector3f(0, 0, 1)); U.Add(FVector2f(Y, Run) / Mesh);
	});
	for (const float Sg : {-1.f, 1.f})
	{
		Sheet(Deep, [&](int32 R, int32 X)
		{
			const float D = Fine[R].X * X / Deep;
			P.Add(FVector3f(D, Sg * Side, Fine[R].Y)); Nr.Add(FVector3f(0, Sg, 0)); U.Add(FVector2f(D, Fine[R].Y) / Mesh);
		});
	}
	return Build(P, Nr, U, I, nullptr);
}

void AVFDirector::Material(const FJsonObject& J)
{
	const uint32 Id = static_cast<uint32>(Num(J, TEXT("id")));
	const FString Kind = Str(J, TEXT("kind")), Blend = Str(J, TEXT("bl"));
	static const TMap<FString, FString> Of = {{TEXT("pitch"), TEXT("M_Pitch")}, {TEXT("crowd"), TEXT("M_Crowd")}, {TEXT("flag"), TEXT("M_Flag")}, {TEXT("net"), TEXT("M_Net")}, {TEXT("skin"), TEXT("M_Skin")}, {TEXT("cloth"), TEXT("M_Cloth")}, {TEXT("hair"), TEXT("M_Hair")}, {TEXT("brow"), TEXT("M_Hair")}, {TEXT("eye"), TEXT("M_Eye")}};
	const FString* Named = Of.Find(Kind);
	const bool bTurf = (NewStand & 2) && Kind == TEXT("pitch") && LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/VF/Stadium/M_Turf.M_Turf"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	const bool bFlag = (NewStand & 1) && Kind == TEXT("flag") && LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/VF/Stadium/M_Flag.M_Flag"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	const FString Name = bFlag ? TEXT("Stadium/M_Flag") : bTurf ? TEXT("Stadium/M_Turf") : Named ? *Named : Blend == TEXT("add") ? TEXT("M_Add") : Blend != TEXT("opaque") ? TEXT("M_Alpha") : Kind == TEXT("unlit") ? TEXT("M_Unlit") : TEXT("M_Std");
	UMaterialInstanceDynamic* M = Mid(Id);
	if (!M)
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/VF/%s.%s"), *Name, *FPaths::GetCleanFilename(Name)));
		if (!Base)
		{
			UE_LOG(LogVF, Error, TEXT("missing material %s"), *Name);
			return;
		}
		M = UMaterialInstanceDynamic::Create(Base, this);
		Mats.Add(Id, M);
	}
	const TArray<float> C = Nums(J, TEXT("c")), Uv = Nums(J, TEXT("uv")), E = Nums(J, TEXT("e")), H = Nums(J, TEXT("hair")), G = Nums(J, TEXT("glove"));
	if (C.Num() == 3) { M->SetVectorParameterValue(TEXT("Color"), FLinearColor(C[0], C[1], C[2])); }
	if (Uv.Num() == 4) { M->SetVectorParameterValue(TEXT("UV"), FLinearColor(Uv[0], Uv[1], Uv[2], Uv[3])); }
	if (E.Num() == 3) { M->SetVectorParameterValue(TEXT("Emis"), FLinearColor(E[0], E[1], E[2])); }
	if (H.Num() == 3) { M->SetVectorParameterValue(TEXT("Hair"), FLinearColor(H[0], H[1], H[2])); }
	if (G.Num() == 3) { M->SetVectorParameterValue(TEXT("Glove"), FLinearColor(G[0], G[1], G[2], 1)); }
	if (Kind != TEXT("pitch")) { M->SetScalarParameterValue(TEXT("Rough"), Num(J, TEXT("r"), 0.9)); }
	M->SetScalarParameterValue(TEXT("Metal"), Num(J, TEXT("mt")));
	M->SetScalarParameterValue(TEXT("Op"), Num(J, TEXT("op"), 1));
	M->SetScalarParameterValue(TEXT("Scroll"), Num(J, TEXT("scroll")));
	if (const float Sc = Num(J, TEXT("scroll")); Sc != 0)
	{
		const TArray<float> Span = Nums(J, TEXT("uv"));
		Scrolls.Add(Id, Sc / (Span.Num() && Span[0] != 0 ? Span[0] : 1));
	}
	M->SetScalarParameterValue(TEXT("Beard"), Num(J, TEXT("beard")));
	M->SetScalarParameterValue(TEXT("Scalp"), Num(J, TEXT("scalp"), 1));
	M->SetScalarParameterValue(TEXT("Gain"), Gain);
	if (Kind == TEXT("pitch"))
	{
		FLinearColor A = FLinearColor(FColor::FromHex(bNight ? TEXT("537a42") : TEXT("5b7b45"))), B = FLinearColor(FColor::FromHex(bNight ? TEXT("3a5b30") : TEXT("416236")));
		UMaterialInstanceDynamic* Gr = UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr, bTurf ? TEXT("/Game/VF/Stadium/M_Blade.M_Blade") : TEXT("/Game/VF/M_Grass.M_Grass")), this);
		const uint32 GrId = Id | 0x40000000u;
		Mats.Add(GrId, Gr);
		TexUsers.AddUnique(static_cast<uint32>(Num(J, TEXT("map"))), GrId);
		if (bTurf)
		{
			A = bNight ? FLinearColor(0.042f, 0.080f, 0.026f) : FLinearColor(0.039f, 0.077f, 0.026f);
			B = bNight ? FLinearColor(0.054f, 0.094f, 0.031f) : FLinearColor(0.050f, 0.090f, 0.031f);
		}
		if (bNight) { A = A * FLinearColor(0.93f * Tune[2], Tune[2], Tune[2]); B = B * FLinearColor(0.93f * Tune[2], Tune[2], Tune[2]); }
		for (UMaterialInstanceDynamic* X : {M, Gr})
		{
			X->SetVectorParameterValue(TEXT("GrassA"), A);
			X->SetVectorParameterValue(TEXT("GrassB"), B);
		}
		for (UInstancedStaticMeshComponent* T : Turf) { T->SetMaterial(0, Gr); }
	}
	if (Kind == TEXT("crowd") || Kind == TEXT("flag")) { CrowdMats.AddUnique(M); }
	if (const uint32 Map = static_cast<uint32>(Num(J, TEXT("map"))))
	{
		TexUsers.AddUnique(Map, Id);
		if (UTexture2D* T = Tex(Map)) { M->SetTextureParameterValue(TEXT("Map"), T); }
	}
	Kinds.Add(Id, Kind);
	if (Kind == TEXT("cloth")) { ClothMap.Add(Id, static_cast<uint32>(Num(J, TEXT("map")))); }
}

void AVFDirector::Mesh(const FJsonObject& J, const uint8* D, int64 Size)
{
	const uint32 Id = static_cast<uint32>(Num(J, TEXT("id"))), MatId = static_cast<uint32>(Num(J, TEXT("mat")));
	const bool bSprite = Flag(J, TEXT("sprite"));
	const TObjectPtr<UStaticMesh>* G = Geos.Find(static_cast<uint32>(Num(J, TEXT("geo"))));
	UStaticMesh* Src = bSprite ? Quad.Get() : G ? G->Get() : nullptr;
	const TArray<float> E = Nums(J, TEXT("m"));
	if (!Src || E.Num() != 16)
	{
		return;
	}
	const FString Kind = Kinds.FindRef(MatId);
	const int32 N = static_cast<int32>(Num(J, TEXT("inst")));
	UStaticMeshComponent* C;
	bool bBall = false;
	if (N > 0)
	{
		if (Size < static_cast<int64>(N) * 80)
		{
			return;
		}
		UInstancedStaticMeshComponent* IC = Add<UInstancedStaticMeshComponent>();
		TArray<float> F;
		F.SetNumUninitialized(N * 20);
		FMemory::Memcpy(F.GetData(), D, F.Num() * 4);
		TArray<FTransform> X;
		TArray<float> Data;
		X.Reserve(N);
		FRandomStream Rnd(Id);
		for (int32 K = 0; K < N; ++K)
		{
			X.Add(Xf(&F[K * 16]));
			const float* Col = &F[N * 16 + K * 3];
			Data.Append({Col[0], Col[1], Col[2], F[N * 19 + K], Rnd.FRand()});
		}
		if ((NewStand & 1) && Kind == TEXT("crowd"))
		{
			// real people take the places of these cards as soon as the whole scene is here
			for (int32 K = 0; K < N; ++K) { FVFFan& Q = Fans.AddDefaulted_GetRef(); Q.X = X[K]; FMemory::Memcpy(Q.C, &Data[K * 5], sizeof(Q.C)); }
			OldObjs.Add(Id);
		}
		if ((NewStand & 1) && Kind == TEXT("flag")) { Flags.Append(X); }
		IC->SetStaticMesh(Src);
		IC->NumCustomDataFloats = 5;
		IC->PreAllocateInstancesMemory(X.Num());
		IC->AddInstances(X, false, false);
		for (int32 K = 0; K < X.Num(); ++K)
		{
			IC->SetCustomData(K, MakeArrayView(&Data[K * 5], 5), false);
		}
		C = IC;
	}
	else
	{
		C = Add<UStaticMeshComponent>();
		C->SetStaticMesh(Src);
		if ((NewStand & 1) && (Kind == TEXT("std") || Kind == TEXT("unlit")) && !bSprite)
		{
			const FTransform T = Xf(E.GetData());
			const FVector At = T.GetLocation(), Half = Src->GetBounds().BoxExtent;
			const bool bEdge = Kind == TEXT("unlit") && At.Z > 2600 && At.Z < 3000 && FMath::IsNearlyEqual(FMath::Abs(At.X), 5550.0, 60.0) && FMath::Abs(At.Y) > 3500; // the coloured roof edge of a corner
			if (bEdge || (At.IsNearlyZero(1) && OldGeos.Contains(static_cast<uint32>(Num(J, TEXT("geo"))))))
			{
				OldObjs.Add(Id);
				if (bEdge) { if (const UMaterialInstanceDynamic* B = Mid(MatId)) { B->GetVectorParameterValue(FName(TEXT("Color")), BandColor); } }
				const FBox Bx = Src->GetBoundingBox();
				if (Bx.Max.Y < -4300 && Bx.Max.Y - Bx.Min.Y > 2000 && FMath::Abs(Bx.Min.X) < 5800 && !NearObj) { NearObj = Id; }
			}
			else if (Kind == TEXT("std") && At.Z < 1 && At.Y < -3900 && Half.X > 500 && Half.X < 560 && Half.Y < 40 && Half.Z < 60)
			{
				FVFBench& B = Benches.AddDefaulted_GetRef();
				B.At = At;
				if (const UMaterialInstanceDynamic* Bm = Mid(MatId)) { Bm->GetVectorParameterValue(FName(TEXT("Color")), B.Color); }
				OldObjs.Add(Id);
			}
			else if (Kind == TEXT("std") && At.Z < 100 && At.Y < -3900 && At.Y > -4100 && FMath::Max(Half.X, FMath::Max(Half.Y, Half.Z)) > 540 && FMath::Max(Half.X, FMath::Max(Half.Y, Half.Z)) < 570) { OldObjs.Add(Id); } // the frame and the glass of a dugout: new ones are built around the seats
			else if (Kind == TEXT("std") && At.Z > 1500 && Half.X > 500 && Half.X < 900 && Half.Z > 200 && Half.Z < 500 && Half.Y < 60) { Board = T; }
			else if (Kind == TEXT("std") && FMath::Abs(Half.X - 11) < 1.5 && FMath::Abs(Half.Y - 11) < 1.5 && FMath::Abs(Half.Z - 11) < 1.5) { bBall = true; }
		}
	}
	C->SetMobility(EComponentMobility::Movable);
	C->SetWorldTransform(Xf(E.GetData()));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(Flag(J, TEXT("cast")) && Kind != TEXT("crowd") && Kind != TEXT("pitch") && !bSprite);
	if (bNight && C->CalcBounds(C->GetComponentTransform()).GetBox().Max.Z > 800)
	{
		// the floodlights stand outside the roof, and its shadow would leave only an oval in the middle of the pitch lit
		C->SetCastShadow(false);
	}
	UMaterialInstanceDynamic* M = Mid(MatId);
	if (M && Flag(J, TEXT("top")))
	{
		if (UMaterialInterface* Top = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/VF/M_Top.M_Top")))
		{
			UMaterialInstanceDynamic* Mt = UMaterialInstanceDynamic::Create(Top, this);
			Mt->CopyParameterOverrides(M);
			Mats.Add(MatId, Mt);
			M = Mt;
		}
		C->SetTranslucentSortPriority(20);
	}
	if (bBall)
	{
		if (UMaterialInterface* B = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/VF/Stadium/M_Ball.M_Ball"), nullptr, LOAD_NoWarn | LOAD_Quiet)) { M = UMaterialInstanceDynamic::Create(B, this); C->SetStaticMesh(BallMesh(Src->GetBounds().BoxExtent.Z)); }
	}
	if (M) { C->SetMaterial(0, M); }
	if (Kind == TEXT("net") && M)
	{
		if (const TArray<FVector3f>* Cn = Corners.Find(static_cast<uint32>(Num(J, TEXT("geo"))))) { if (UStaticMesh* Fine = NetMesh(*Cn)) { C->SetStaticMesh(Fine); C->SetMaterial(0, M); } }
		const int32 K = FMath::Clamp(static_cast<int32>(Num(J, TEXT("net"))), 0, 1);
		Nets[K] = M;
		M->SetScalarParameterValue(TEXT("GoalX"), K ? 5250 : -5250);
	}
	if (const float* Sc = M ? Scrolls.Find(MatId) : nullptr; Sc && N <= 0)
	{
		// how fast the picture travels over the board, in the world: see Slide in setup.py
		M->SetVectorParameterValue(TEXT("Slide"), FLinearColor(C->GetComponentTransform().TransformVector(FVector(*Sc * SlideBy * Src->GetBounds().BoxExtent.X * 2, 0, 0))));
	}
	if (N <= 0 && !bSprite && !bBall && C->GetStaticMesh()->GetBounds().BoxExtent.GetMin() < 1)
	{
		// a flat board right before a wall: seen from afar the engine took it for hidden behind the wall, and the whole board was gone for a while
		UStaticMesh* Flat = C->GetStaticMesh();
		Flat->SetPositiveBoundsExtension(FVector(12)); Flat->SetNegativeBoundsExtension(FVector(12));
		Flat->CalculateExtendedBounds();
	}
	C->RegisterComponent();
	Objs.Add(Id, C);
}

void AVFDirector::Character(const FJsonObject& J)
{
	const uint32 Id = static_cast<uint32>(Num(J, TEXT("id")));
	const TArray<TSharedPtr<FJsonValue>>* A;
	if (!J.TryGetArrayField(TEXT("parts"), A))
	{
		return;
	}
	FVFChar C;
	const FString Part = Str(J, TEXT("role"));
	const TSharedPtr<FJsonObject>* Who;
	const int32 Staff = Part == TEXT("coach") ? 2 : Part == TEXT("staff") ? 1 : 0;
	if (((Part == TEXT("player") && NewWho > 0) || (Part == TEXT("ref") && NewWho > 1) || (Staff && NewWho > 2)) && J.TryGetObjectField(TEXT("who"), Who) && C.New.Build(this, RootComponent, **Who, Staff))
	{
		C.bNew = true;
		C.Lead = C.New.Lead;
		C.Parts = C.New.Parts;
		C.HeadParts = C.New.HeadParts;
		for (const TSharedPtr<FJsonValue>& V : *A)
		{
			const TSharedPtr<FJsonObject>& O = V->AsObject();
			const uint32* Map = O.IsValid() ? ClothMap.Find(static_cast<uint32>(Num(*O, TEXT("mat")))) : nullptr;
			if (Map && *Map) { C.New.MapId = *Map; break; }
		}
		if (const TArray<FColor>* Mk = Marks.Find(C.New.MapId); Mk && Part == TEXT("player")) { C.New.SetMark(*Mk); }
		C.Lead->SetVisibility(false, true);
		Chars.Add(Id, C);
		return;
	}
	for (const TSharedPtr<FJsonValue>& V : *A)
	{
		const TSharedPtr<FJsonObject>& O = V->AsObject();
		if (!O.IsValid())
		{
			continue;
		}
		const FString Name = Str(*O, TEXT("g"));
		USkeletalMesh* S = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("/Game/VF/Parts/%s.%s"), *Name, *Name));
		if (!S)
		{
			UE_LOG(LogVF, Warning, TEXT("missing body part %s"), *Name);
			continue;
		}
		USkinnedMeshComponent* P;
		if (!C.Lead)
		{
			C.Lead = Add<UVFLead>();
			P = C.Lead;
		}
		else
		{
			P = Add<UVFPart>(C.Lead);
		}
		P->SetSkinnedAssetAndUpdate(S);
		P->SetMobility(EComponentMobility::Movable);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCastShadow(Flag(*O, TEXT("cast")));
		P->BoundsScale = 1.8f;
		P->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		if (UMaterialInstanceDynamic* M = Mid(static_cast<uint32>(Num(*O, TEXT("mat")))))
		{
			for (int32 K = 0; K < FMath::Max(1, P->GetNumMaterials()); ++K) { P->SetMaterial(K, M); }
		}
		P->RegisterComponent();
		P->AddTickPrerequisiteActor(this);
		if (P != C.Lead)
		{
			P->AddTickPrerequisiteComponent(C.Lead);
			P->SetLeaderPoseComponent(C.Lead);
			C.Parts.Add(P);
		}
		if (Flag(*O, TEXT("hd"))) { C.HeadParts.Add(P); }
	}
	if (!C.Lead)
	{
		return;
	}
	for (int32 K = 0; K < 15; ++K)
	{
		C.Bones.Add(C.Lead->GetBoneIndex(*FString::Printf(TEXT("b%d"), K)));
	}
	C.Lead->SetVisibility(false, true);
	Chars.Add(Id, C);
}

void AVFDirector::Remove(uint32 Id)
{
	TObjectPtr<UStaticMeshComponent> O;
	if (Objs.RemoveAndCopyValue(Id, O) && O) { O->DestroyComponent(); }
	FVFChar C;
	if (Chars.RemoveAndCopyValue(Id, C))
	{
		for (USkinnedMeshComponent* P : C.Parts) { P->DestroyComponent(); }
		if (C.Lead) { C.Lead->DestroyComponent(); }
	}
}

// ---- grass: patches of real blades around the camera, coloured by the same function as the pitch

UStaticMesh* AVFDirector::GrassPatch(int32 Layer, int32 Num, float Size, int32 Seed)
{
	FRandomStream R(Seed);
	TArray<FVector3f> P, N;
	TArray<FVector2f> U, W;
	TArray<uint32> I;
	const float Half = Size / 2;
	for (int32 K = 0; K < Num; ++K)
	{
		// 2 to 3 centimetres high, 1 to 2 millimetres wide: a mown professional pitch
		const float A = R.FRandRange(0, 2 * PI), H = R.FRandRange(1.75f, 2.7f) + R.FRand() * R.FRand() * 0.5f, Wd = R.FRandRange(0.055f, 0.105f), Lean = R.FRandRange(0.15f, 1.25f), Bow = R.FRandRange(0.1f, 0.75f);
		const float Order = Layer + R.FRand() * 0.98f; // which layer, and how early in it this blade gives way
		const FVector3f O(R.FRandRange(-Half, Half), R.FRandRange(-Half, Half), 0), S(FMath::Cos(A), FMath::Sin(A), 0), T(-S.Y, S.X, 0);
		const auto At = [&](float V) { return O + T * (Lean * V + Bow * V * V) + FVector3f(0, 0, H * V * (1 - 0.12f * V * Bow)); };
		const auto Row = [&](float V, float Hw)
		{
			// W: half the blade's width as a vector, so that the material can keep a far blade as wide as a pixel
			const FVector3f D = (T * (Lean + 2 * Bow * V) + FVector3f(0, 0, H)).GetSafeNormal(), Nr = FVector3f::CrossProduct(S, D).GetSafeNormal();
			for (int32 Side = Hw > 0 ? -1 : 0; Side <= (Hw > 0 ? 1 : 0); Side += 2)
			{
				P.Add(At(V) + S * (Side * Hw)); N.Add(Nr); U.Add(FVector2f(Order, V)); W.Add(FVector2f(S.X, S.Y) * (Side * Hw));
			}
		};
		const uint32 B = P.Num();
		Row(0, Wd);
		if (Layer > 0)
		{
			Row(0.55f, Wd * 0.8f); Row(1, 0);
			I.Append({B, B + 1, B + 2, B + 1, B + 3, B + 2, B + 2, B + 3, B + 4});
		}
		else
		{
			Row(1, 0);
			I.Append({B, B + 1, B + 2});
		}
	}
	return Build(P, N, U, I, nullptr, &W);
}

// Every drop is four corners at one spot of a box; the material lets them fall, wraps the box around the camera and draws the corners apart
UStaticMesh* AVFDirector::RainMesh(int32 Num, float Size, int32 Seed)
{
	FRandomStream R(Seed);
	TArray<FVector3f> P, N;
	TArray<FVector2f> U, W;
	TArray<uint32> I;
	for (int32 K = 0; K < Num; ++K)
	{
		const FVector3f O(R.FRandRange(0, Size), R.FRandRange(0, Size), R.FRandRange(0, Size));
		const uint32 B = P.Num();
		const FVector2f Rn(R.FRand(), Size / 100);
		for (const FVector2f C : {FVector2f(-1, 0), FVector2f(1, 0), FVector2f(1, 1), FVector2f(-1, 1)})
		{
			P.Add(O + FVector3f(C.X, 0, C.Y)); N.Add(FVector3f::UpVector); U.Add(C); W.Add(Rn);
		}
		I.Append({B, B + 1, B + 2, B, B + 2, B + 3});
	}
	return Build(P, N, U, I, nullptr, &W);
}

void AVFDirector::Grass(const FVector& Cam, bool bOn)
{
	bOn &= Quality > 0;
	if (Blades != static_cast<int32>(bOn))
	{
		Blades = bOn;
		World(TEXT("Blades"), bOn);
		for (UInstancedStaticMeshComponent* T : Turf) { T->SetVisibility(bOn); }
	}
	if (!bOn || Turf.Num() < 3)
	{
		return;
	}
	for (int32 L = 0; L < 3; ++L)
	{
		const float Size = L == 2 ? 50 : 100;
		const int32 Far = L == 0 ? 17 : L == 1 ? 7 : 6; // in patches
		const FIntPoint At(FMath::FloorToInt32(Cam.X / Size), FMath::FloorToInt32(Cam.Y / Size));
		if (At == GrassAt[L])
		{
			continue;
		}
		GrassAt[L] = At;
		TArray<FTransform> X;
		for (int32 I = -Far; I <= Far; ++I)
		{
			for (int32 K = -Far; K <= Far; ++K)
			{
				const FVector2D G((At.X + I + 0.5) * Size, (At.Y + K + 0.5) * Size);
				if (I * I + K * K <= Far * Far && FMath::Abs(G.X) < 5740 && FMath::Abs(G.Y) < 3890) { X.Add(FTransform(FVector(G.X, G.Y, 0))); }
			}
		}
		Turf[L]->ClearInstances();
		Turf[L]->AddInstances(X, false, true);
	}
}

// ---- frames

void AVFDirector::ReadFrame(const uint8* D, int64 N)
{
	FReader R{D, N};
	FVFFrame F;
	F.bCoach = N > 1 && D[1] == 1;
	R.O = 4;
	F.T = R.Get<double>();
	const float Px = R.F(), Py = R.F(), Pz = R.F(), Qx = R.F(), Qy = R.F(), Qz = R.F(), Qw = R.F();
	F.Cam = Pt(Px, Py, Pz);
	// the game camera looks along its own -Z, with +Y up
	const FQuat Q = Qt(Qx, Qy, Qz, Qw);
	F.Rot = FRotationMatrix::MakeFromXZ(Q.RotateVector(FVector(0, -1, 0)), Q.RotateVector(FVector(0, 0, 1))).ToQuat();
	F.Fov = R.F();
	F.Aspect = R.F();
	for (float& C : F.Crowd) { C = R.F(); }
	for (FVector4& W : F.Net)
	{
		const float A = R.F(), B = R.F(), C = R.F(), E = R.F();
		W = FVector4(A, B, C, E);
	}
	const uint32 Nc = R.U();
	for (uint32 K = 0; K < Nc && R.Ok(36 + 16 * 28); ++K)
	{
		const uint32 Id = R.U();
		FVFCharPose& P = F.Chars.Add(Id);
		P.Flags = R.U();
		const float X = R.F(), Y = R.F(), Z = R.F();
		P.Pos = Pt(X, Y, Z);
		P.Yaw = R.F();
		const float Sx = R.F(), Sy = R.F(), Sz = R.F();
		P.Scale = FVector(Sx, Sz, Sy);
		FTransform Body;
		for (int32 I = -1; I < 15; ++I)
		{
			const float A = R.F(), B = R.F(), C = R.F(), E = R.F(), G = R.F(), H = R.F(), W = R.F();
			const FTransform T(Qt(E, G, H, W), Pt(A, B, C));
			if (I < 0)
			{
				Body = T;
				continue;
			}
			const FTransform L = I == 0 ? T * Body : T;
			P.Q[I] = L.GetRotation();
			P.P[I] = L.GetTranslation();
		}
	}
	const uint32 No = R.U();
	for (uint32 K = 0; K < No && R.Ok(72); ++K)
	{
		FVFObjPose& O = F.Objs.AddDefaulted_GetRef();
		O.Id = R.U();
		O.Op = R.F();
		float E[16];
		for (float& V : E) { V = R.F(); }
		O.X = Xf(E);
	}
	// play a little behind the game, so that two clocks that never tick together still give even motion
	const double Now = FPlatformTime::Seconds() * 1000.0, Off = Now - F.T;
	if (!bClock || FMath::Abs(Off - Offset) > 400)
	{
		Offset = Off;
		bClock = true;
	}
	else
	{
		Offset = Off < Offset ? Off : Offset + (Off - Offset) * 0.01;
	}
	if (Frames.Num() && F.T < Frames.Last().T)
	{
		Frames.Reset();
	}
	Frames.Add(MoveTemp(F));
	if (Frames.Num() > 60)
	{
		// nobody is drawing: keep the object moves, oldest first, they are sent only once
		for (int32 K = 29; K >= 0; --K) { Frames[30].Objs.Insert(Frames[K].Objs, 0); }
		Frames.RemoveAt(0, 30);
	}
}

void AVFDirector::Pose(FVFChar& C, const FVFCharPose& A, const FVFCharPose& B, float K)
{
	const bool bOn = (B.Flags & 1) != 0;
	// the coach whose eyes the camera looks through has no head, but only while the camera really is in it: from any other place he keeps it
	const bool bFp = (B.Flags & 2) != 0 && FVector::DistSquared(Camera->GetComponentLocation(), B.Pos + FVector(0, 0, 160)) < FMath::Square(90.0);
	if (bOn != C.bShown || bFp != C.bFirstPerson)
	{
		C.bShown = bOn;
		C.bFirstPerson = bFp;
		C.Lead->SetVisibility(bOn, true);
		if (bFp)
		{
			for (USkinnedMeshComponent* P : C.HeadParts) { P->SetVisibility(false); }
		}
	}
	if (!bOn)
	{
		return;
	}
	if (FVector::DistSquared(A.Pos, B.Pos) > 160000)
	{
		K = 1;
	}
	const float Yaw = A.Yaw + FMath::FindDeltaAngleRadians(A.Yaw, B.Yaw) * K;
	const FVector At = FMath::Lerp(A.Pos, B.Pos, K);
	C.Lead->SetWorldTransform(FTransform(Qt(0, FMath::Sin(Yaw / 2), 0, FMath::Cos(Yaw / 2)), At, C.bNew ? B.Scale * FVFAthlete::Grow : B.Scale));
	if (C.bNew)
	{
		FQuat Q[15];
		FVector P[15];
		for (int32 I = 0; I < 15; ++I)
		{
			Q[I] = FQuat::Slerp(A.Q[I], B.Q[I], K);
			P[I] = FMath::Lerp(A.P[I], B.P[I], K);
		}
		C.New.Pose(Q, P);
		// how tall this player stands in the picture decides how fine he is
		const double Tan = FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView / 2)) / 1.78;
		const double Px = 1080 * 180 / (2 * Tan * FMath::Max(50.0, FVector::Dist(Camera->GetComponentLocation(), At + FVector(0, 0, 100))));
		static const double Step[4][3] = {{2400, 760, 230}, {1700, 560, 170}, {1500, 400, 120}, {1200, 300, 90}};
		const double* St = Step[Quality];
		const int32 Now = C.New.Lod;
		int32 Want = 3;
		for (int32 I = 2; I >= 0; --I) { if (Px > St[I] * (Now <= I ? 0.9 : 1.1)) { Want = I; } }
		C.New.SetLod(Want);
		return;
	}
	for (int32 I = 0; I < 15; ++I)
	{
		const int32 Bone = C.Bones[I];
		if (!C.Lead->BoneSpaceTransforms.IsValidIndex(Bone))
		{
			continue;
		}
		FTransform T(FQuat::Slerp(A.Q[I], B.Q[I], K), FMath::Lerp(A.P[I], B.P[I], K));
		if (I == 2 && bFp)
		{
			T.SetScale3D(FVector(0.001));
		}
		C.Lead->BoneSpaceTransforms[Bone] = T;
	}
	// no RefreshBoneTransforms here: the mesh does it in its own tick, right after ours. Twice in a frame is double work, and
	// it overwrites the previous pose that the motion vectors need
}

void AVFDirector::Apply(const FVFFrame& A, const FVFFrame& B, float K)
{
	const float Kc = FVector::DistSquared(A.Cam, B.Cam) > 90000 ? 1 : K;
	const FVector Cam = FMath::Lerp(A.Cam, B.Cam, Kc);
	Camera->SetWorldLocationAndRotation(Cam, FQuat::Slerp(A.Rot, B.Rot, Kc));
	const float V = FMath::DegreesToRadians(FMath::Lerp(A.Fov, B.Fov, Kc));
	Camera->SetFieldOfView(FMath::RadiansToDegrees(2 * FMath::Atan(FMath::Tan(V / 2) * B.Aspect)));
	for (const TPair<uint32, FVFCharPose>& P : B.Chars)
	{
		if (FVFChar* C = Chars.Find(P.Key))
		{
			const FVFCharPose* From = A.Chars.Find(P.Key);
			Pose(*C, From ? *From : P.Value, P.Value, K);
		}
	}
	const float* X = B.Crowd;
	const bool bMood = FMemory::Memcmp(X + 1, Mood, sizeof(Mood)) != 0 || CrowdMats.Num() != MoodN; // seldom changes, the clock always does
	FMemory::Memcpy(Mood, X + 1, sizeof(Mood));
	MoodN = CrowdMats.Num();
	for (UMaterialInstanceDynamic* M : CrowdMats)
	{
		M->SetScalarParameterValue(TEXT("CrowdT"), FMath::Lerp(A.Crowd[0], X[0], K));
		if (!bMood) { continue; }
		M->SetVectorParameterValue(TEXT("CrowdE"), FLinearColor(X[1], X[2], X[3], X[4]));
		M->SetVectorParameterValue(TEXT("CrowdB"), FLinearColor(X[5], X[6], 0, 0));
	}
	for (int32 I = 0; I < 2; ++I)
	{
		if (Nets[I]) { Nets[I]->SetVectorParameterValue(TEXT("Hit"), FLinearColor(B.Net[I].X, B.Net[I].Y, B.Net[I].Z, B.Net[I].W)); }
	}
	Grass(Cam, B.bCoach && Cam.Z < 900);
}

// Test only: names every character on the pitch whose body was drawn and whose head was not
void AVFDirector::CheckHeads()
{
	int32 Seen = 0, Bad = 0;
	for (const TPair<uint32, FVFChar>& P : Chars)
	{
		const FVFChar& C = P.Value;
		if (!C.bShown || C.bFirstPerson || !C.Lead || !C.Lead->WasRecentlyRendered(0.1f)) { continue; }
		const FName Hb = C.bNew ? FName(TEXT("head")) : FName(TEXT("b2"));
		const FVector H = C.Lead->GetBoneLocation(Hb);
		// only heads that belong in the picture count
		const FVector V = Camera->GetComponentTransform().InverseTransformPosition(H);
		const double Tan = FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView / 2)) * 0.97;
		if (V.X < 30 || FMath::Abs(V.Y) > V.X * Tan || FMath::Abs(V.Z) > V.X * Tan / 1.78) { continue; }
		++Seen;
		// what must be there: for a new player the face, which comes first, for an old one everything on the head
		const int32 N = C.bNew ? FMath::Min(1, C.HeadParts.Num()) : C.HeadParts.Num();
		FString Why = N ? TEXT("") : TEXT(" no head parts");
		for (int32 I = 0; I < N; ++I)
		{
			const USkinnedMeshComponent* S = C.HeadParts[I];
			if (!S->IsVisible()) { Why += FString::Printf(TEXT(" part %d hidden"), I); }
			if (!S->WasRecentlyRendered(0.25f)) { Why += FString::Printf(TEXT(" part %d culled, bounds off by %.0f cm"), I, FMath::Sqrt(S->Bounds.GetBox().ComputeSquaredDistanceToPoint(H))); }
			else if (!S->Bounds.GetBox().ExpandBy(5).IsInside(H)) { Why += FString::Printf(TEXT(" part %d bounds miss the head"), I); }
		}
		if (Why.Len()) { ++Bad; UE_LOG(LogVF, Warning, TEXT("HEAD MISSING char %u%s"), P.Key, *Why); }
	}
	HeadSeen += Seen; HeadBad += Bad; ++HeadRuns;
	if (HeadRuns % 20 == 0) { UE_LOG(LogVF, Log, TEXT("heads: %d checks, %d characters looked at, %d without a head"), HeadRuns, HeadSeen, HeadBad); }
}

void AVFDirector::Move(FVFFrame& F)
{
	for (const FVFObjPose& O : F.Objs)
	{
		if (O.Id == NearObj && NearObj) { for (UStaticMeshComponent* S : NearParts) { S->SetVisibility(O.Op >= 0); } }
		const TObjectPtr<UStaticMeshComponent>* C = Objs.Find(O.Id);
		if (!C || !*C)
		{
			continue;
		}
		(*C)->SetVisibility(O.Op >= 0);
		(*C)->SetWorldTransform(O.X);
		if (UMaterialInstanceDynamic* Mt = O.Op >= 0 ? Cast<UMaterialInstanceDynamic>((*C)->GetMaterial(0)) : nullptr)
		{
			Mt->SetScalarParameterValue(TEXT("Op"), O.Op);
		}
	}
	F.Objs.Reset();
}

#if !UE_BUILD_SHIPPING
// ---- a clip: every recorded picture is drawn once, one step of 1/30 s each, however long the drawing takes, and saved as a JPEG

void AVFDirector::ClipBegin()
{
	FParse::Value(FCommandLine::Get(), TEXT("VFClipFrom="), ClipFrom);
	FParse::Value(FCommandLine::Get(), TEXT("VFClipBlur="), ClipBlur);
	FApp::SetUseFixedTimeStep(true);
	FApp::SetFixedDeltaTime(1.0 / 30);
	UGameViewportClient::OnScreenshotCaptured().AddWeakLambda(this, [this](int32 W, int32 H, const TArray<FColor>& Px)
	{
		IImageWrapperModule& Iw = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
		const TSharedPtr<IImageWrapper> J = Iw.CreateImageWrapper(EImageFormat::JPEG);
		const FString To = FString::Printf(TEXT("%s/f%04d.jpg"), *ClipDir, ClipNo++);
		if (!J || !J->SetRaw(Px.GetData(), Px.Num() * sizeof(FColor), W, H, ERGBFormat::BGRA, 8) || !FFileHelper::SaveArrayToFile(J->GetCompressed(90), *To)) { UE_LOG(LogVF, Error, TEXT("clip: %s not written"), *To); }
		if (ClipNo % 50 == 1) { UE_LOG(LogVF, Log, TEXT("clip: picture %d, %dx%d"), ClipNo - 1, W, H); }
	});
}

void AVFDirector::ClipTick()
{
	if (ClipHold <= 0)
	{
		// up to and with the next recorded picture; never draw without one, or time would run on
		TArray<uint8> M;
		const double T0 = FPlatformTime::Seconds();
		for (;;)
		{
			if (!Link->Pop(M))
			{
				if (IsEngineExitRequested() || FPlatformTime::Seconds() - T0 > 5) { return; }
				FPlatformProcess::Sleep(0.002f);
				continue;
			}
			Message(M);
			if (M.Num() && M[0] == 2 && Frames.Num()) { break; }
		}
		ClipWas = MoveTemp(ClipNow);
		ClipNow = MoveTemp(Frames.Last());
		Frames.Empty();
		Move(ClipNow);
		const bool bFirst = ClipSeen++ == 0;
		// a cut: nothing of the last picture may shine through, and the new one gets as many looks as it needs to become clean
		if (bFirst || ClipSeen == 3 || ClipWas.bCoach != ClipNow.bCoach || FVector::DistSquared(ClipWas.Cam, ClipNow.Cam) > FMath::Square(1000.0))
		{
			ClipWas = ClipNow;
			ClipHold = 40;
			ClipUntil = FPlatformTime::Seconds() + (ClipSeen <= 3 ? 20 : 3);
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->PlayerCameraManager) { PC->PlayerCameraManager->SetGameCameraCutThisFrame(); }
			UE_LOG(LogVF, Log, TEXT("clip: cut at %.0f ms, next picture %d"), ClipNow.T, ClipNo);
		}
	}
	else if (ClipHold > 1 || (FPlatformTime::Seconds() > ClipUntil && !(GShaderCompilingManager && GShaderCompilingManager->IsCompiling()))) { --ClipHold; }
	// while a picture is held it is posed again and again: the second time nothing in it moves any more
	Apply(ClipWas, ClipNow, 1);
	if (ClipHold > 0) { ClipWas = ClipNow; }
	FApp::SetFixedDeltaTime(ClipHold > 0 ? 0.0005 : 1.0 / 30);
	if (ClipHold <= 0 && ClipNow.T > ClipFrom - 1) { FScreenshotRequest::RequestScreenshot(false); }
}
#endif

void AVFDirector::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Link)
	{
		return;
	}
#if !UE_BUILD_SHIPPING
	if (!ClipDir.IsEmpty()) { ClipTick(); return; }
#endif
	if (SkyWake >= 0)
	{
		const int32 Hold = 14, Rise = 14;
		++SkyWake;
		if (Sky) { Sky->SetIntensity(SkyFull * FMath::Clamp(static_cast<float>(SkyWake - Hold) / Rise, 0.f, 1.f)); }
		if (!Sky || SkyWake >= Hold + Rise) { SkyWake = -1; }
	}
	Under();
	// the game is gone (it crashed or was ended): never stay behind unseen
	if (Link->IsUp()) { Alone = FPlatformTime::Seconds(); }
	else if (bOverlay && Alone > 0 && FPlatformTime::Seconds() - Alone > 20) { FPlatformMisc::RequestExit(false); return; }
	TArray<uint8> M;
	const double T0 = FPlatformTime::Seconds();
	while (Link->Pop(M))
	{
		Message(M);
		// building the scene takes a while: keep the window alive meanwhile
		if (FPlatformTime::Seconds() - T0 > 0.05)
		{
			break;
		}
	}
	if (RoomQueue.Num()) { RoomStep(); }
	RoomFetchNext();
	if (bRoom || RoomWait >= 0) { RoomTick(); }
	else if (Frames.Num())
	{
		const double Want = FPlatformTime::Seconds() * 1000.0 - Offset - Lag;
		int32 I = 0;
		while (I + 1 < Frames.Num() && Frames[I + 1].T <= Want) { ++I; }
		// objects are sent only when they move, so every passed frame has to be applied
		const int32 To = FMath::Min(I + 1, Frames.Num() - 1);
		for (int32 F = 0; F <= To; ++F)
		{
			Move(Frames[F]);
		}
		const FVFFrame& A = Frames[I];
		const FVFFrame& B = Frames[To];
		Apply(A, B, B.T > A.T ? FMath::Clamp(static_cast<float>((Want - A.T) / (B.T - A.T)), 0.f, 1.f) : 1.f);
		if (I > 0) { Frames.RemoveAt(0, I); }
		if (bReady)
		{
			bReady = false;
			Link->Send(TEXT("{\"k\":\"ready\"}"));
		}
	}
	if (HeadEvery > 0 && (HeadT += Dt) > HeadEvery) { HeadT = 0; CheckHeads(); }
	Stats(Dt);
}

void AVFDirector::Stats(float Dt)
{
	StatT += Dt;
	++StatN;
	if (StatT < 1)
	{
		return;
	}
	FVector2D Size(0, 0);
	if (GEngine->GameViewport) { GEngine->GameViewport->GetViewportSize(Size); }
	const FString S = FString::Printf(TEXT("{\"k\":\"stats\",\"fps\":%.1f,\"gpu\":%.2f,\"w\":%d,\"h\":%d}"), StatN / StatT, FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()), static_cast<int32>(Size.X), static_cast<int32>(Size.Y));
	if (bLive)
	{
		Link->Send(S);
		UE_LOG(LogVF, Log, TEXT("%s"), *S);
	}
	StatT = 0;
	StatN = 0;
}

// Another program's window can get between the page and this one (switching programs, the page raised without a message), and would then
// be seen through the page. So every frame: is the next visible window under the page this one? Costs a few microseconds.
void AVFDirector::Under()
{
#if PLATFORM_WINDOWS
	const HWND Page = reinterpret_cast<HWND>(static_cast<UPTRINT>(PageWnd));
	if (!PageWnd || !GEngine->GameViewport) { return; }
	const TSharedPtr<SWindow> W = GEngine->GameViewport->GetWindow();
	if (!W || !W->GetNativeWindow()) { return; }
	const HWND Me = static_cast<HWND>(W->GetNativeWindow()->GetOSWindowHandle());
	const BOOL Hide = !IsWindow(Page) || IsIconic(Page) || !IsWindowVisible(Page);
	BOOL Was = 0;
	DwmGetWindowAttribute(Me, DWMWA_CLOAKED, &Was, sizeof(Was));
	if ((Was != 0) != (Hide != 0)) { DwmSetWindowAttribute(Me, DWMWA_CLOAK, &Hide, sizeof(Hide)); }
	if (Hide) { return; }
	HWND Next = Page;
	for (int32 I = 0; I < 200 && (Next = GetWindow(Next, GW_HWNDNEXT)) != nullptr; ++I)
	{
		if (Next == Me) { return; }
		RECT R;
		BOOL Cloaked = 0;
		if (!IsWindowVisible(Next) || IsIconic(Next) || !GetWindowRect(Next, &R) || R.right <= R.left || R.bottom <= R.top) { continue; }
		DwmGetWindowAttribute(Next, DWMWA_CLOAKED, &Cloaked, sizeof(Cloaked));
		if (!Cloaked) { break; }
	}
	SetWindowPos(Me, Page, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS);
#endif
}

// ---- the window sits right under the game window, same place and size, and never takes the keyboard

void AVFDirector::Window(const FJsonObject& J)
{
	const bool bOn = Flag(J, TEXT("on"));
	GEngine->Exec(GetWorld(), bOn ? TEXT("t.MaxFPS 0") : TEXT("t.MaxFPS 20"));
	bShown = bOn;
	if (!bOverlay || !GEngine->GameViewport)
	{
		return;
	}
	const TSharedPtr<SWindow> W = GEngine->GameViewport->GetWindow();
	if (!W || !W->GetNativeWindow())
	{
		return;
	}
	const int32 X = static_cast<int32>(Num(J, TEXT("x"))), Y = static_cast<int32>(Num(J, TEXT("y"))), Wd = static_cast<int32>(Num(J, TEXT("w"))), Hg = static_cast<int32>(Num(J, TEXT("h")));
#if PLATFORM_WINDOWS
	const HWND Me = static_cast<HWND>(W->GetNativeWindow()->GetOSWindowHandle());
	const HWND Over = reinterpret_cast<HWND>(static_cast<UPTRINT>(FCString::Strtoui64(*Str(J, TEXT("hwnd")), nullptr, 10)));
	PageWnd = Over && IsWindow(Over) ? static_cast<uint64>(reinterpret_cast<UPTRINT>(Over)) : 0;
	const LONG_PTR Style = (GetWindowLongPtr(Me, GWL_STYLE) & ~static_cast<LONG_PTR>(WS_OVERLAPPEDWINDOW)) | WS_POPUP;
	SetWindowLongPtr(Me, GWL_STYLE, Style);
	SetWindowLongPtr(Me, GWL_EXSTYLE, (GetWindowLongPtr(Me, GWL_EXSTYLE) & ~static_cast<LONG_PTR>(WS_EX_APPWINDOW)) | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW);
	SetWindowPos(Me, Over && IsWindow(Over) ? Over : HWND_BOTTOM, X, Y, Wd, Hg, SWP_NOACTIVATE | SWP_FRAMECHANGED | SWP_SHOWWINDOW);
	const BOOL Hide = Over && IsWindow(Over) && IsIconic(Over); // invisible until now, see VailerMatch.cpp; and again while the page is minimised
	DwmSetWindowAttribute(Me, DWMWA_CLOAK, &Hide, sizeof(Hide));
#endif
}
