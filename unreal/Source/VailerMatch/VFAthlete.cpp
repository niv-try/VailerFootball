#include "VFAthlete.h"
#include "Async/ParallelFor.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Texture2D.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "ReferenceSkeleton.h"
#include "TextureResource.h"

DEFINE_LOG_CATEGORY_STATIC(LogVFAthlete, Log, All);

namespace
{
	template <class T> T* Asset(const FString& N) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("/Game/VF/Players/%s.%s"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	FLinearColor Lin(const FString& Hex) { return FLinearColor(FColor::FromHex(Hex)); }
	FQuat Frame(const FVector& Along, const FVector& Fwd) { return FRotationMatrix::MakeFromZY(Along, Fwd).ToQuat(); }
	FQuat Turn(const FVector& Along, const FVector& Fwd, const FVector& RefAlong, const FVector& RefFwd) { return Frame(Along, Fwd) * Frame(RefAlong, RefFwd).Inverse(); }
	double TwistOf(const FQuat& Q, const FVector& Axis)
	{
		const double A = 2 * FMath::Atan2(Q.X * Axis.X + Q.Y * Axis.Y + Q.Z * Axis.Z, Q.W);
		return FMath::UnwindRadians(A);
	}
	/** The middle joint of a two-bone limb that reaches T, bent towards Pole. T is pulled in when it is out of reach. */
	FVector Bend(const FVector& H, FVector& T, double A, double B, const FVector& Pole)
	{
		FVector D = T - H;
		double L = D.Size();
		D = L > 1e-3 ? D / L : FVector(0, 0, -1);
		L = FMath::Clamp(L, FMath::Abs(A - B) + 2, (A + B) * 0.9995);
		T = H + D * L;
		const double X = (A * A - B * B + L * L) / (2 * L);
		const FVector N = (Pole - D * (Pole | D)).GetSafeNormal(1e-6, FVector(0, 1, 0));
		return H + D * X + N * FMath::Sqrt(FMath::Max(0.0, A * A - X * X));
	}

	struct FHead { const TCHAR* Id; FLinearColor Cheek, Neck; };
	// average colours of the baked skins, linear
	const FHead Heads[] = {
#include "VFHeads.inl"
	};
	// where the eyes and the mouth of each head are, in cm in its rest pose: x, y, z of the left eye, how far the lids reach; y and z of the line between the lips, half its width, y of the jaw's hinge (faces.py)
	struct FFace { const TCHAR* Id; FLinearColor Eye, Mouth; };
	const FFace Faces[] = {
#include "VFFaces.inl"
	};
	const FHead* HeadOf(TCHAR C) { for (const FHead& H : Heads) { if (H.Id[0] == C) { return &H; } } return nullptr; }
	const FLinearColor BodySkin = FLinearColor(FColor(159, 106, 84));

	/** The styles a letter of the game may become, best first. */
	const TCHAR* Styles(TCHAR L)
	{
		switch (L)
		{
		case 's': return TEXT("s0 s1 c");
		case 'q': return TEXT("q0 q1 s1 s0");
		case 'w': return TEXT("w s1 c");
		case 'g': case 'z': return TEXT("g m s0");
		case 'm': return TEXT("g m s0"); // the bun only sits well on short dark hair: pulled back all over looks right on everyone
		case 'c': return TEXT("c w a");
		case 'h': return TEXT("h0 h1 c");
		case 'a': return TEXT("a h1 c");
		case 'e': return TEXT("e h0 c");
		case 'l': case 'd': return TEXT("l a c");
		default: return TEXT("");
		}
	}
}

namespace
{
	uint32 RollOf(uint32 H, uint32 Salt) { uint32 V = H ^ (Salt * 2654435761u); V = (V ^ (V >> 16)) * 0x85ebca6bu; V = (V ^ (V >> 13)) * 0xc2b2ae35u; return V ^ (V >> 16); }
	const TCHAR* Groups[8] = {TEXT("ABCDE"), TEXT("ABCDEP"), TEXT("PECDB"), TEXT("FGPE"), TEXT("HFG"), TEXT("IJKH"), TEXT("JKI"), TEXT("PED")};
	TArray<FString> HairTry(TCHAR St, uint32 H)
	{
		TArray<FString> Try;
		FString(Styles(St)).ParseIntoArray(Try, TEXT(" "));
		if (Try.Num() > 1 && (St == 's' || St == 'q' || St == 'h') && RollOf(H, 6) % 2) { Try.Swap(0, 1); }
		return Try;
	}
}

/** What Build will ask for that not everybody shares: the first choice of head and hair. */
TArray<FString> FVFAthlete::Files(const FJsonObject& Who)
{
	TArray<FString> Out;
	const TSharedPtr<FJsonObject>* L;
	if (!Who.TryGetObjectField(TEXT("look"), L)) { return Out; }
	double H = 0, Skin = 0;
	(*L)->TryGetNumberField(TEXT("h"), H);
	(*L)->TryGetNumberField(TEXT("skin"), Skin);
	const uint32 Hu = static_cast<uint32>(static_cast<int64>(H));
	const FString G = Groups[FMath::Clamp(static_cast<int32>(Skin), 0, 7)], X = G.Mid(RollOf(Hu, 1) % G.Len(), 1);
	Out.Add(TEXT("Players/SKM_Head_") + X);
	FString Hs;
	(*L)->TryGetStringField(TEXT("hs"), Hs);
	const TArray<FString> Try = HairTry(Hs.Len() ? Hs[0] : 's', Hu);
	for (const FString& S : Try) { if (FPackageName::DoesPackageExist(TEXT("/Game/VF/Players/SKM_Hair_") + X + TEXT("_") + S)) { Out.Add(TEXT("Players/SKM_Hair_") + X + TEXT("_") + S); break; } }
	return Out;
}

int32 FVFAthlete::Parade = -1;
bool UVFLead::bShared = true;

bool FVFRig::Init(const USkeletalMesh* Mesh)
{
	const FReferenceSkeleton& R = Mesh->GetRefSkeleton();
	const int32 N = R.GetRawBoneNum();
	Ref.SetNum(N); Parent.SetNum(N); Name.SetNum(N);
	for (int32 I = 0; I < N; ++I)
	{
		Parent[I] = R.GetRawParentIndex(I);
		Name[I] = R.GetBoneName(I);
		Ref[I] = Parent[I] < 0 ? R.GetRawRefBonePose()[I] : R.GetRawRefBonePose()[I] * Ref[Parent[I]];
	}
	bool bOk = true;
	const auto F = [&](const FString& S) { const int32 I = Find(*S); if (I < 0) { UE_LOG(LogVFAthlete, Error, TEXT("no bone %s"), *S); bOk = false; } return FMath::Max(I, 0); };
	Pelvis = F(TEXT("pelvis")); Head = F(TEXT("head"));
	for (int32 I = 0; I < 5; ++I) { Spine[I] = F(FString::Printf(TEXT("spine_%02d"), I + 1)); }
	for (int32 I = 0; I < 2; ++I) { Neck[I] = F(FString::Printf(TEXT("neck_%02d"), I + 1)); }
	for (int32 S = 0; S < 2; ++S)
	{
		FSide& D = Side[S];
		const TCHAR* E = S ? TEXT("_l") : TEXT("_r");
		const auto G = [&](const TCHAR* B) { return F(FString(B) + E); };
		D.Clav = G(TEXT("clavicle")); D.Upper = G(TEXT("upperarm")); D.Fore = G(TEXT("lowerarm")); D.Hand = G(TEXT("hand"));
		D.UpperTw[0] = G(TEXT("upperarm_twist_01")); D.UpperTw[1] = G(TEXT("upperarm_twist_02")); D.ForeTw[0] = G(TEXT("lowerarm_twist_02")); D.ForeTw[1] = G(TEXT("lowerarm_twist_01"));
		D.Thigh = G(TEXT("thigh")); D.Calf = G(TEXT("calf")); D.Foot = G(TEXT("foot")); D.Ball = G(TEXT("ball"));
		D.ThighTw[0] = G(TEXT("thigh_twist_01")); D.ThighTw[1] = G(TEXT("thigh_twist_02")); D.CalfTw[0] = G(TEXT("calf_twist_02")); D.CalfTw[1] = G(TEXT("calf_twist_01"));
		D.Palm = (Ref[G(TEXT("middle_01_palm"))].GetLocation() - Ref[G(TEXT("middle_01_mcp"))].GetLocation()).GetSafeNormal();
		const TCHAR* Fg[5] = {TEXT("thumb"), TEXT("index"), TEXT("middle"), TEXT("ring"), TEXT("pinky")};
		for (int32 K = 0; K < 5; ++K)
		{
			for (int32 J = 0; J < 3; ++J) { D.Finger[K][J] = F(FString::Printf(TEXT("%s_%02d%s"), Fg[K], J + 1, E)); }
			const FVector Dir = Ref[D.Finger[K][2]].GetLocation() - Ref[D.Finger[K][0]].GetLocation();
			D.Hinge[K] = (Dir ^ D.Palm).GetSafeNormal();
		}
	}
	return bOk;
}

const FVFRig& FVFAthlete::Rig(const USkeletalMesh* Mesh)
{
	static FVFRig R;
	if (Mesh && !R.Ref.Num() && !R.Init(Mesh)) { UE_LOG(LogVFAthlete, Error, TEXT("the player skeleton is not the expected one")); }
	return R;
}

bool FVFAthlete::Build(AActor* Owner, USceneComponent* Root, const FJsonObject& Who, int32 Staff)
{
	const TSharedPtr<FJsonObject>* Kp;
	const TSharedPtr<FJsonObject>* Lp;
	if (!Who.TryGetObjectField(TEXT("kit"), Kp) || !Who.TryGetObjectField(TEXT("look"), Lp)) { return false; }
	const bool bParade = Parade >= 0;
	const FJsonObject &K = **Kp, &L = **Lp;
	const auto Int = [](const FJsonObject& J, const TCHAR* N) { double V = 0; J.TryGetNumberField(N, V); return static_cast<int64>(V); };
	const auto Text = [](const FJsonObject& J, const TCHAR* N, const TCHAR* Def) { FString S; return J.TryGetStringField(N, S) && S.StartsWith(TEXT("#")) ? S : FString(Def); };
	if (Int(K, TEXT("suit")) && !Staff) { return false; }
	bool bLong = false;
	Who.TryGetBoolField(TEXT("gk"), bKeeper);
	Who.TryGetBoolField(TEXT("long"), bLong);
	USkeletalMesh* Body = Asset<USkeletalMesh>(Staff == 2 ? TEXT("SKM_Body_U") : Staff ? TEXT("SKM_Body_T") : bKeeper ? TEXT("SKM_Body_K") : bLong ? TEXT("SKM_Body_L") : TEXT("SKM_Body_S"));
	UMaterialInterface *Mk = Asset<UMaterialInterface>(Staff ? TEXT("M_Staff") : TEXT("M_Kit")), *Ml = Asset<UMaterialInterface>(TEXT("M_Limb")), *Mh = Asset<UMaterialInterface>(TEXT("M_Head")), *Me = Asset<UMaterialInterface>(TEXT("M_EyeP")), *Ms = Asset<UMaterialInterface>(TEXT("M_Lash"));
	if (!Body || !Mk || !Ml || !Mh || !Me || !Ms) { return false; }

	const uint32 H = static_cast<uint32>(Int(L, TEXT("h")));
	const auto Roll = [H](uint32 Salt) { return RollOf(H, Salt); };
	const int32 Skin = FMath::Clamp<int32>(Int(L, TEXT("skin")), 0, 7);
	FString X;
	USkeletalMesh* HeadMesh = nullptr;
	{
		const FString G = Groups[Skin];
		if (Parade >= 0) { X = FString(TEXT("PABCDEFGHIJK")).Mid(Parade++ % 12, 1); HeadMesh = Asset<USkeletalMesh>(TEXT("SKM_Head_") + X); }
		for (int32 I = 0; I < G.Len() && !HeadMesh; ++I) { X = G.Mid((Roll(1) + I) % G.Len(), 1); HeadMesh = Asset<USkeletalMesh>(TEXT("SKM_Head_") + X); }
		if (!HeadMesh) { X = TEXT("P"); HeadMesh = Asset<USkeletalMesh>(TEXT("SKM_Head_P")); }
	}
	// two of the heads came out with an older man's skin: they wear a younger one, all share one layout
	const FString Sk = X == TEXT("D") ? TEXT("C") : X == TEXT("F") ? TEXT("G") : X;
	const FHead* Hd = HeadOf(Sk[0]);
	const FFace* Hf = Faces;
	for (const FFace& F : Faces) { if (F.Id[0] == X[0]) { Hf = &F; } }
	if (!HeadMesh || !Hd) { return false; }
	Rig(Body);

	Lead = NewObject<UVFLead>(Owner);
	Lead->SetupAttachment(Root);
	const auto Put = [&](USkinnedMeshComponent* P, USkeletalMesh* M, bool bShadow)
	{
		P->SetSkinnedAssetAndUpdate(M);
		P->SetMobility(EComponentMobility::Movable);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCastShadow(bShadow);
		P->BoundsScale = 1.6f;
		P->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		P->RegisterComponent();
		P->AddTickPrerequisiteActor(Owner);
		if (P != Lead)
		{
			P->AddTickPrerequisiteComponent(Lead);
			P->SetLeaderPoseComponent(Lead);
			Parts.Add(P);
			HeadParts.Add(P);
		}
	};
	const auto Follow = [&]() { USkeletalMeshComponent* P = NewObject<UVFPart>(Owner); P->SetupAttachment(Lead); return P; };
	const auto Mat = [&](UMaterialInterface* Base) { return UMaterialInstanceDynamic::Create(Base, Owner); };

	// ---- kit
	Put(Lead, Body, true);
	Kit = Mat(Mk);
	const FString Sh = Text(K, TEXT("shirt"), TEXT("#ffffff")), Sh2 = Text(K, TEXT("shirt2"), TEXT("#000000")), So = Text(K, TEXT("short"), *Sh), Nc = Text(K, TEXT("numc"), TEXT("#ffffff"));
	const int32 Pat = Int(K, TEXT("pat"));
	Shirt = FColor::FromHex(Sh); NumC = FColor::FromHex(Nc); bPattern = Pat != 0;
	Kit->SetVectorParameterValue(TEXT("Shirt"), Lin(Sh));
	Kit->SetVectorParameterValue(TEXT("Shirt2"), Lin(Sh2));
	Kit->SetVectorParameterValue(TEXT("Short"), Lin(So));
	Kit->SetVectorParameterValue(TEXT("Trim"), Lin(So.Equals(Sh, ESearchCase::IgnoreCase) || bKeeper ? Sh2 : Sh));
	Kit->SetVectorParameterValue(TEXT("Sock"), Lin(Text(K, TEXT("sock"), *Sh)));
	Kit->SetVectorParameterValue(TEXT("Sock2"), Lin(Text(K, TEXT("sock2"), *Sh2)));
	Kit->SetVectorParameterValue(TEXT("Boot"), Lin(Text(Who, TEXT("boot"), TEXT("#141414"))));
	Kit->SetVectorParameterValue(TEXT("Glove"), Lin(Text(K, TEXT("glove"), TEXT("#f2f4f5"))));
	Kit->SetVectorParameterValue(TEXT("Num"), Lin(Nc));
	Kit->SetScalarParameterValue(TEXT("Pat"), Pat);
	Kit->SetScalarParameterValue(TEXT("Long"), bLong || bKeeper);
	if (Staff)
	{
		// a coach: dark suit, white shirt, tie in the club's colour. On the bench: the staff in the club's track suit, the substitutes in a bib over a dark one
		const bool bSuit = Int(K, TEXT("suit")) != 0;
		FLinearColor Over = Lin(Sh);
		Over.A = Staff == 1 && !bSuit;
		Kit->SetVectorParameterValue(TEXT("Cloth"), Lin(Staff == 2 || !bSuit ? So : Sh));
		Kit->SetVectorParameterValue(TEXT("Legs"), Lin(So));
		Kit->SetVectorParameterValue(TEXT("White"), Lin(Sh2) * 0.9f);
		Kit->SetVectorParameterValue(TEXT("Accent"), Lin(Staff == 2 ? Sh : Sh2));
		Kit->SetVectorParameterValue(TEXT("Bib"), Over);
	}
	Own = (Roll(11) % 1000) / 1000.f;
	if (Staff == 1) { static int32 Bench = 0; static const int8 Order[8] = {0, 3, 1, 5, 2, 4, 0, 5}; Sits = Order[Bench++ % 8]; }
	Kit->SetVectorParameterValue(TEXT("PoseA"), FLinearColor(0, 0, 0, Own));
	Lead->SetMaterial(0, Kit);

	// ---- skin: the baked face keeps its own detail and moves part of the way to the tone the game chose
	static const TCHAR* Tones[8] = {TEXT("f7d9c4"), TEXT("f3cdb0"), TEXT("e8b993"), TEXT("d6a075"), TEXT("a9724a"), TEXT("7a4b2e"), TEXT("4f3021"), TEXT("f3cdb0")};
	const float Light = FMath::Clamp(FMath::Sqrt(0.5f * Lin(Tones[Skin]).GetLuminance() / Hd->Cheek.GetLuminance()), 0.75f, 1.25f) * (0.95f + 0.1f * (Roll(2) % 100) / 100.f);
	const float Warm = 0.04f * ((Roll(8) % 100) / 50.f - 1);
	const FLinearColor Tint = bParade ? FLinearColor::White : FLinearColor(Light * (1 + Warm), Light, Light * (1 - Warm));
	const FLinearColor Limb(Tint.R * Hd->Neck.R / BodySkin.R, Tint.G * Hd->Neck.G / BodySkin.G, Tint.B * Hd->Neck.B / BodySkin.B);
	const float Wet = 0.88f + 0.12f * (Roll(3) % 100) / 100.f;
	UMaterialInstanceDynamic* Arms = Mat(Ml);
	Arms->SetVectorParameterValue(TEXT("Tint"), Limb);
	Arms->SetScalarParameterValue(TEXT("Wet"), Wet);
	Lead->SetMaterial(1, Arms);

	USkeletalMeshComponent* Face = Follow();
	Put(Face, HeadMesh, true);
	UMaterialInstanceDynamic* Fm = Mat(Mh);
	for (const TCHAR* T : {TEXT("BC"), TEXT("N"), TEXT("S")})
	{
		if (UTexture2D* Tx = Asset<UTexture2D>(FString::Printf(TEXT("T_Head_%s_%s"), *Sk, T))) { Fm->SetTextureParameterValue(T, Tx); }
	}
	static const TMap<FString, FString> HairC = {{TEXT("k"), TEXT("17130f")}, {TEXT("n"), TEXT("2e1e14")}, {TEXT("b"), TEXT("4d3120")}, {TEXT("l"), TEXT("86603a")}, {TEXT("y"), TEXT("c9a868")}, {TEXT("r"), TEXT("a3512a")}, {TEXT("g"), TEXT("8b8b88")}, {TEXT("w"), TEXT("ece2c4")}};
	FString Hc, Hs;
	L.TryGetStringField(TEXT("hc"), Hc);
	L.TryGetStringField(TEXT("hs"), Hs);
	const FString* Hx = HairC.Find(Hc);
	const FLinearColor Hair = Lin(Hx ? *Hx : FString(TEXT("2e1e14")));
	const TCHAR St = Hs.Len() ? Hs[0] : 's';
	const bool bDark = Skin >= 4 && Skin <= 6;
	FLinearColor Bw(0, 0, 0, 0), Bd(0, 0, 0, 0), Sc(0, 0, 0, 0);
	Bw.Component(static_cast<int32>(Int(L, TEXT("brow")) & 3)) = 0.95f;
	const int32 Beard = Int(L, TEXT("bd"));
	if (Beard == 1) { Bd.R = 0.3f; }
	else if (Beard == 2) { if (Roll(4) % 3 == 0) { Bd.B = 0.85f; Bd.R = 0.25f; } else { Bd.R = 0.8f; } }
	else if (Beard >= 3) { Bd.G = 0.92f; }
	if (bParade) { Bd = Sc = FLinearColor(0, 0, 0, 0); }
	switch (bParade ? 'b' : St)
	{
	case 'b': break;
	case 'x': (bDark ? Sc.G : Sc.R) = 0.45f; break;
	case 't': Sc.R = 0.6f; break;
	case 'f': if (bDark) { (Roll(5) % 2 ? Sc.B : Sc.G) = 0.95f; } else { Sc.R = 0.92f; } break;
	case 'e': case 'l': case 'd': Sc.G = 0.6f; break;
	default: (bDark ? Sc.G : Sc.R) = 0.55f; break;
	}
	Fm->SetVectorParameterValue(TEXT("Tint"), Tint);
	Fm->SetScalarParameterValue(TEXT("Wet"), Wet);
	Fm->SetVectorParameterValue(TEXT("Hair"), Hair * 0.85f);
	Fm->SetVectorParameterValue(TEXT("BrowW"), Bw);
	Fm->SetVectorParameterValue(TEXT("BeardW"), Bd);
	Fm->SetVectorParameterValue(TEXT("ScalpW"), Sc);
	Face->SetMaterial(0, Fm);
	UMaterialInstanceDynamic* Em = Mat(Me);
	static const TCHAR* Iris[4] = {TEXT("4a3220"), TEXT("4f6d7d"), TEXT("5d7350"), TEXT("33241a")};
	FLinearColor Ic = Lin(Skin > 2 && Skin < 7 ? TEXT("2c1a10") : Iris[Int(L, TEXT("eye")) & 3]);
	Ic.A = 0.8f;
	Em->SetVectorParameterValue(TEXT("Iris"), Ic);
	Face->SetMaterial(1, Em);
	UMaterialInstanceDynamic* Lm = Mat(Ms);
	Face->SetMaterial(2, Lm);
	FaceMats = {Fm, Lm};
	for (UMaterialInstanceDynamic* M : FaceMats) { M->SetVectorParameterValue(TEXT("EyeAt"), Hf->Eye); M->SetVectorParameterValue(TEXT("MouthAt"), Hf->Mouth); }

	// ---- hair
	const TArray<FString> Try = bParade ? TArray<FString>() : HairTry(St, H);
	FString Style;
	for (const FString& S : Try)
	{
		if (USkeletalMesh* Hm = Asset<USkeletalMesh>(TEXT("SKM_Hair_") + X + TEXT("_") + S))
		{
			static const TMap<FString, FString> Files = {{TEXT("s0"), TEXT("Hair_S_Clean")}, {TEXT("s1"), TEXT("Hair_S_Casual")}, {TEXT("q0"), TEXT("Hair_S_SweptUp")}, {TEXT("q1"), TEXT("Hair_S_SideSweptFringe")}, {TEXT("w"), TEXT("Hair_S_Messy")}, {TEXT("g"), TEXT("Hair_S_SlickBack")}, {TEXT("m"), TEXT("Hair_S_PulledBack")}, {TEXT("c"), TEXT("Hair_S_CurlyFade")}, {TEXT("h0"), TEXT("Hair_S_AfroFade")}, {TEXT("h1"), TEXT("Hair_S_Coil")}, {TEXT("a"), TEXT("Hair_L_AfroCurly")}, {TEXT("e"), TEXT("Hair_S_Cornrows")}, {TEXT("l"), TEXT("Hair_M_TwistedBraids")}};
			USkeletalMeshComponent* P = Follow();
			Put(P, Hm, false);
			const TCHAR* Kinds[2] = {TEXT("Cards"), TEXT("Helmet")};
			for (int32 I = 0; I < 2; ++I)
			{
				if (UMaterialInterface* B = Asset<UMaterialInterface>(FString::Printf(TEXT("MI_%s_%s"), *Files[S], Kinds[I])))
				{
					UMaterialInstanceDynamic* M = Mat(B);
					M->SetVectorParameterValue(TEXT("Color"), Hair);
					P->SetMaterial(I, M);
				}
			}
			Style = S;
			break;
		}
	}
	WhoId = static_cast<int32>(Int(Who, TEXT("id")));
	Grip = 0.35f + 0.5f * (Roll(7) % 100) / 100.f;
	SetLod(2);
	UE_LOG(LogVFAthlete, Log, TEXT("player %lld: head %s, hair %s, skin %d"), Int(Who, TEXT("id")), *X, *Style, Skin);
	return true;
}

void FVFAthlete::SetLod(int32 Want)
{
	Want = FMath::Clamp(Want, 0, 3);
	if (Want == Lod) { return; }
	Lod = Want;
	Lead->SetForcedLOD(Want + 1);
	for (USkinnedMeshComponent* P : Parts) { P->SetForcedLOD(Want + 1); }
}

void FVFAthlete::SetMark(const TArray<FColor>& Crop)
{
	if (Crop.Num() != CropW * CropH || !Kit) { return; }
	const FVector A(Shirt.R, Shirt.G, Shirt.B), D = FVector(NumC.R, NumC.G, NumC.B) - A;
	const double Len = FMath::Max(1.0, D.SizeSquared());
	TArray<float> Key;
	Key.SetNumUninitialized(Crop.Num());
	for (int32 I = 0; I < Crop.Num(); ++I)
	{
		const FColor& C = Crop[I];
		Key[I] = FMath::Clamp(static_cast<float>(((FVector(C.R, C.G, C.B) - A) | D) / Len), 0.f, 1.f);
		if (bPattern && FMath::Abs(I % CropW - CropW / 2) > 76) { Key[I] = 0; } // beside the plain panel the shirt's own pattern begins
	}
	// four times finer: smooth edges instead of the picture's pixels
	const int32 S = 4, W = CropW * S, H = CropH * S;
	const auto At = [&Key](int32 X, int32 Y) { return Key[FMath::Clamp(Y, 0, CropH - 1) * CropW + FMath::Clamp(X, 0, CropW - 1)]; };
	const auto Cub = [](float P, float Q, float R, float T, float F) { return Q + 0.5f * F * (R - P + F * (2 * P - 5 * Q + 4 * R - T + F * (3 * (Q - R) + T - P))); };
	TArray<uint8> Px;
	Px.SetNumUninitialized(W * H);
	ParallelFor(H, [&](int32 Y)
	{
		const float V = (Y + 0.5f) / S - 0.5f;
		const int32 J = FMath::FloorToInt(V);
		for (int32 X = 0; X < W; ++X)
		{
			const float U = (X + 0.5f) / S - 0.5f;
			const int32 I = FMath::FloorToInt(U);
			float R[4];
			for (int32 N = 0; N < 4; ++N) { R[N] = Cub(At(I - 1, J + N - 1), At(I, J + N - 1), At(I + 1, J + N - 1), At(I + 2, J + N - 1), U - I); }
			Px[Y * W + X] = static_cast<uint8>(255 * FMath::SmoothStep(0.36f, 0.64f, Cub(R[0], R[1], R[2], R[3], V - J)));
		}
	});
	Mark = UTexture2D::CreateTransient(W, H, PF_G8);
	if (!Mark) { return; }
	Mark->SRGB = false;
	Mark->CompressionSettings = TC_Grayscale;
	Mark->NeverStream = true;
	Mark->LODGroup = TEXTUREGROUP_Character;
	Mark->AddressX = Mark->AddressY = TA_Clamp;
	FTexturePlatformData* PD = Mark->GetPlatformData();
	int32 Mw = W, Mh = H;
	for (int32 K = 0;; ++K)
	{
		if (K > 0) { PD->Mips.Add(new FTexture2DMipMap(Mw, Mh, 1)); }
		FTexture2DMipMap& M = PD->Mips[K];
		M.BulkData.Lock(LOCK_READ_WRITE);
		FMemory::Memcpy(M.BulkData.Realloc(Px.Num()), Px.GetData(), Px.Num());
		M.BulkData.Unlock();
		if (FMath::Min(Mw, Mh) < 8) { break; }
		const int32 Nw = Mw / 2, Nh = Mh / 2;
		TArray<uint8> Half;
		Half.SetNumUninitialized(Nw * Nh);
		for (int32 Y = 0; Y < Nh; ++Y)
		{
			for (int32 X = 0; X < Nw; ++X) { const int32 O = Y * 2 * Mw + X * 2; Half[Y * Nw + X] = static_cast<uint8>((Px[O] + Px[O + 1] + Px[O + Mw] + Px[O + Mw + 1] + 2) / 4); }
		}
		Px = MoveTemp(Half);
		Mw = Nw; Mh = Nh;
	}
	Mark->UpdateResource();
	Kit->SetTextureParameterValue(TEXT("Mark"), Mark);
}

void FVFAthlete::Pose(const FQuat* Given, const FVector* P)
{
	FQuat Q[15];
	for (int32 I = 0; I < 15; ++I) { Q[I] = Given[I]; }
	const FVFRig& R = Rig();
	const int32 N = R.Ref.Num();
	if (Lead->BoneSpaceTransforms.Num() < N) { return; }
	// the game seats everybody on the bench in one and the same way: here each has his own, and moves a little
	const auto RightOf = [&R](int32 S) { return R.Ref[R.Side[S].Thigh].GetLocation().X > 0 ? 1.0 : -1.0; };
	const auto Rise = [&](int32 J) { const FVector D = Q[J].RotateVector(FVector(0, 0, -1)); return FMath::Atan2(D.Y, -D.Z); };
	const bool bSeat = Sits >= 0 && Rise(9) > 0.9 && Rise(12) > 0.9;
	if (bSeat)
	{
		const double T = Lead->GetWorld()->GetTimeSeconds() * 0.35 + Own * 50;
		const double Slow = FMath::Sin(T) * 0.6 + FMath::Sin(T * 0.37 + 2) * 0.4, Look = FMath::Clamp(FMath::Sin(T * 0.53 + 1) * 1.6, -1.0, 1.0);
		//                         on thighs, elbows on knees, arms folded, stretched out, one hand on a knee, hands in the lap
		static const double Lean[6] = {0.02, 0.46, -0.10, -0.24, 0.16, -0.04}, Wide[6] = {0.12, 0.22, 0.10, 0.08, 0.20, 0.04}, Stretch[6] = {0, -0.12, 0.10, 0.55, 0.05, 0.22}, Side[6] = {0.03, 0, -0.03, 0.05, -0.09, 0.02};
		const auto Rx = [](double A) { return FQuat(FVector(1, 0, 0), A); };
		const auto Ry = [](double A) { return FQuat(FVector(0, 1, 0), A); };
		const auto Rz = [](double A) { return FQuat(FVector(0, 0, 1), A); };
		// positive about x lifts what hangs down to the front; the trunk stands up, so forwards is the other way round
		Q[1] = Rz(Look * 0.10) * Ry(Side[Sits] + Slow * 0.015) * Rx(-Lean[Sits] - Slow * 0.02);
		Q[2] = Rz(Look * (0.22 + 0.2 * Own)) * Rx(Lean[Sits] * 0.75 - 0.04 + Slow * 0.03);
		for (int32 S = 0; S < 2; ++S)
		{
			const int32 G = S ? 12 : 9;
			const double A = FMath::Clamp(Stretch[Sits] + (S == (Own > 0.5f) ? 0.16 : -0.06) * (Sits == 1 ? 0.4 : 1), -0.3, 0.75), Was = Rise(G), Down = FMath::Asin(FMath::Clamp(0.98 * (1 - FMath::Cos(A)), 0.0, 0.5));
			Q[G] = Rz(-RightOf(S) * (Wide[Sits] + 0.03 * Slow)) * Rx(Was - Down);
			Q[G + 1] = Rx(A - (Was - Down));
			Q[G + 2] = Rx(FMath::Max(0.0, -A) - FMath::Max(0.0, A) + (A > 0.4 ? 0.35 : 0)) * Rz(-RightOf(S) * 0.1);
		}
	}
	// the game's joints in component space, in the size of the new skeleton
	static const int32 Up[15] = {-1, 0, 1, 1, 3, 4, 1, 6, 7, 0, 9, 10, 0, 12, 13};
	FQuat W[15];
	FVector At[15];
	for (int32 I = 0; I < 15; ++I)
	{
		W[I] = Up[I] < 0 ? Q[I] : W[Up[I]] * Q[I];
		At[I] = Up[I] < 0 ? P[I] / Grow : At[Up[I]] + W[Up[I]].RotateVector(P[I]) / Grow;
	}
	const auto RefAt = [&R](int32 B) { return R.Ref[B].GetLocation(); };

	// Turned: how far a bone is turned from its rest, in component space. Moved: where it is, when it does not simply hang on its parent
	FTurns Turned;
	const FVector Fwd(0, 1, 0);

	// what the cloth has to know: folds follow the trunk, the thighs and the arms
	if (Kit && Lod < 2)
	{
		const auto Up3 = [&](int32 J) { const FVector D = Q[J].RotateVector(FVector(0, 0, -1)); return static_cast<float>(D.Y > 0 ? 1 + D.Z : -1 - D.Z); };
		const auto Arm = [&](int32 J) { return static_cast<float>(1 + Q[J].RotateVector(FVector(0, 0, -1)).Z); };
		const bool bRight = RefAt(R.Side[0].Thigh).X > 0; // is the right leg on the side of +x
		Kit->SetVectorParameterValue(TEXT("PoseA"), FLinearColor(TwistOf(Q[1], FVector(0, 0, 1)), TwistOf(Q[1], FVector(0, 1, 0)), -TwistOf(Q[1], FVector(1, 0, 0)), Own));
		Kit->SetVectorParameterValue(TEXT("PoseB"), FLinearColor(Up3(bRight ? 9 : 12), Up3(bRight ? 12 : 9), Arm(bRight ? 3 : 6), Arm(bRight ? 6 : 3)));
	}

	// ---- trunk
	const FQuat Hips = W[0];
	FVector Drop = FVector::ZeroVector;
	const FVector HipMid = (At[9] + At[12]) / 2, RefMid = (RefAt(R.Side[0].Thigh) + RefAt(R.Side[1].Thigh)) / 2;
	FVector Sole[2];
	double Need = 0;
	for (int32 S = 0; S < 2; ++S)
	{
		const FVFRig::FSide& D = R.Side[S];
		const int32 G = S ? 12 : 9;
		Sole[S] = At[G + 2] + W[G + 2].RotateVector(FVector(0, 0, RefAt(D.Foot).Z - 7.8 / Grow));
		const FVector Hip = HipMid + Hips.RotateVector(RefAt(D.Thigh) - RefMid);
		const double Max = ((RefAt(D.Calf) - RefAt(D.Thigh)).Size() + (RefAt(D.Foot) - RefAt(D.Calf)).Size()) * 0.999;
		const double Flat = (Sole[S] - Hip).SizeSquared2D(), High = Hip.Z - Sole[S].Z;
		if (Flat < Max * Max && Sole[S].Z < 14) { Need = FMath::Max(Need, High - FMath::Sqrt(Max * Max - Flat)); } // only a foot near the ground pulls the hips down
	}
	Drop.Z = -FMath::Min(Need, 4.0);
	const FVector PelvisAt = HipMid + Drop + Hips.RotateVector(RefAt(R.Pelvis) - RefMid);
	Turned.Add(R.Pelvis, Hips);
	static const double Share[5] = {0.12, 0.35, 0.62, 0.86, 1.0};
	for (int32 I = 0; I < 5; ++I) { Turned.Add(R.Spine[I], Hips * FQuat::Slerp(FQuat::Identity, Q[1], Share[I])); }
	const FQuat Chest = W[1];
	Turned.Add(R.Neck[0], Chest * FQuat::Slerp(FQuat::Identity, Q[2], 0.3));
	Turned.Add(R.Neck[1], Chest * FQuat::Slerp(FQuat::Identity, Q[2], 0.6));
	Turned.Add(R.Head, W[2]);

	FVector Pos = PelvisAt;
	for (int32 I = 0; I < 5; ++I)
	{
		const int32 B = R.Spine[I], A = R.Parent[B];
		Pos += Turned[A].RotateVector(RefAt(B) - RefAt(A));
	}
	const FVector ChestAt = Pos;

	// hands that hold something together go exactly where the game has them; free arms keep the game's directions
	const double Both = 1 - FMath::SmoothStep(38.0, 58.0, (At[5] - At[8]).Size() * Grow);

	for (int32 S = 0; S < 2; ++S)
	{
		const FVFRig::FSide& D = R.Side[S];
		// ---- arm
		const int32 A = S ? 6 : 3;
		const double Lu = (RefAt(D.Fore) - RefAt(D.Upper)).Size(), Lf = (RefAt(D.Hand) - RefAt(D.Fore)).Size();
		const FVector RefU = (RefAt(D.Fore) - RefAt(D.Upper)) / Lu, RefF = (RefAt(D.Hand) - RefAt(D.Fore)) / Lf;
		const FVector DirU = (At[A + 1] - At[A]).GetSafeNormal(), DirF = (At[A + 2] - At[A + 1]).GetSafeNormal();
		const FQuat Lift = FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(RefU, Chest.UnrotateVector(DirU)), 0.17);
		const FQuat Clav = Chest * Lift;
		Turned.Add(D.Clav, Clav);
		const FVector ClavAt = ChestAt + Chest.RotateVector(RefAt(D.Clav) - RefAt(R.Spine[4]));
		const FVector Shoulder = ClavAt + Clav.RotateVector(RefAt(D.Upper) - RefAt(D.Clav));
		const FVector Free = Shoulder + DirU * Lu + DirF * Lf;
		FVector Wrist = FMath::Lerp(Free, At[A + 2], Both);
		const FVector Line = (At[A + 2] - At[A]).GetSafeNormal(), Out = At[A + 1] - At[A];
		FVector Pole = Out - Line * (Out | Line) - W[A].RotateVector(Fwd) * 0.8, Point = FVector::ZeroVector, Thumb = FVector::ZeroVector;
		if (bSeat)
		{
			// hands rest on something: a thigh, a knee, each other, the other arm
			const int32 G = S ? 12 : 9;
			const double Sx = RightOf(S);
			const FVector Hp = At[G], Kn = At[G + 1], Th = (Kn - Hp).GetSafeNormal(), X(1, 0, 0), Z(0, 0, 1), Mid = (At[10] + At[13]) / 2;
			int32 How = Sits == 3 ? 5 : Sits;
			if (How == 4) { How = S == 0 ? 0 : 1; }
			Pole = X * Sx * 0.8 - Fwd * 0.55 - Z * 0.35;
			if (How == 0) { Wrist = FMath::Lerp(Hp, Kn, 0.60) + Z * 9.5 + X * Sx * 1.5; Point = (Th * 0.9 - X * Sx * 0.22 - Z * 0.20).GetSafeNormal(); Thumb = -X * Sx + Z * 0.15; }
			else if (How == 1) { Wrist = Mid + Fwd * (3 + S * 1.5) + Z * (2 + S * 2.5) + X * Sx * 8.5; Point = (-X * Sx * 0.72 + Fwd * 0.55 - Z * 0.42).GetSafeNormal(); Thumb = Z + Fwd * 0.4; Pole = X * Sx - Z * 0.6 - Fwd * 0.2; }
			else if (How == 2) { const FVector Cp = W[1].RotateVector(FVector(-Sx * (S ? 4 : 7), S ? 24.5 : 20.5, S ? 23.5 : 27.0)); Wrist = At[1] + Cp; Point = W[1].RotateVector(FVector(-Sx * 0.95, S ? -0.05 : -0.18, S ? 0.10 : 0.28)).GetSafeNormal(); Thumb = W[1].RotateVector(FVector(0, 0.15, 1)); Pole = X * Sx * 0.7 - Z * 0.8 + Fwd * 0.1; }
			else { Wrist = HipMid + Fwd * (24 + S * 2) + Z * (8.5 + S * 2.0) + X * Sx * 8; Point = (-X * Sx * 0.80 + Fwd * 0.52 - Z * 0.22).GetSafeNormal(); Thumb = Z * 0.6 + Fwd * 0.7; }
		}
		const FVector Elbow = Bend(Shoulder, Wrist, Lu, Lf, Pole);
		const FVector NewU = (Elbow - Shoulder).GetSafeNormal(), NewF = (Wrist - Elbow).GetSafeNormal();
		const FQuat Tu = Turn(NewU, bSeat ? NewF : W[A].RotateVector(Fwd), RefU, Fwd), Tf = Turn(NewF, bSeat ? -NewU : W[A + 1].RotateVector(Fwd), RefF, Fwd);
		// the old hand hangs straight down with the thumb ahead
		const FVector RefH = (RefAt(D.Finger[2][0]) - RefAt(D.Hand)).GetSafeNormal(), RefT = RefAt(D.Finger[1][0]) - RefAt(D.Finger[4][0]);
		const FQuat Th = bSeat ? Turn(Point, Thumb, RefH, RefT) : Turn(FMath::Lerp(NewF, W[A + 2].RotateVector(FVector(0, 0.08, -1)), 0.75).GetSafeNormal(), W[A + 2].RotateVector(Fwd), RefH, RefT);
		Turned.Add(D.Upper, Tu);
		Turned.Add(D.Fore, Tf);
		Turned.Add(D.Hand, Th);
		const double Ru = TwistOf(Clav.Inverse() * Tu, RefU), Rf = FMath::Clamp(TwistOf(Tf.Inverse() * Th, RefF), -1.6, 1.6);
		Turned.Add(D.UpperTw[0], Tu * FQuat(RefU, -Ru * 0.7));
		Turned.Add(D.UpperTw[1], Tu * FQuat(RefU, -Ru * 0.25));
		Turned.Add(D.ForeTw[0], Tf * FQuat(RefF, Rf * 0.35));
		Turned.Add(D.ForeTw[1], Tf * FQuat(RefF, Rf * 0.8));
		static const double Curl[5][3] = {{4, 10, 14}, {16, 20, 12}, {22, 26, 16}, {27, 30, 18}, {30, 30, 18}};
		for (int32 F = 0; F < 5; ++F)
		{
			FQuat T = Th;
			for (int32 J = 0; J < 3; ++J)
			{
				const double Deg = bKeeper ? FMath::Lerp(2.0, -8.0, Both) : Curl[F][J] * Grip * 1.4;
				T = T * FQuat(D.Hinge[F], FMath::DegreesToRadians(Deg));
				Turned.Add(D.Finger[F][J], T);
			}
		}
		// ---- leg
		const int32 G = S ? 12 : 9;
		const double Lt = (RefAt(D.Calf) - RefAt(D.Thigh)).Size(), Lc = (RefAt(D.Foot) - RefAt(D.Calf)).Size();
		const FVector RefTh = (RefAt(D.Calf) - RefAt(D.Thigh)) / Lt, RefC = (RefAt(D.Foot) - RefAt(D.Calf)) / Lc;
		const FVector Hip = PelvisAt + Hips.RotateVector(RefAt(D.Thigh) - RefAt(R.Pelvis));
		const FVector Ln = (At[G + 2] - At[G]).GetSafeNormal(), Kn = At[G + 1] - At[G];
		FVector Ankle = Sole[S];
		const FVector Knee = Bend(Hip, Ankle, Lt, Lc, Kn - Ln * (Kn | Ln) + W[G].RotateVector(Fwd) * 1.5);
		const FQuat Tt = Turn((Knee - Hip).GetSafeNormal(), W[G].RotateVector(Fwd), RefTh, Fwd), Tc = Turn((Ankle - Knee).GetSafeNormal(), W[G + 1].RotateVector(Fwd), RefC, Fwd), Tb = W[G + 2];
		Turned.Add(D.Thigh, Tt);
		Turned.Add(D.Calf, Tc);
		Turned.Add(D.Foot, Tb);
		const double Rt = TwistOf(Hips.Inverse() * Tt, RefTh), Rc = FMath::Clamp(TwistOf(Tc.Inverse() * Tb, RefC), -0.8, 0.8);
		Turned.Add(D.ThighTw[0], Tt * FQuat(RefTh, -Rt * 0.6));
		Turned.Add(D.ThighTw[1], Tt * FQuat(RefTh, -Rt * 0.2));
		Turned.Add(D.CalfTw[0], Tc * FQuat(RefC, Rc * 0.3));
		Turned.Add(D.CalfTw[1], Tc * FQuat(RefC, Rc * 0.7));
		// toes stay on the ground while the heel lifts
		const FVector Toe = Ankle + Tb.RotateVector(RefAt(D.Ball) + FVector(0, 7, 0) - RefAt(D.Foot));
		const double Under = FMath::Clamp((1.0 - Toe.Z) / 7.0, 0.0, 0.7);
		Turned.Add(D.Ball, Tb * FQuat(FVector(1, 0, 0), FMath::Asin(Under)));
	}

	Commit(Turned, PelvisAt);
}

void FVFAthlete::Commit(const FTurns& Turned, const FVector& PelvisAt)
{
	const FVFRig& R = Rig();
	// ---- to the mesh: rotations relative to the parent; everything not named keeps its rest
	for (const TPair<int32, FQuat>& T : Turned)
	{
		const int32 B = T.Key, A = R.Parent[B];
		int32 Up2 = A;
		const FQuat* Tp = nullptr;
		while (Up2 >= 0 && !(Tp = Turned.Find(Up2))) { Up2 = R.Parent[Up2]; }
		const FQuat Pq = (Tp ? *Tp : FQuat::Identity) * R.Ref[A].GetRotation();
		FTransform& X = Lead->BoneSpaceTransforms[B];
		X.SetRotation((Pq.Inverse() * (T.Value * R.Ref[B].GetRotation())).GetNormalized());
		if (B == R.Pelvis) { X.SetTranslation(R.Ref[A].InverseTransformPosition(PelvisAt)); }
	}
}

void FVFAthlete::Folds(const FQuat& Trunk, const FVector* Thigh, const FVector* Arm)
{
	if (!Kit || Lod > 1) { return; }
	const auto Lift = [](const FVector& D) { return static_cast<float>(D.Y > 0 ? 1 + D.Z : -1 - D.Z); };
	const int32 A = Rig().Ref[Rig().Side[0].Thigh].GetLocation().X > 0 ? 0 : 1, B = 1 - A; // A: the leg on the side of +x
	Kit->SetVectorParameterValue(TEXT("PoseA"), FLinearColor(TwistOf(Trunk, FVector(0, 0, 1)), TwistOf(Trunk, FVector(0, 1, 0)), -TwistOf(Trunk, FVector(1, 0, 0)), Own));
	Kit->SetVectorParameterValue(TEXT("PoseB"), FLinearColor(Lift(Thigh[A]), Lift(Thigh[B]), 1 + Arm[A].Z, 1 + Arm[B].Z));
}

namespace
{
	// the dressing room's joints at rest, in metres as the game has them: x to the left, y up, z ahead. Only the left side; the right one mirrors it
	enum { rPelvis, rSpine, rChest, rNeck, rHead, rSide0 = 10, rSides = 17, oClav = 0, oUpper, oFore, oWrist, oHand, oFa, oFb = oFa + 4, oThumb = oFb + 4, oThigh, oShin, oFoot };
	const FVector RestClav(0.0238, 1.4717, 0.0275), RestUpper(0.213, 1.4413, 0.0226), RestFore(0.3811, 1.2453, 0.0198), RestHand(0.518, 1.115, 0.213);
	const FVector RestFa[4] = {{0.5499, 1.0736, 0.3223}, {0.5688, 1.0604, 0.3028}, {0.5773, 1.0512, 0.2834}, {0.5785, 1.0398, 0.2616}};
	const FVector RestFb[4] = {{0.5534, 1.0569, 0.3465}, {0.5767, 1.0311, 0.3274}, {0.5872, 1.0232, 0.3004}, {0.5853, 1.0186, 0.271}};
	FVector Here(const FVector& V, double Sx) { return FVector(V.X * Sx, V.Z, V.Y) * 100; }
	/** Keeps a point at least Out away from the line A-B; when it is only a little further off than that, puts it down on it. */
	FVector Rest(const FVector& P, const FVector& A, const FVector& B, double Out, double Reach, const FVector& Up)
	{
		const FVector C = FMath::ClosestPointOnSegment(P, A, B);
		const FVector D = P - C;
		const double L = D.Size();
		if (L > Out + Reach) { return P; }
		const FVector N = L > 1 ? D / L : Up;
		const double Pull = L < Out ? 1 : 1 - FMath::SmoothStep(Out + Reach * 0.4, Out + Reach, L);
		return FMath::Lerp(P, C + N * Out, Pull);
	}
}

void FVFAthlete::PoseRoom(const FQuat* Q, const FVector* P0, const float* Face)
{
	const FVFRig& R = Rig();
	if (Lead->BoneSpaceTransforms.Num() < R.Ref.Num()) { return; }
	const auto RefAt = [&R](int32 B) { return R.Ref[B].GetLocation(); };
	const auto P = [&](int32 I) { return P0[I] / Grow; };
	const FVector Fwd(0, 1, 0);
	FTurns Turned;
	const FQuat Hips = Q[rPelvis], Chest = Q[rChest];
	const FVector RefMid = (RefAt(R.Side[0].Thigh) + RefAt(R.Side[1].Thigh)) / 2, HipMid = (P(rSide0 + oThigh) + P(rSide0 + rSides + oThigh)) / 2;
	const FVector PelvisAt = HipMid + Hips.RotateVector(RefAt(R.Pelvis) - RefMid);
	Turned.Add(R.Pelvis, Hips);
	const FQuat Sp[5] = {FQuat::Slerp(Hips, Q[rSpine], 0.45), Q[rSpine], FQuat::Slerp(Q[rSpine], Chest, 0.45), FQuat::Slerp(Q[rSpine], Chest, 0.85), Chest};
	for (int32 I = 0; I < 5; ++I) { Turned.Add(R.Spine[I], Sp[I]); }
	Turned.Add(R.Neck[0], FQuat::Slerp(Chest, Q[rNeck], 0.7));
	Turned.Add(R.Neck[1], FQuat::Slerp(Q[rNeck], Q[rHead], 0.4));
	Turned.Add(R.Head, Q[rHead]);
	FVector ChestAt = PelvisAt;
	for (int32 I = 0; I < 5; ++I) { const int32 B = R.Spine[I], A = R.Parent[B]; ChestAt += Turned[A].RotateVector(RefAt(B) - RefAt(A)); }

	// ---- legs first: hands rest on them
	FVector Hip[2], Knee[2], ThighDir[2], ArmDir[2];
	for (int32 S = 0; S < 2; ++S)
	{
		const FVFRig::FSide& D = R.Side[S];
		const int32 J = rSide0 + (S ? 0 : rSides);
		const double Lt = (RefAt(D.Calf) - RefAt(D.Thigh)).Size(), Lc = (RefAt(D.Foot) - RefAt(D.Calf)).Size();
		const FVector RefTh = (RefAt(D.Calf) - RefAt(D.Thigh)) / Lt, RefC = (RefAt(D.Foot) - RefAt(D.Calf)) / Lc;
		Hip[S] = PelvisAt + Hips.RotateVector(RefAt(D.Thigh) - RefAt(R.Pelvis));
		FVector Ankle = P(J + oFoot) + Q[J + oFoot].RotateVector(FVector(0, 0, RefAt(D.Foot).Z - 7.45 / Grow));
		const FVector Ln = (Ankle - Hip[S]).GetSafeNormal(), Kn = P(J + oShin) - Hip[S];
		Knee[S] = Bend(Hip[S], Ankle, Lt, Lc, Kn - Ln * (Kn | Ln) + Q[J + oThigh].RotateVector(Fwd));
		ThighDir[S] = (Knee[S] - Hip[S]).GetSafeNormal();
		const FQuat Tt = Turn(ThighDir[S], Q[J + oThigh].RotateVector(Fwd), RefTh, Fwd), Tc = Turn((Ankle - Knee[S]).GetSafeNormal(), Q[J + oShin].RotateVector(Fwd), RefC, Fwd), Tb = Q[J + oFoot];
		Turned.Add(D.Thigh, Tt); Turned.Add(D.Calf, Tc); Turned.Add(D.Foot, Tb); Turned.Add(D.Ball, Tb);
		const double Rt = TwistOf(Hips.Inverse() * Tt, RefTh), Rc = FMath::Clamp(TwistOf(Tc.Inverse() * Tb, RefC), -0.8, 0.8);
		Turned.Add(D.ThighTw[0], Tt * FQuat(RefTh, -Rt * 0.6)); Turned.Add(D.ThighTw[1], Tt * FQuat(RefTh, -Rt * 0.2));
		Turned.Add(D.CalfTw[0], Tc * FQuat(RefC, Rc * 0.3)); Turned.Add(D.CalfTw[1], Tc * FQuat(RefC, Rc * 0.7));
	}

	// ---- the hands: first where they want to be, with all their fingers, then away from chest and face, then the arms after them
	struct FHandAt { FVector Shoulder, Wrist; FQuat Clav, Th; FQuat T[5][3]; FVector Pt[8]; int32 Num = 0; } Hd[2];
	for (int32 S = 0; S < 2; ++S)
	{
		const FVFRig::FSide& D = R.Side[S];
		FHandAt& X = Hd[S];
		const double Sx = S ? 1 : -1;
		const int32 J = rSide0 + (S ? 0 : rSides);
		X.Clav = Q[J + oClav];
		X.Shoulder = ChestAt + Chest.RotateVector(RefAt(D.Clav) - RefAt(R.Spine[4])) + X.Clav.RotateVector(RefAt(D.Upper) - RefAt(D.Clav));
		// the hand's own frame here and there, then the fingers in it
		const FVector SrcH = (Here(RestFa[1], Sx) - Here(RestHand, Sx)).GetSafeNormal(), SrcT = Here(RestFa[0], Sx) - Here(RestFa[3], Sx);
		const FVector RefH = (RefAt(D.Finger[2][0]) - RefAt(D.Hand)).GetSafeNormal(), RefT = RefAt(D.Finger[1][0]) - RefAt(D.Finger[4][0]);
		const FQuat Qh = Q[J + oHand], To = Turn(RefH, RefT, SrcH, SrcT); // To: from the game's hand to this one, both at rest
		X.Th = Qh * To.Inverse();
		X.Wrist = P(J + oHand);
		for (int32 F = 0; F < 5; ++F)
		{
			const FVector RefD = (RefAt(D.Finger[F][1]) - RefAt(D.Finger[F][0])).GetSafeNormal();
			const auto Mine = [&](int32 I) { return To * (Qh.Inverse() * Q[I]) * To.Inverse(); };
			if (F == 0)
			{
				X.T[0][0] = X.Th * Mine(J + oThumb);
				X.T[0][1] = X.T[0][0] * FQuat(D.Hinge[0], 0.12); X.T[0][2] = X.T[0][0] * FQuat(D.Hinge[0], 0.24);
			}
			else
			{
				const FQuat Fix = FQuat::FindBetweenNormals(RefD, To.RotateVector((Here(RestFb[F - 1], Sx) - Here(RestFa[F - 1], Sx)).GetSafeNormal()));
				const FQuat A = Mine(J + oFa + F - 1) * Fix, B = Mine(J + oFb + F - 1) * Fix;
				X.T[F][0] = X.Th * FQuat::Slerp(Fix, A, 0.9); X.T[F][1] = X.Th * FQuat::Slerp(A, B, 0.75);
				X.T[F][2] = X.Th * (B * FQuat::Slerp(FQuat::Identity, A.Inverse() * B, 0.45));
				if (bKeeper) { for (int32 K = 0; K < 3; ++K) { X.T[F][K] = FQuat::Slerp(X.T[F][K], X.Th * Fix, 0.35); } } // stiff gloves do not close all the way
			}
			// from the wrist to the last joint and to the tip
			FVector O = X.Th.RotateVector(RefAt(D.Finger[F][0]) - RefAt(D.Hand)) + X.T[F][0].RotateVector(RefAt(D.Finger[F][1]) - RefAt(D.Finger[F][0]));
			O += X.T[F][1].RotateVector(RefAt(D.Finger[F][2]) - RefAt(D.Finger[F][1]));
			X.Pt[X.Num++] = O + X.T[F][2].RotateVector((RefAt(D.Finger[F][2]) - RefAt(D.Finger[F][1])).GetSafeNormal() * 2.2);
		}
		X.Pt[X.Num++] = X.Th.RotateVector(RefH) * 8; X.Pt[X.Num++] = X.Th.RotateVector(RefH) * 3; X.Pt[X.Num++] = X.Th.RotateVector(RefAt(D.Finger[4][0]) - RefAt(D.Hand));
		// a palm that lies on a thigh lies on this body's thigh, whatever its size
		const FVector Palm = X.Wrist + X.Pt[5];
		FVector To2 = Palm;
		for (int32 L = 0; L < 2; ++L) { To2 = Rest(To2, Hip[L], Knee[L] + ThighDir[L] * 4, bKeeper ? 9.9 : 9.2, 3.2, FVector(0, 0, 1)); }
		X.Wrist += (To2 - Palm).GetClampedToMaxSize(6);
	}
	{
		// how far the front of the shirt is from the spine, every 6 cm from the hips up (staff.py prints it)
		static const double Front[12] = {17.2, 17.0, 16.6, 16.2, 15.9, 15.6, 15.5, 15.2, 14.0, 12.4, 10.8, 7.6};
		const FQuat Hq = Q[rHead];
		FVector HeadAt = ChestAt;
		{ const int32 Ch[4] = {R.Spine[4], R.Neck[0], R.Neck[1], R.Head}; for (int32 K = 0; K < 3; ++K) { HeadAt += Turned[Ch[K]].RotateVector(RefAt(Ch[K + 1]) - RefAt(Ch[K])); } }
		const double Thick = bKeeper ? 1.7 : 1.1;
		const auto Trunk = [&](const FVector& X)
		{
			// seen from the chest; from the hips when it is that low
			const FQuat *T = &Chest; FVector At = ChestAt; int32 Bone = R.Spine[4];
			FVector L = T->UnrotateVector(X - At) + RefAt(Bone);
			if (L.Z < 116) { T = &Sp[1]; Bone = R.Spine[1]; At = PelvisAt + Hips.RotateVector(RefAt(R.Spine[0]) - RefAt(R.Pelvis)) + Sp[0].RotateVector(RefAt(R.Spine[1]) - RefAt(R.Spine[0])); L = T->UnrotateVector(X - At) + RefAt(Bone); }
			if (L.Y < -2 || L.Z < 84 || L.Z > 150 || FMath::Abs(L.X) > 18.5) { return FVector::ZeroVector; }
			const double Z = (L.Z - 84) / 6, U = L.X / 18.5;
			const int32 I = FMath::Clamp(FMath::FloorToInt(Z), 0, 10);
			const double Y = FMath::Lerp(Front[I], Front[I + 1], Z - I) * FMath::Pow(1 - U * U, 0.42) + Thick;
			return L.Y < Y ? T->RotateVector(FVector(0, Y - L.Y, 0)) : FVector::ZeroVector;
		};
		const auto Skull = [&](const FVector& X)
		{
			const FVector C(0, 3.4, 161.5), Ra(8.2 + Thick, 10.0 + Thick, 12.2 + Thick);
			const FVector L = Hq.UnrotateVector(X - HeadAt) + RefAt(R.Head) - C, N = L / Ra;
			const double Len = N.Size();
			if (Len >= 1 || Len < 1e-3) { return FVector::ZeroVector; }
			const FVector On = L / Len; // on the skin, straight out from the middle; from inside the face always forwards
			return Hq.RotateVector(L.Y > 0 ? FMath::Lerp(On - L, FVector(0, Ra.Y * FMath::Sqrt(FMath::Max(0.0, 1 - N.X * N.X - N.Z * N.Z)) - L.Y, 0), 0.6) : On - L);
		};
		const bool bTwo = (Hd[0].Wrist + Hd[0].Pt[5] - Hd[1].Wrist - Hd[1].Pt[5]).Size() < 13; // hands that hold each other move together
		for (int32 Pass = 0; Pass < 3; ++Pass)
		{
			FVector By[2];
			for (int32 S = 0; S < 2; ++S)
			{
				By[S] = FVector::ZeroVector;
				for (int32 K = 0; K < Hd[S].Num; ++K)
				{
					const FVector X = Hd[S].Wrist + Hd[S].Pt[K];
					for (const FVector& V : {Trunk(X), Skull(X)}) { if (V.SizeSquared() > By[S].SizeSquared()) { By[S] = V; } }
				}
			}
			if (bTwo) { By[0] = By[1] = By[0].SizeSquared() > By[1].SizeSquared() ? By[0] : By[1]; }
			for (int32 S = 0; S < 2; ++S) { Hd[S].Wrist += By[S].GetClampedToMaxSize(9); }
		}
	}

	for (int32 S = 0; S < 2; ++S)
	{
		const FVFRig::FSide& D = R.Side[S];
		const int32 J = rSide0 + (S ? 0 : rSides);
		const double Lu = (RefAt(D.Fore) - RefAt(D.Upper)).Size(), Lf = (RefAt(D.Hand) - RefAt(D.Fore)).Size();
		const FVector RefU = (RefAt(D.Fore) - RefAt(D.Upper)) / Lu, RefF = (RefAt(D.Hand) - RefAt(D.Fore)) / Lf;
		const FQuat Clav = Hd[S].Clav, Th = Hd[S].Th;
		const FVector Shoulder = Hd[S].Shoulder;
		FVector Wrist = Hd[S].Wrist;
		Turned.Add(D.Clav, Clav);
		const FVector Line = (Wrist - Shoulder).GetSafeNormal(), Out = P(J + oFore) - Shoulder;
		const FVector Elbow = Bend(Shoulder, Wrist, Lu, Lf, Out - Line * (Out | Line));
		const FVector NewU = (Elbow - Shoulder).GetSafeNormal(), NewF = (Wrist - Elbow).GetSafeNormal();
		const FQuat Tu = Turn(NewU, Q[J + oUpper].RotateVector(Fwd), RefU, Fwd), Tf = Turn(NewF, Q[J + oFore].RotateVector(Fwd), RefF, Fwd);
		Turned.Add(D.Upper, Tu); Turned.Add(D.Fore, Tf); Turned.Add(D.Hand, Th);
		const double Ru = TwistOf(Clav.Inverse() * Tu, RefU), Rf = FMath::Clamp(TwistOf(Tf.Inverse() * Th, RefF), -1.7, 1.7);
		Turned.Add(D.UpperTw[0], Tu * FQuat(RefU, -Ru * 0.7)); Turned.Add(D.UpperTw[1], Tu * FQuat(RefU, -Ru * 0.25));
		Turned.Add(D.ForeTw[0], Tf * FQuat(RefF, Rf * 0.35)); Turned.Add(D.ForeTw[1], Tf * FQuat(RefF, Rf * 0.8));
		for (int32 F = 0; F < 5; ++F) { for (int32 K = 0; K < 3; ++K) { Turned.Add(D.Finger[F][K], Hd[S].T[F][K]); } }
		ArmDir[S] = Chest.UnrotateVector(NewU);
	}
	FVector Hanging[2] = {Hips.UnrotateVector(ThighDir[0]), Hips.UnrotateVector(ThighDir[1])};
	Folds(Hips.Inverse() * Chest, Hanging, ArmDir);
	Commit(Turned, PelvisAt);

	// ---- the face moves in its material: lids, brows, corners of the mouth, jaw
	const FQuat World = Lead->GetComponentQuat() * Q[rHead];
	const FVector Ax = World.RotateVector(FVector(1, 0, 0)), Ay = World.RotateVector(FVector(0, 1, 0)), Az = World.RotateVector(FVector(0, 0, 1));
	const float Sc = Lead->GetComponentScale().Z;
	for (UMaterialInstanceDynamic* M : FaceMats)
	{
		M->SetVectorParameterValue(TEXT("Face"), FLinearColor(Face[0], Face[1], Face[2] - Face[3], Face[4]));
		M->SetVectorParameterValue(TEXT("HeadX"), FLinearColor(Ax.X, Ax.Y, Ax.Z, Sc)); M->SetVectorParameterValue(TEXT("HeadY"), FLinearColor(Ay.X, Ay.Y, Ay.Z, 0)); M->SetVectorParameterValue(TEXT("HeadZ"), FLinearColor(Az.X, Az.Y, Az.Z, 0));
	}
}
