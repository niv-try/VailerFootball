// The detailed stand: takes the rows and the fans the game sends for one straight stand and builds steps, seats, people, rails, boxes and roof from them.
#include "VFDirector.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"

DEFINE_LOG_CATEGORY_STATIC(LogVFStand, Log, All);

namespace
{
	template <class T> T* Asset(const FString& N) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("/Game/VF/Stadium/%s.%s"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet); }

	/** Collects triangles. Unreal's front faces are clockwise, so every face is turned to its normal here. */
	struct FMk
	{
		TArray<FVector3f> P, N;
		TArray<FVector2f> U;
		TArray<uint32> I;
		void Quad(FVector3f A, FVector3f B, FVector3f C, FVector3f D, const FVector3f& Nr)
		{
			if ((FVector3f::CrossProduct(B - A, C - A) | Nr) > 0) { Swap(B, D); }
			const uint32 K = P.Num();
			P.Append({A, B, C, D}); N.Append({Nr, Nr, Nr, Nr});
			U.Append({FVector2f(0, 0), FVector2f(1, 0), FVector2f(1, 1), FVector2f(0, 1)});
			I.Append({K, K + 1, K + 2, K, K + 2, K + 3});
		}
		void Quad(const FVector3f& A, const FVector3f& B, const FVector3f& C, const FVector3f& D, const FVector3f& Out, bool) { Quad(A, B, C, D, ((FVector3f::CrossProduct(B - A, C - A) | Out) > 0 ? 1.f : -1.f) * FVector3f::CrossProduct(B - A, C - A).GetSafeNormal()); }
		void Box(const FVector3f& L, const FVector3f& H, bool bBottom = true)
		{
			const FVector3f C[8] = {{L.X, L.Y, L.Z}, {H.X, L.Y, L.Z}, {H.X, H.Y, L.Z}, {L.X, H.Y, L.Z}, {L.X, L.Y, H.Z}, {H.X, L.Y, H.Z}, {H.X, H.Y, H.Z}, {L.X, H.Y, H.Z}};
			Quad(C[4], C[5], C[6], C[7], {0, 0, 1});
			if (bBottom) { Quad(C[0], C[1], C[2], C[3], {0, 0, -1}); }
			Quad(C[0], C[1], C[5], C[4], {0, -1, 0}); Quad(C[2], C[3], C[7], C[6], {0, 1, 0});
			Quad(C[0], C[3], C[7], C[4], {-1, 0, 0}); Quad(C[1], C[2], C[6], C[5], {1, 0, 0});
		}
		void Tube(const FVector3f& A, const FVector3f& B, float R, int32 S = 6)
		{
			const FVector3f D = (B - A).GetSafeNormal(), X = FVector3f::CrossProduct(D, FMath::Abs(D.Z) < 0.9f ? FVector3f(0, 0, 1) : FVector3f(1, 0, 0)).GetSafeNormal(), Y = FVector3f::CrossProduct(D, X);
			const uint32 K = P.Num();
			for (int32 J = 0; J < S; ++J)
			{
				const float T = 2 * PI * J / S;
				const FVector3f O = X * FMath::Cos(T) + Y * FMath::Sin(T);
				P.Append({A + O * R, B + O * R}); N.Append({O, O}); U.Append({FVector2f(0, 0), FVector2f(0, 1)});
			}
			const bool bTurn = (FVector3f::CrossProduct(P[K + 1] - P[K], P[K + 2] - P[K]) | N[K]) > 0;
			for (int32 J = 0; J < S; ++J)
			{
				const uint32 A0 = K + J * 2, A1 = A0 + 1, B0 = K + ((J + 1) % S) * 2, B1 = B0 + 1;
				if (bTurn) { I.Append({A0, B0, A1, A1, B0, B1}); } else { I.Append({A0, A1, B0, A1, B1, B0}); }
			}
		}
	};
	uint32 Mix(uint32 A) { A ^= A >> 16; A *= 0x7feb352du; A ^= A >> 15; A *= 0x846ca68bu; return A ^ (A >> 16); }
	float Rand(uint32 A) { return (Mix(A) & 0xffffff) / 16777216.f; }

	struct FHeadTone { const TCHAR* Id; FLinearColor Cheek, Neck; };
	const FHeadTone Tones[] = {
#include "VFHeads.inl"
	};
	constexpr int32 NumFans = 10;
	const TCHAR* FanHeads = TEXT("PAHBCIGEJP");
}

namespace
{
	/** Where one part of the bowl stands. Straight parts run along u in cm, corners along u in degrees; r is the way out from the corner's centre, or from the line that joins the centres. */
	struct FPlace
	{
		bool bArc = false;
		FVector2f C = FVector2f::ZeroVector;
		float A0 = 0;		// which way is out at u = 0, in degrees
		float U0 = 0, U1 = 90;
		float Shift = 0;	// a corner ends this much further out than it begins: the stands beside it do not start equally far from the pitch
		float Move(float U) const { return bArc ? Shift * FMath::SmoothStep(0.f, 1.f, U / 90) : 0; }
		FVector2f Out(float U) const { const float A = FMath::DegreesToRadians(bArc ? A0 - U : A0); return FVector2f(FMath::Cos(A), FMath::Sin(A)); }
		FVector3f At(float U, float Dx, float R, float Z) const
		{
			const FVector2f O = Out(U), T(O.Y, -O.X), P = C + T * (bArc ? Dx : U + Dx) + O * (R + Move(U));
			return FVector3f(P.X, P.Y, Z);
		}
		/** cm along the stand between two u, at the distance r */
		float Way(float A, float B, float R) const { return bArc ? FMath::DegreesToRadians(B - A) * (R + Move(B)) : B - A; }
		float Yaw(float U) const { return 180 + (bArc ? A0 - U : A0) - 90; }
	};

	/** Triangles in the space of one part */
	struct FPen
	{
		FMk& M;
		const FPlace& L;
		void Each(float A, float B, TFunctionRef<void(float, float)> F) const
		{
			const int32 N = L.bArc ? FMath::Max(1, FMath::CeilToInt((B - A) / 6 - 0.01f)) : 1;
			for (int32 K = 0; K < N; ++K) { F(FMath::Lerp(A, B, static_cast<float>(K) / N), FMath::Lerp(A, B, static_cast<float>(K + 1) / N)); }
		}
		void Face(const FVector3f& A, const FVector3f& B, const FVector3f& C, const FVector3f& D, const FVector3f& To) { M.Quad(A, B, C, D, To, true); }
		/** A band from (r0, z0) to (r1, z1) all along; To: which way it looks, out and up. UV: metres along, 0 to 1 across */
		void Strip(float A, float B, float R0, float Z0, float R1, float Z1, float ToOut, float ToUp)
		{
			Each(A, B, [&](float P, float Q)
			{
				const FVector2f O = L.Out((P + Q) / 2);
				const int32 K = M.U.Num();
				Face(L.At(P, 0, R0, Z0), L.At(Q, 0, R0, Z0), L.At(Q, 0, R1, Z1), L.At(P, 0, R1, Z1), FVector3f(O.X * ToOut, O.Y * ToOut, ToUp));
				const float Up = L.Way(0, P, R0) / 100, Uq = L.Way(0, Q, R0) / 100;
				for (int32 J = 0; J < 4; ++J) // the face may have been turned round, so ask each corner where it is
				{
					const FVector3f& V = M.P[K + J];
					const bool b0 = FVector3f::DistSquared(V, L.At(P, 0, R0, Z0)) < 1 || FVector3f::DistSquared(V, L.At(P, 0, R1, Z1)) < 1;
					const bool bLow = FVector3f::DistSquared(V, L.At(P, 0, R0, Z0)) < 1 || FVector3f::DistSquared(V, L.At(Q, 0, R0, Z0)) < 1;
					M.U[K + J] = FVector2f(b0 ? Up : Uq, bLow ? 0 : 1);
				}
			});
		}
		void Bar(float A, float B, float R0, float R1, float Z0, float Z1, bool bBottom = true)
		{
			Strip(A, B, R0, Z1, R1, Z1, 0, 1);
			if (bBottom) { Strip(A, B, R0, Z0, R1, Z0, 0, -1); }
			Strip(A, B, R0, Z0, R0, Z1, -1, 0);
			Strip(A, B, R1, Z0, R1, Z1, 1, 0);
		}
		/** A box of a given width in cm, standing at u */
		void Block(float U, float X0, float X1, float R0, float R1, float Z0, float Z1, bool bBottom = true)
		{
			const FVector2f O = L.Out(U);
			const FVector3f N(O.X, O.Y, 0), T(O.Y, -O.X, 0), C[8] = {L.At(U, X0, R0, Z0), L.At(U, X1, R0, Z0), L.At(U, X1, R1, Z0), L.At(U, X0, R1, Z0), L.At(U, X0, R0, Z1), L.At(U, X1, R0, Z1), L.At(U, X1, R1, Z1), L.At(U, X0, R1, Z1)};
			Face(C[4], C[5], C[6], C[7], {0, 0, 1});
			if (bBottom) { Face(C[0], C[1], C[2], C[3], {0, 0, -1}); }
			Face(C[0], C[1], C[5], C[4], -N); Face(C[2], C[3], C[7], C[6], N); Face(C[0], C[3], C[7], C[4], -T); Face(C[1], C[2], C[6], C[5], T);
		}
	};

	enum EPart { Far, EndA, Near, EndB, CornerFA, CornerAN, CornerNB, CornerBF, NumParts };
	constexpr float Cx = 5550, CyFar = 3800, CyNear = 3840, Pitch = 60, InnerCorner = 582, RowDepth = 82;
	EPart PartOf(const FVector& P)
	{
		const bool bX = FMath::Abs(P.X) > Cx + 1, bY = P.Y > CyFar + 1 || P.Y < -CyNear - 1;
		if (!bX) { return P.Y > 0 ? Far : Near; }
		if (!bY) { return P.X > 0 ? EndA : EndB; }
		return P.X > 0 ? (P.Y > 0 ? CornerFA : CornerAN) : (P.Y > 0 ? CornerBF : CornerNB);
	}
}

UStaticMeshComponent* AVFDirector::StandMesh(UStaticMesh* M, UMaterialInterface* Mat, bool bCast)
{
	UStaticMeshComponent* C = Add<UStaticMeshComponent>();
	C->SetStaticMesh(M);
	C->SetMobility(EComponentMobility::Movable);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(bCast);
	if (Mat) { C->SetMaterial(0, Mat); }
	C->RegisterComponent();
	StandParts.Add(C);
	return C;
}

UMaterialInstanceDynamic* AVFDirector::StandMat(const TCHAR* Name)
{
	UMaterialInterface* B = Asset<UMaterialInterface>(Name);
	UMaterialInstanceDynamic* M = B ? UMaterialInstanceDynamic::Create(B, this) : nullptr;
	// what a place deep under the roof gets of the soft light: by day the sunlit pitch and roof throw a lot back. The first two: metres from the corner's centre, see BOWL in mats.py
	if (M) { M->SetVectorParameterValue(TEXT("Roof"), FLinearColor(4.5f, 34.5f, bNight ? 0.46f : 0.8f, 0)); }
	return M;
}

/** Whether a mesh the game sent is a piece of the old stands: nothing of it reaches over the pitch, it is high, and it has no picture on it. */
bool AVFDirector::StandOld(const TArray<FVector3f>& P)
{
	float Top = 0, In = MAX_flt;
	for (const FVector3f& V : P)
	{
		if (FMath::Abs(V.X) < 5500 && V.Y < 4100 && V.Y > -4300) { return false; }
		Top = FMath::Max(Top, V.Z);
		In = FMath::Min(In, FMath::Abs(V.X));
	}
	return Top > 500 && In < 9000; // the floodlight masts stand further out
}

/** A round ball: the game's own has corners that show at its edge and bend the print. */
UStaticMesh* AVFDirector::BallMesh(float R)
{
	constexpr int32 Nx = 96, Ny = 56;
	TArray<FVector3f> P, N;
	TArray<FVector2f> U;
	TArray<uint32> I;
	for (int32 Y = 0; Y <= Ny; ++Y)
	{
		for (int32 X = 0; X <= Nx; ++X)
		{
			const float A = 2 * PI * X / Nx, B = PI * Y / Ny;
			const FVector3f D(FMath::Sin(B) * FMath::Cos(A), FMath::Sin(B) * FMath::Sin(A), FMath::Cos(B));
			P.Add(D * R); N.Add(D); U.Add(FVector2f(static_cast<float>(X) / Nx, static_cast<float>(Y) / Ny));
			if (X < Nx && Y < Ny) { const uint32 K = Y * (Nx + 1) + X, L = K + Nx + 1; if (Y) { I.Append({K, K + 1, L + 1}); } if (Y + 1 < Ny) { I.Append({K, L + 1, L}); } }
		}
	}
	return Build(P, N, U, I, nullptr);
}

/** The whole bowl: four straight stands and the four corners between them, from the places where the game seats its people. False when something it needs is missing; then the old stands stay. */
bool AVFDirector::StandBuild()
{
	const double T0 = FPlatformTime::Seconds();
	UStaticMesh* Seat = Asset<UStaticMesh>(TEXT("SM_Seat"));
	UStaticMesh* Fan[NumFans];
	for (int32 K = 0; K < NumFans; ++K) { Fan[K] = Asset<UStaticMesh>(FString::Printf(TEXT("SM_Fan_%d"), K)); if (!Fan[K]) { return false; } }
	if (!Seat || Fans.Num() < 2000) { return false; }

	// ---- who sits where, and the rows
	struct FRow { float Y, Z; };
	struct FSitter { float U; int32 R; int32 I; };
	FPlace Pl[NumParts];
	TArray<FRow> Rw[NumParts];
	TArray<FSitter> Who[NumParts];
	Pl[Far].C = {0, CyFar}; Pl[Far].A0 = 90; Pl[Near].C = {0, -CyNear}; Pl[Near].A0 = -90;
	Pl[EndA].C = {Cx, (CyFar - CyNear) / 2}; Pl[EndA].A0 = 0; Pl[EndB].C = {-Cx, (CyFar - CyNear) / 2}; Pl[EndB].A0 = 180;
	for (const EPart K : {Far, Near}) { Pl[K].U0 = -Cx; Pl[K].U1 = Cx; }
	for (const EPart K : {EndA, EndB}) { Pl[K].U0 = -(CyFar + CyNear) / 2; Pl[K].U1 = (CyFar + CyNear) / 2; }
	const auto Corner = [&](EPart K, float X, float Y, float A) { Pl[K].bArc = true; Pl[K].C = {X, Y}; Pl[K].A0 = A; };
	Corner(CornerFA, Cx, CyFar, 90); Corner(CornerAN, Cx, -CyNear, 0); Corner(CornerNB, -Cx, -CyNear, -90); Corner(CornerBF, -Cx, CyFar, -180);
	for (int32 I = 0; I < Fans.Num(); ++I)
	{
		const FVector P = Fans[I].X.GetLocation();
		const EPart K = PartOf(P);
		const FVector2f D = FVector2f(P.X, P.Y) - Pl[K].C, O = Pl[K].Out(0);
		if (Pl[K].bArc) { Who[K].Add({FRotator3f::ClampAxis(Pl[K].A0 - FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X))), 0, I}); continue; }
		const float R = D | O;
		if (!Rw[K].ContainsByPredicate([&](const FRow& Q) { return FMath::Abs(Q.Z - P.Z) < 5; })) { Rw[K].Add({R, static_cast<float>(P.Z)}); }
		Who[K].Add({D | FVector2f(O.Y, -O.X), 0, I});
	}
	for (int32 K = 0; K < 4; ++K)
	{
		Rw[K].Sort([](const FRow& A, const FRow& B) { return A.Z < B.Z; });
		if (Rw[K].Num() < 4 || Rw[K].Num() != Rw[0].Num() || Who[K].Num() < 200) { UE_LOG(LogVFStand, Warning, TEXT("stand %d has %d rows and %d people: the old stands stay"), K, Rw[K].Num(), Who[K].Num()); return false; }
	}
	const EPart Sides[4][2] = {{Far, EndA}, {EndA, Near}, {Near, EndB}, {EndB, Far}};
	for (int32 K = 0; K < 4; ++K)
	{
		Rw[4 + K] = Rw[Sides[K][0]];
		Pl[4 + K].Shift = Rw[Sides[K][1]][0].Y - Rw[Sides[K][0]][0].Y;
	}
	const int32 Nr = Rw[0].Num();
	const float Rise = Rw[0][1].Z - Rw[0][0].Z;
	int32 Up = Nr; // first row of the upper tier
	for (int32 R = 1; R < Nr; ++R) { if (Rw[0][R].Z - Rw[0][R - 1].Z > Rise * 1.5f) { Up = R; } }
	const float RoofIn = Rw[0][Nr - 1].Z + 745, RoofBack = RoofIn - 125; // under the roof: at its edge, at the wall

	// ---- one of each material for the whole bowl
	TMap<FString, UMaterialInstanceDynamic*> Kept;
	const bool bDay = !bNight;
	const FLinearColor Bounce = bNight ? FLinearColor(0.115f, 0.112f, 0.105f) : FLinearColor(0, 0, 0, 0); // by night the lit crowd and pitch throw a little light up under the roof
	struct FLook { const TCHAR* Mat; FLinearColor C; bool bCast; float Metal = -1, Rough = -1; FLinearColor Emis = FLinearColor(0, 0, 0, 0); float Ao = 1; };
	const auto Put = [&](FMk& M, const TCHAR* Name, const FLook& K, bool bNear)
	{
		if (!M.I.Num()) { return; }
		UMaterialInstanceDynamic*& D = Kept.FindOrAdd(Name);
		if (!D)
		{
			D = StandMat(K.Mat);
			if (!D) { return; }
			D->SetVectorParameterValue(TEXT("Tint"), K.C); D->SetVectorParameterValue(TEXT("Color"), K.C); D->SetVectorParameterValue(TEXT("Emis"), K.Emis);
			D->SetScalarParameterValue(TEXT("Ao"), K.Ao);
			if (K.Metal >= 0) { D->SetScalarParameterValue(TEXT("Metal"), K.Metal); }
			if (K.Rough >= 0) { D->SetScalarParameterValue(TEXT("Rough"), K.Rough); }
			D->SetScalarParameterValue(TEXT("Y"), (Rw[0][Up < Nr ? Up - 1 : 0].Z + 72) / 100);
			D->SetScalarParameterValue(TEXT("Lit"), FString(K.Mat) == TEXT("M_Band") ? (bNight ? 1.15f : 0.75f) : bNight ? 0.5f : 0.22f);
		}
		UStaticMeshComponent* C = StandMesh(Build(M.P, M.N, M.U, M.I, nullptr), D, K.bCast);
		if (bNear) { NearParts.Add(C); }
	};
	const auto Many = [&](UStaticMesh* M, int32 Floats, bool bNear)
	{
		UHierarchicalInstancedStaticMeshComponent* C = Add<UHierarchicalInstancedStaticMeshComponent>();
		C->SetStaticMesh(M);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->NumCustomDataFloats = Floats;
		C->bAutoRebuildTreeOnInstanceChanges = false;
		StandParts.Add(C);
		if (bNear) { NearParts.Add(C); }
		return C;
	};
	UMaterialInstanceDynamic* SeatMat = StandMat(TEXT("M_Seat"));
	UMaterialInstanceDynamic* FanMat[NumFans][3] = {};
	for (int32 V = 0; V < NumFans; ++V)
	{
		const FString Hd = FString(FanHeads).Mid(V, 1), Tx = TEXT("T_Head_") + Hd + TEXT("_BC");
		for (int32 K = 0; K < 3; ++K) // 0 the figure, 1 the plain figure, 2 the card that stands in for it far away
		{
			UMaterialInstanceDynamic* M = StandMat(K == 0 ? TEXT("M_Fan") : K == 1 ? TEXT("M_FanFar") : TEXT("M_FanCard"));
			if (!M) { continue; }
			if (K == 0) { if (UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/VF/Players/%s.%s"), *Tx, *Tx))) { M->SetTextureParameterValue(TEXT("Face"), T); } }
			for (const FHeadTone& T : Tones) { if (Hd == T.Id) { M->SetVectorParameterValue(TEXT("Skin"), T.Neck); } }
			FanMat[V][K] = M;
			CrowdMats.Add(M);
		}
	}

	int32 AllSeats = 0, AllFans = 0, AllTris = 0;
	for (int32 Pi = 0; Pi < NumParts; ++Pi)
	{
		const FPlace& L = Pl[Pi];
		const TArray<FRow>& Rows = Rw[Pi];
		const bool bArc = L.bArc, bNear = Pi == Near;
		const float Dep = Rows[1].Y - Rows[0].Y, Ua = L.U0, Ub = L.U1;
		const auto Front = [&](int32 R) { return R < Nr ? Rows[R].Y - Dep * 0.512f : Rows[Nr - 1].Y + Dep * 0.488f; };

		// ---- aisles and ways in. Straight stands: where the game leaves gaps. Corners: beside both neighbours, and one in the middle where there is room
		struct FAisle { float U, Dx, W; int32 From; };
		TArray<FAisle> Aisles;
		double Sn = 0, Cs = 0;
		if (bArc) { Aisles = {{0, 32, 112, 0}, {45, 0, 112, 9}, {90, -32, 112, 0}}; }
		else
		{
			TArray<float> Xs;
			for (const FSitter& S : Who[Pi]) { Xs.Add(S.U); Sn += FMath::Sin(S.U / Pitch * 2 * PI); Cs += FMath::Cos(S.U / Pitch * 2 * PI); }
			Xs.Sort();
			for (int32 K = 1; K < Xs.Num(); ++K) { if (Xs[K] - Xs[K - 1] > 95) { Aisles.Add({(Xs[K] + Xs[K - 1]) / 2, 0, FMath::Min(Xs[K] - Xs[K - 1] - 52, 130.f), 0}); } }
		}
		const float Phase = FMath::Atan2(Sn, Cs) / (2 * PI) * Pitch;
		struct FVom { float X; int32 R, N; float W; bool bTunnel; };
		TArray<FVom> Voms;
		constexpr float Wall = 14;
		if (!bArc)
		{
			for (int32 K = 1; K < Aisles.Num(); K += 2) { Voms.Add({Aisles[K].U, 6, 4, 132, false}); }
			if (Up < Nr) { for (int32 K = 0; K < Aisles.Num(); K += 2) { Voms.Add({Aisles[K].U, Up + 4, 4, 132, false}); } }
			if (bNear) { Voms.RemoveAll([](const FVom& V) { return V.R < 8 && FMath::Abs(V.X) < 420; }); Voms.Add({0, 0, 5, 230, true}); } // the players' tunnel
		}
		const auto Cut = [&](float Px, int32 R, float Pad) { return Voms.ContainsByPredicate([&](const FVom& V) { return R >= V.R && R < V.R + V.N && FMath::Abs(Px - V.X) < V.W + Pad; }); };
		const auto Segments = [&](int32 R, TFunctionRef<void(float, float)> F, int32 More = 0)
		{
			TArray<FVector2f> C;
			for (const FVom& V : Voms) { if (R >= V.R && R < V.R + V.N + More) { C.Add({V.X - V.W, V.X + V.W}); } }
			C.Sort([](const FVector2f& A, const FVector2f& B) { return A.X < B.X; });
			float A = Ua;
			for (const FVector2f& V : C) { F(A, V.X); A = V.Y; }
			F(A, Ub);
		};
		const auto Taken = [&](float U, int32 R)
		{
			if (!bArc && (Cut(U, R, 24) || FMath::Abs(U) > Ub - 45)) { return true; }
			return Aisles.ContainsByPredicate([&](const FAisle& W) { return R >= W.From && FMath::Abs(L.Way(W.U, U, Rows[R].Y) - W.Dx) < W.W / 2 + 20; });
		};

		FMk mStep, mConc, mSteel, mPaint, mPane, mRooms, mFrame, mDark, mGlow, mSoft, mSign, mBand, mClad, mBack, mPoly, mRoof, mUnder, mApron;
		FPen Step{mStep, L}, Conc{mConc, L}, Steel{mSteel, L}, Paint{mPaint, L}, Pane{mPane, L}, Rooms{mRooms, L}, Frame{mFrame, L}, Dark{mDark, L}, Glow{mGlow, L}, Soft{mSoft, L}, Sign{mSign, L}, Band{mBand, L}, Clad{mClad, L}, Back{mBack, L}, Poly{mPoly, L}, Roof{mRoof, L}, Under{mUnder, L}, Apron{mApron, L};

		// ---- concrete
		for (int32 R = 0; R < Nr; ++R)
		{
			const float Y0 = Front(R), Y1 = R + 1 == Up ? Y0 + Dep : Front(R + 1), Z = Rows[R].Z, Zb = R == 0 ? 0 : R == Up ? Z - 60 : Rows[R - 1].Z;
			Segments(R, [&](float A, float B)
			{
				Step.Strip(A, B, Y0, Z, Y1, Z, 0, 1);
			});
			Segments(R, [&](float A, float B) // over a way in there is its own wall instead of a riser
			{
				Step.Strip(A, B, Y0, Zb, Y0, Z, -1, 0);
				if (R && R != Up) { Step.Bar(A, B, Y0 - 2.5f, Y0, Z - 7, Z); } // the lip of the next slab throws the thin dark line that makes rows readable
			}, 1);
			for (const FAisle& W : Aisles)
			{
				if (R < W.From || (!bArc && Cut(W.U, R, 0))) { continue; }
				const float H = W.W / 2, X0 = W.Dx - H, X1 = W.Dx + H;
				if (R > W.From && R != Up && (bArc || !Cut(W.U, R - 1, 0))) { Conc.Block(W.U, X0, X1, Y0 - Dep / 2, Y0, Zb, Zb + Rise / 2, false); Paint.Block(W.U, X0, X1, Y0 - Dep / 2 - 0.6f, Y0 - Dep / 2 + 4, Zb + Rise / 2 - 3, Zb + Rise / 2 + 0.5f, false); }
				Paint.Block(W.U, X0, X1, Y0 - 3.2f, Y0 + 4, Z - 3, Z + 0.5f, false);
				if (R % 3 == 1 && R + 1 < Nr && R + 1 != Up && (bArc || !Cut(W.U, R + 1, 0)))
				{
					const FVector3f A = L.At(W.U, W.Dx, Y0 + 20, Z), B = L.At(W.U, W.Dx, Y0 + 20 + Dep, Rows[R + 1].Z), T(0, 0, 92);
					mSteel.Tube(A, A + T, 2.1f); mSteel.Tube(B, B + T, 2.1f); mSteel.Tube(A + T, B + T, 2.1f); mSteel.Tube(A + T * 0.55f, B + T * 0.55f, 1.6f);
				}
			}
		}
		Apron.Strip(Ua, Ub, 330, -0.8f, Front(0), -0.8f, 0, 1); // the ground between the pitch's surround and the wall
		// ---- the ways in and out
		for (const FVom& V : Voms)
		{
			const float Vw = V.W, Y0 = Front(V.R), Y1 = Front(V.R + V.N), Z0 = V.bTunnel ? 1.f : Rows[V.R].Z, Z1 = Rows[FMath::Min(V.R + V.N, Nr - 1)].Z, Low = V.bTunnel ? 0 : Z0 - Rise, Lip = V.bTunnel ? Rows[0].Z + 96 : Z0 + 100;
			const auto P = [&](float Dx, float R, float Z) { return L.At(V.X, Dx, R, Z); };
			const FVector2f O2 = L.Out(V.X);
			const FVector3f O(O2.X, O2.Y, 0), T(O2.Y, -O2.X, 0), Z(0, 0, 1);
			Step.Face(P(-Vw, Y0, Z0), P(Vw, Y0, Z0), P(Vw, Y1, Z0), P(-Vw, Y1, Z0), Z);
			if (!V.bTunnel) { Step.Face(P(-Vw, Y0, Low), P(Vw, Y0, Low), P(Vw, Y0, Z0), P(-Vw, Y0, Z0), -O); }
			for (const float S : {-1.f, 1.f})
			{
				const float Xi = S * (Vw - Wall), Xo = S * Vw;
				Conc.Face(P(Xi, Y0, Low), P(Xi, Y1, Low), P(Xi, Y1, Z1 + 96), P(Xi, Y0, Lip), T * -S); Conc.Face(P(Xo, Y0, Low), P(Xo, Y1, Low), P(Xo, Y1, Z1 + 96), P(Xo, Y0, Lip), T * S);
				Conc.Face(P(Xi, Y0, Lip), P(Xi, Y1, Z1 + 96), P(Xo, Y1, Z1 + 96), P(Xo, Y0, Lip), Z); Conc.Face(P(Xi, Y0, Low), P(Xo, Y0, Low), P(Xo, Y0, Lip), P(Xi, Y0, Lip), -O);
				mSteel.Tube(P((Xi + Xo) / 2, Y0, Lip + 9), P((Xi + Xo) / 2, Y1, Z1 + 105), 2.2f);
			}
			const float Dw = V.bTunnel ? 190 : 88, Dh = V.bTunnel ? 255 : 205, Deep = V.bTunnel ? 900 : 260, Zt = Z1 + 96;
			Conc.Block(V.X, -Vw, Vw, Y1, Y1 + Wall, Z0 + Dh, Zt); Conc.Block(V.X, -Vw, -Dw, Y1, Y1 + Wall, Z0, Z0 + Dh); Conc.Block(V.X, Dw, Vw, Y1, Y1 + Wall, Z0, Z0 + Dh);
			// a lit passage behind the door
			Dark.Face(P(-Dw, Y1 + Deep, Z0), P(Dw, Y1 + Deep, Z0), P(Dw, Y1 + Deep, Z0 + Dh), P(-Dw, Y1 + Deep, Z0 + Dh), -O);
			Dark.Face(P(-Dw, Y1, Z0 + 1), P(Dw, Y1, Z0 + 1), P(Dw, Y1 + Deep, Z0 + 1), P(-Dw, Y1 + Deep, Z0 + 1), Z);
			Dark.Face(P(-Dw, Y1, Z0 + Dh), P(Dw, Y1, Z0 + Dh), P(Dw, Y1 + Deep, Z0 + Dh), P(-Dw, Y1 + Deep, Z0 + Dh), -Z);
			for (const float S : {-1.f, 1.f}) { Dark.Face(P(S * Dw, Y1, Z0), P(S * Dw, Y1 + Deep, Z0), P(S * Dw, Y1 + Deep, Z0 + Dh), P(S * Dw, Y1, Z0 + Dh), T * -S); }
			if (V.bTunnel) { for (float D = 90; D < Deep; D += 220) { Soft.Block(V.X, -60, 60, Y1 + D, Y1 + D + 14, Z0 + Dh - 7, Z0 + Dh - 2); } }
			else { Sign.Block(V.X, -26, 26, Y1 - 5, Y1, Z0 + Dh + 8, Z0 + Dh + 26); }
		}
		// ---- fronts of the tiers: glass between posts, a round rail on top
		const auto Rail = [&](float R, float Z, float H, float A0, float A1)
		{
			const int32 N = FMath::Max(1, FMath::RoundToInt(L.Way(A0, A1, R + L.Shift / 2) / 185));
			for (int32 K = 0; K < N; ++K)
			{
				const float A = FMath::Lerp(A0, A1, static_cast<float>(K) / N), B = FMath::Lerp(A0, A1, static_cast<float>(K + 1) / N);
				Steel.Block(A, -2, 2, R - 3, R + 3, Z, Z + H);
				const FVector2f O = L.Out((A + B) / 2);
				mPane.Quad(L.At(A, 5, R, Z + 8), L.At(B, -5, R, Z + 8), L.At(B, -5, R, Z + H - 7), L.At(A, 5, R, Z + H - 7), FVector3f(-O.X, -O.Y, 0));
				mSteel.Tube(L.At(A, 0, R, Z + H), L.At(B, 0, R, Z + H), 3.f, 8);
			}
		};
		Segments(0, [&](float A, float B) { Rail(Front(0) + 6, Rows[0].Z, 96, A, B); });
		if (Up < Nr)
		{
			const float Y = Front(Up), Zb = Rows[Up - 1].Z, Z = Rows[Up].Z;
			Rail(Y - 8, Z, 96, Ua, Ub);
			// boxes between the tiers, and over them the ribbon of light in the club's colour
			Conc.Bar(Ua, Ub, Y - 12, Y, Z - 66, Z); Conc.Strip(Ua, Ub, Y - 1, Zb, Y - 1, Zb + 72, -1, 0);
			Rooms.Strip(Ua, Ub, Y - 4, Zb + 72, Y - 4, Z - 65, -1, 0);
			Frame.Bar(Ua, Ub, Y - 21, Y - 12, Z - 63, Z - 5); Band.Strip(Ua, Ub, Y - 21.6f, Z - 60, Y - 21.6f, Z - 8, -1, 0);
			const float Len = L.Way(Ua, Ub, Y + L.Shift / 2);
			const int32 N = FMath::RoundToInt(Len / 150);
			for (int32 K = 0; K <= N; ++K) { const float W = K % 2 ? 2.5f : 7.f; Frame.Block(FMath::Lerp(Ua, Ub, static_cast<float>(K) / N), -W, W, Y - 10, Y - 3, Zb + 70, Z - 64); }
			Frame.Bar(Ua, Ub, Y - 10, Y - 3, Zb + 68, Zb + 75);
		}
		// ---- the wall behind the last row: concrete, a strip that lets daylight through, sheet metal up to the roof
		const float Rf = Rows[0].Y + 20, Rb = Rows[Nr - 1].Y + 150, Ri = Front(Nr) + 22, Top = Rows[Nr - 1].Z;
		const auto Ceil = [&](float R) { return FMath::Lerp(RoofIn, RoofBack, (R - Rf) / (Rb - Rf)); };
		const auto Every = [&](float Gap, float Deg, TFunctionRef<void(float)> F) { if (bArc) { for (float U = Deg / 2; U < 90; U += Deg) { F(U); } } else { const int32 N = FMath::FloorToInt((Ub - 90) / Gap); for (int32 K = -N; K <= N; ++K) { F(K * Gap); } } };
		Back.Strip(Ua, Ub, Ri, Top, Ri, Top + 228, -1, 0);
		Frame.Bar(Ua, Ub, Ri - 5, Ri, Top + 226, Top + 236); Poly.Strip(Ua, Ub, Ri, Top + 236, Ri, Top + 452, -1, 0); Frame.Bar(Ua, Ub, Ri - 5, Ri, Top + 450, Top + 460);
		Clad.Strip(Ua, Ub, Ri, Top + 460, Ri, Ceil(Ri), -1, 0);
		Clad.Strip(Ua, Ub, Rb - 8, 0, Rb - 8, Ceil(Rb), 1, 0);
		Every(200, 6, [&](float U) { Frame.Block(U, -2, 2, Ri - 4, Ri, Top + 236, Top + 450, false); });
		// ---- the roof: sheet metal on purlins on trusses, a gutter with a second ribbon of light at its edge, lamps
		Roof.Strip(Ua, Ub, Rf - 6, Ceil(Rf) + 34, Rb, Ceil(Rb) + 34, 0, 1);
		Under.Strip(Ua, Ub, Rf, Ceil(Rf), Rb, Ceil(Rb), 0, -1);
		Frame.Bar(Ua, Ub, Rf - 14, Rf, Ceil(Rf) - 34, Ceil(Rf) + 62); Band.Strip(Ua, Ub, Rf - 14.6f, Ceil(Rf) - 14, Rf - 14.6f, Ceil(Rf) + 46, -1, 0);
		for (float R = Rf + 170; R < Rb - 60; R += 265) { Steel.Bar(Ua, Ub, R - 5, R + 5, Ceil(R) - 18, Ceil(R)); }
		Every(600, 18, [&](float U)
		{
			constexpr int32 Bays = 11;
			FVector3f T[Bays + 1], B[Bays + 1];
			for (int32 K = 0; K <= Bays; ++K) { const float F = static_cast<float>(K) / Bays, R = FMath::Lerp(Rf + 25, Ri - 14, F); T[K] = L.At(U, 0, R, Ceil(R) - 25); B[K] = L.At(U, 0, R, Ceil(R) - 62 - 165 * FMath::Pow(F, 0.8f)); }
			mSteel.Tube(T[0], T[Bays], 7, 8); mSteel.Tube(B[0], B[Bays], 8, 8);
			for (int32 K = 0; K <= Bays; ++K) { mSteel.Tube(T[K], B[K], 3.6f, 5); if (K < Bays) { mSteel.Tube(K % 2 ? T[K] : B[K], K % 2 ? B[K + 1] : T[K + 1], 3.6f, 5); } }
			Steel.Block(U, -14, 14, Ri - 26, Ri, Top, Ceil(Ri) - 20, false); // the column at the wall
		});
		if (!bArc)
		{
			const int32 N = FMath::FloorToInt((Ub - 200) / 150);
			for (int32 K = -N; K <= N; ++K)
			{
				if ((K + 800) % 8 > 5) { continue; } // lamps hang in groups of six
				const float U = K * 150, R = Rf + 62, Z = Ceil(R) - 98;
				Frame.Block(U, -32, 32, R - 12, R + 22, Z, Z + 40);
				Glow.Face(L.At(U, -28, R - 13, Z + 5), L.At(U, 28, R - 13, Z + 5), L.At(U, 28, R - 13, Z + 36), L.At(U, -28, R - 13, Z + 36), FVector3f(-L.Out(U).X, -L.Out(U).Y, 0));
			}
		}
		for (const float At : {0.38f, 0.8f}) { Every(600, 18, [&](float U) { const float R = FMath::Lerp(Rf, Ri, At); const float W = bArc ? 0 : 300; Soft.Block(U + W, -65, 65, R - 9, R + 9, Ceil(R) - 34, Ceil(R) - 26); }); }

		AllTris += (mStep.I.Num() + mConc.I.Num() + mSteel.I.Num() + mPaint.I.Num() + mFrame.I.Num()) / 3;
		Put(mStep, TEXT("Step"), {TEXT("M_Step"), FLinearColor(1.15f, 1.15f, 1.15f), bDay}, bNear);
		Put(mApron, TEXT("Apron"), {TEXT("M_Step"), FLinearColor(0.27f, 0.275f, 0.28f), false}, bNear);
		Put(mConc, TEXT("Conc"), {TEXT("M_Wall"), FLinearColor(1.1f, 1.1f, 1.1f), bDay}, bNear);
		Put(mBack, TEXT("Back"), {TEXT("M_Wall"), FLinearColor(0.75f, 0.77f, 0.8f), false, -1, -1, FLinearColor(0, 0, 0, 0), bNight ? 0.9f : 0.5f}, bNear);
		Put(mSteel, TEXT("Steel"), {TEXT("M_Steel"), FLinearColor(0.52f, 0.54f, 0.56f), bDay}, bNear);
		Put(mPaint, TEXT("Paint"), {TEXT("M_Steel"), FLinearColor(0.5f, 0.47f, 0.36f), false, 0, 0.85f}, bNear);
		Put(mFrame, TEXT("Frame"), {TEXT("M_Steel"), FLinearColor(0.035f, 0.04f, 0.045f), bDay, 0.2f, 0.5f}, bNear);
		Put(mPane, TEXT("Pane"), {TEXT("M_Pane"), FLinearColor::White, false}, bNear);
		Put(mDark, TEXT("Dark"), {TEXT("M_Steel"), FLinearColor(0.2f, 0.19f, 0.17f), false, 0, 0.9f, bNight ? FLinearColor(0.09f, 0.075f, 0.05f) : FLinearColor(0.05f, 0.045f, 0.035f)}, bNear);
		Put(mSign, TEXT("Sign"), {TEXT("M_Steel"), FLinearColor(0.02f, 0.2f, 0.08f), false, 0, 0.6f, bNight ? FLinearColor(0.02f, 0.45f, 0.14f) : FLinearColor(0.01f, 0.22f, 0.07f)}, bNear);
		Put(mGlow, TEXT("Glow"), {TEXT("M_Steel"), FLinearColor(0.7f, 0.7f, 0.7f), false, 0, 0.3f, bNight ? FLinearColor(15, 15.6f, 16.5f) : FLinearColor(0.4f, 0.4f, 0.42f)}, bNear);
		Put(mSoft, TEXT("Soft"), {TEXT("M_Steel"), FLinearColor(0.5f, 0.5f, 0.5f), false, 0, 0.4f, bNight ? FLinearColor(2.6f, 2.5f, 2.2f) : FLinearColor(0.5f, 0.48f, 0.43f)}, bNear);
		Put(mRooms, TEXT("Rooms"), {TEXT("M_Rooms"), FLinearColor::White, false}, bNear);
		Put(mBand, TEXT("Band"), {TEXT("M_Band"), BandColor, false}, bNear);
		Put(mClad, TEXT("Clad"), {TEXT("M_Roof"), FLinearColor(0.2f, 0.215f, 0.23f), bDay, -1, -1, Bounce, 0.6f}, bNear);
		Put(mPoly, TEXT("Poly"), {TEXT("M_Poly"), FLinearColor(0.3f, 0.33f, 0.35f), false, 0, 0.5f, bNight ? FLinearColor(0.006f, 0.007f, 0.009f) : FLinearColor(0.15f, 0.18f, 0.205f)}, bNear);
		Put(mRoof, TEXT("Roof"), {TEXT("M_Roof"), FLinearColor(0.2f, 0.215f, 0.23f), bDay}, bNear);
		Put(mUnder, TEXT("Under"), {TEXT("M_Roof"), FLinearColor(0.2f, 0.215f, 0.23f), false, -1, -1, Bounce, bNight ? 0.8f : 0.45f}, bNear);

		// ---- seats
		const auto PerRow = [&](int32 R) { return FMath::Max(2, FMath::RoundToInt((InnerCorner + RowDepth * R) * PI / 2 / Pitch)); };
		TArray<FTransform> S;
		for (int32 R = NewStand & 8 ? Nr : 0; R < Nr; ++R)
		{
			const auto Sit = [&](float U) { if (!Taken(U, R)) { S.Add(FTransform(FRotator(0, L.Yaw(U), 0), FVector(L.At(U, 0, Front(R) + 56, Rows[R].Z)))); } };
			if (bArc) { const int32 N = PerRow(R); for (int32 K = 1; K < N; ++K) { Sit(K * 90.f / N); } }
			else { for (int32 K = FMath::CeilToInt((Ua - Phase) / Pitch); K * Pitch + Phase < Ub; ++K) { Sit(K * Pitch + Phase); } }
		}
		if (S.Num())
		{
			UHierarchicalInstancedStaticMeshComponent* C = Many(Seat, 1, bNear);
			C->PreAllocateInstancesMemory(S.Num());
			C->AddInstances(S, false, false);
			for (int32 K = 0; K < S.Num(); ++K) { C->SetCustomDataValue(K, 0, Rand((K + Pi * 9001) * 7 + 3), false); }
			C->SetMaterial(0, SeatMat);
			C->BuildTreeIfOutdated(false, true);
			C->RegisterComponent();
		}
		AllSeats += S.Num();
		// ---- people
		TArray<FTransform> F[NumFans];
		TArray<float> D[NumFans];
		if (!bArc)
		{
			// rows the game leaves nearly empty, as behind the dugouts: fill them with people like those in the rows above
			const int32 Old = Who[Pi].Num();
			for (int32 R = 0; R < FMath::Min(4, Nr); ++R)
			{
				TArray<float> Have;
				TArray<int32> Free;
				int32 All = 0;
				for (int32 K = 0; K < Old; ++K) { if (FMath::Abs(Fans[Who[Pi][K].I].X.GetLocation().Z - Rows[R].Z) < 5) { Have.Add(Who[Pi][K].U); } }
				for (int32 K = FMath::CeilToInt((Ua - Phase) / Pitch); K * Pitch + Phase < Ub; ++K)
				{
					const float U = K * Pitch + Phase;
					if (Taken(U, R)) { continue; }
					++All;
					if (!Have.ContainsByPredicate([&](float V) { return FMath::Abs(V - U) < Pitch * 0.6f; })) { Free.Add(K); }
				}
				UE_LOG(LogVFStand, Log, TEXT("low row: part %d row %d at %.0f cm, %d seats, %d of them free, %d people"), Pi, R, Rows[R].Z, All, Free.Num(), Have.Num());
				if (Free.Num() * 3 < All) { continue; }
				const int32 Before = Who[Pi].Num();
				for (const int32 K : Free)
				{
					const uint32 H = Mix(K * 7919 + R * 131 + Pi * 17 + 5);
					if (Rand(H) > 0.94f) { continue; }
					const float U = K * Pitch + Phase, From = U + (Rand(H + 1) - 0.5f) * 500;
					int32 Best = -1;
					float D2 = MAX_flt;
					for (int32 J = 0; J < Old; ++J) { const float E = FMath::Abs(Who[Pi][J].U - From) + FMath::Abs(static_cast<float>(Fans[Who[Pi][J].I].X.GetLocation().Z) - Rows[R].Z - 180) * 0.5f; if (E < D2) { D2 = E; Best = Who[Pi][J].I; } }
					if (Best < 0) { continue; }
					FVFFan New = Fans[Best];
					FVector P = New.X.GetLocation();
					P.Z = Rows[R].Z;
					New.X.SetLocation(P);
					New.C[4] = Rand(H + 2);
					Who[Pi].Add({U, R, Fans.Add(New)});
				}
				UE_LOG(LogVFStand, Log, TEXT("low row: part %d row %d got %d more people"), Pi, R, Who[Pi].Num() - Before);
			}
		}
		for (const FSitter& Q : Who[Pi])
		{
			const FTransform& X = Fans[Q.I].X;
			const int32 R = Rows.IndexOfByPredicate([&](const FRow& W) { return FMath::Abs(W.Z - X.GetLocation().Z) < 5; });
			if (R < 0) { continue; }
			float U = Q.U;
			if (bArc) { const float N = PerRow(R); U = FMath::RoundToInt(FMath::Clamp(U, 0.f, 90.f) * N / 90) * 90 / N; }
			if (Taken(U, R)) { continue; }
			const uint32 H = Mix(Q.I * 2654435761u + 11 + Pi * 77);
			const float Pick = Rand(H);
			// two poses stand all the time
			const int32 V = Pick < 0.085f ? 8 : Pick < 0.17f ? 9 : FMath::Min(7, static_cast<int32>((Pick - 0.17f) / 0.83f * 8));
			const float Sz = 0.985f + (FMath::Abs(X.GetScale3D().Z) - 1) * 0.7f;
			F[V].Add(FTransform(FRotator(0, L.Yaw(U) + (Rand(H + 1) - 0.5f) * 34, 0), FVector(L.At(U, (Rand(H + 2) - 0.5f) * 5, Front(R) + 56 + (Rand(H + 3) - 0.5f) * 5, Rows[R].Z)), FVector(Sz * (0.96f + 0.1f * Rand(H + 4)), Sz, Sz)));
			D[V].Append(Fans[Q.I].C, 5);
		}
		for (int32 V = 0; V < NumFans; ++V)
		{
			if (!F[V].Num() || NewStand & 4) { continue; }
			AllFans += F[V].Num();
			UHierarchicalInstancedStaticMeshComponent* C = Many(Fan[V], 5, bNear);
			C->PreAllocateInstancesMemory(F[V].Num());
			C->AddInstances(F[V], false, false);
			for (int32 K = 0; K < F[V].Num(); ++K) { C->SetCustomData(K, MakeArrayView(&D[V][K * 5], 5), false); }
			for (int32 K = 0; K < 3; ++K) { if (FanMat[V][K] && C->GetNumMaterials() > K) { C->SetMaterial(K, FanMat[V][K]); } }
			if (Pi != Far) { C->SetLODDistanceScale(1.35f); } // the far stand is the one the match camera looks at; the others may be simpler a little sooner
			C->BuildTreeIfOutdated(false, true);
			C->RegisterComponent();
		}
		// a row of real seats in each dugout instead of a plain plank
		if (bNear)
		{
			for (const FVFBench& B : Benches)
			{
				UHierarchicalInstancedStaticMeshComponent* C = Many(Seat, 1, true);
				for (int32 K = 0; K < 17; ++K) { C->AddInstance(FTransform(FRotator(0, L.Yaw(0), 0), FVector(B.At.X - 10 + (K - 8) * 60, B.At.Y - 62, 4), FVector(1.22, 1.15, 1.13)), true); C->SetCustomDataValue(K, 0, 0.2f, false); }
				// the shelter over them: bent glass on steel hoops, closed at both ends
				static const FVector2f Hoop[] = {{-118, 0}, {-118, 120}, {-112, 158}, {-94, 190}, {-64, 214}, {-24, 230}, {22, 238}};
				const auto At = [&](float X, int32 I, float In = 0) { return FVector3f(B.At.X + X, B.At.Y + Hoop[I].X + In, Hoop[I].Y - In * 0.5f); };
				constexpr int32 Nh = UE_ARRAY_COUNT(Hoop);
				FMk Fr, Gl;
				for (int32 K = 0; K <= 6; ++K)
				{
					const float X = -558 + K * 186;
					for (int32 I = 0; I + 1 < Nh; ++I)
					{
						Fr.Tube(At(X, I), At(X, I + 1), 2.6f, 8);
						if (K < 6)
						{
							const FVector3f P = At(X + 2, I, 1), Q = At(X + 184, I, 1), R = At(X + 184, I + 1, 1), W = At(X + 2, I + 1, 1);
							Gl.Quad(P, Q, R, W, FVector3f::CrossProduct(Q - P, W - P).GetSafeNormal() * (I == 0 ? -1.f : 1.f));
						}
						if (K % 6 == 0 && I > 0) { Gl.Quad(At(X, I), FVector3f(B.At.X + X, B.At.Y + Hoop[I].X, 30), FVector3f(B.At.X + X, B.At.Y + Hoop[I + 1].X, 30), At(X, I + 1), FVector3f(K ? 1.f : -1.f, 0, 0)); }
					}
				}
				Fr.Tube(At(-558, Nh - 1), At(558, Nh - 1), 3, 8); Fr.Tube(At(-558, 1), At(558, 1), 1.8f, 6); Fr.Tube(At(-558, 0) + FVector3f(0, 0, 3), At(558, 0) + FVector3f(0, 0, 3), 3, 6);
				for (const float X : {-558.f, 558.f}) { Fr.Tube(FVector3f(B.At.X + X, B.At.Y + 22, 0), At(X, Nh - 1), 2.6f, 8); Fr.Tube(FVector3f(B.At.X + X, B.At.Y - 118, 30), FVector3f(B.At.X + X, B.At.Y + 22, 30), 1.8f, 6); }
				Put(Fr, TEXT("Steel"), {TEXT("M_Steel"), FLinearColor(0.52f, 0.54f, 0.56f), false}, true);
				Put(Gl, TEXT("Pane"), {TEXT("M_Pane"), FLinearColor::White, false}, true);
				UMaterialInstanceDynamic* M = StandMat(TEXT("M_Seat"));
				if (M) { M->SetVectorParameterValue(TEXT("Color"), B.Color * 0.8f); C->SetMaterial(0, M); }
				C->BuildTreeIfOutdated(false, true);
				C->RegisterComponent();
			}
			// the flags need somebody to hold them: a pole down to the hands
			FMk Pole;
			for (const FTransform& T : Flags) { Pole.Tube(FVector3f(T.TransformPosition(FVector(0, 0, 95))), FVector3f(T.TransformPosition(FVector(0, 0, 254))), 1.5f, 6); }
			Put(Pole, TEXT("Pole"), {TEXT("M_Steel"), FLinearColor(0.35f, 0.33f, 0.3f), false, 0, 0.6f}, false);
		}
		// the scoreboard hangs from the edge of the roof
		if (Pi == Far && Board.GetScale3D().X > 0)
		{
			FMk Hang;
			for (const float X : {-430.f, 430.f}) { const FVector3f A(Board.TransformPosition(FVector(X, 0, 300))); Hang.Tube(A, FVector3f(A.X, A.Y, RoofIn + 10), 5, 8); }
			Put(Hang, TEXT("Steel"), {TEXT("M_Steel"), FLinearColor(0.52f, 0.54f, 0.56f), false}, false);
		}
	}
	UE_LOG(LogVFStand, Log, TEXT("bowl: %d rows, upper tier from %d, %d seats, %d of %d people, %d triangles, %.1f s"), Nr, Up, AllSeats, AllFans, Fans.Num(), AllTris, FPlatformTime::Seconds() - T0);
	return true;
}
