// The dressing room at half time. The game sends the same simple room it draws itself; here every piece is measured and built again finer: planks with edges, stitched cushions, folded towels, real shirts.
#include "VFDirector.h"
#include "VFLink.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Async/ParallelFor.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Async/Async.h"
#include "StaticMeshResources.h"

DEFINE_LOG_CATEGORY_STATIC(LogVFRoom, Log, All);

namespace VFRoom
{
	using V3 = FVector3f;
	using V2 = FVector2f;

	double Num(const FJsonObject& J, const TCHAR* K, double Def = 0) { double V; return J.TryGetNumberField(K, V) ? V : Def; }
	FString Str(const FJsonObject& J, const TCHAR* K) { FString S; J.TryGetStringField(K, S); return S; }
	TArray<float> Nums(const FJsonObject& J, const TCHAR* K)
	{
		TArray<float> R;
		const TArray<TSharedPtr<FJsonValue>>* A;
		if (J.TryGetArrayField(K, A)) { for (const TSharedPtr<FJsonValue>& V : *A) { R.Add(static_cast<float>(V->AsNumber())); } }
		return R;
	}
	FVector Pt(double X, double Y, double Z) { return FVector(X, Z, Y) * 100.0; }
	FQuat Qt(double X, double Y, double Z, double W) { return FQuat(-X, -Z, -Y, W); }
	template <class T> T* Asset(const FString& N) { return LoadObject<T>(nullptr, *FString::Printf(TEXT("/Game/VF/Room/%s.%s"), *N, *N), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	float Rnd(uint32 A) { A ^= A >> 16; A *= 0x7feb352du; A ^= A >> 15; A *= 0x846ca68bu; A ^= A >> 16; return (A & 0xffffff) / 16777216.f; }

	/** Smooth noise, 0..1. */
	float Vn(float X, float Y)
	{
		const int32 I = FMath::FloorToInt(X), J = FMath::FloorToInt(Y);
		const auto At = [](int32 A, int32 B) { return Rnd(static_cast<uint32>(A) * 73856093u ^ static_cast<uint32>(B) * 19349663u ^ 0x5bd1e995u); };
		float U = X - I, V = Y - J;
		U = U * U * (3 - 2 * U); V = V * V * (3 - 2 * V);
		return FMath::Lerp(FMath::Lerp(At(I, J), At(I + 1, J), U), FMath::Lerp(At(I, J + 1), At(I + 1, J + 1), U), V);
	}
	/** Creases: sharp along lines, soft between them. */
	float Fold(float X, float Y) { const float A = 1 - FMath::Abs(Vn(X, Y) * 2 - 1); return A * A; }

	/** One closed piece of a mesh: its vertices, the box it fills along its own edges, and its long axis. */
	struct FPiece
	{
		int32 N = 0;
		V3 Mid, Ax[3], Half, Long;
		float Len = 0, Wide = 0;	// along the long axis, and the furthest from it: half sizes
		TArray<uint32> Tri;			// corner numbers in the mesh it came from
	};

	TArray<FPiece> Split(const FVFRoomGeo& G)
	{
		TArray<int32> Up;
		Up.SetNumUninitialized(G.P.Num());
		TMap<FIntVector, int32> At;
		const auto Root = [&Up](int32 A) { while (Up[A] != A) { Up[A] = Up[Up[A]]; A = Up[A]; } return A; };
		for (int32 K = 0; K < Up.Num(); ++K)
		{
			Up[K] = K;
			int32& F = At.FindOrAdd(FIntVector(FMath::RoundToInt(G.P[K].X * 200), FMath::RoundToInt(G.P[K].Y * 200), FMath::RoundToInt(G.P[K].Z * 200)), K);
			Up[Root(K)] = Root(F);
		}
		for (int32 T = 0; T + 2 < G.I.Num(); T += 3) { Up[Root(G.I[T + 1])] = Root(G.I[T]); Up[Root(G.I[T + 2])] = Root(G.I[T]); }
		TMap<int32, int32> Nr;
		TArray<FPiece> Out;
		TArray<TArray<int32>> Vs;
		for (int32 K = 0; K < Up.Num(); ++K)
		{
			int32& I = Nr.FindOrAdd(Root(K), -1);
			if (I < 0) { I = Out.AddDefaulted(); Vs.AddDefaulted(); }
			Vs[I].Add(K);
		}
		for (int32 T = 0; T + 2 < G.I.Num(); T += 3) { Out[Nr[Root(G.I[T])]].Tri.Append({G.I[T], G.I[T + 1], G.I[T + 2]}); }
		for (int32 C = 0; C < Out.Num(); ++C)
		{
			FPiece& B = Out[C];
			B.N = Vs[C].Num();
			// its own directions: the normal of the largest face, then of the largest one across it
			for (int32 Pass = 0; Pass < 2; ++Pass)
			{
				float Best = 0;
				for (int32 T = 0; T < B.Tri.Num(); T += 3)
				{
					const V3 X = V3::CrossProduct(G.P[B.Tri[T + 1]] - G.P[B.Tri[T]], G.P[B.Tri[T + 2]] - G.P[B.Tri[T]]);
					const float A = X.Size();
					if (A > Best && (Pass == 0 || FMath::Abs(X.GetSafeNormal() | B.Ax[0]) < 0.03f)) { Best = A; B.Ax[Pass] = X.GetSafeNormal(); }
				}
				if (Best <= 0) { B.Ax[Pass] = Pass ? V3::CrossProduct(B.Ax[0], FMath::Abs(B.Ax[0].Z) < 0.9f ? V3(0, 0, 1) : V3(1, 0, 0)).GetSafeNormal() : V3(0, 0, 1); }
			}
			B.Ax[2] = V3::CrossProduct(B.Ax[0], B.Ax[1]).GetSafeNormal();
			V3 Sum(0, 0, 0);
			float L[3] = {1e9f, 1e9f, 1e9f}, H[3] = {-1e9f, -1e9f, -1e9f};
			for (const int32 K : Vs[C])
			{
				Sum += G.P[K];
				for (int32 A = 0; A < 3; ++A) { const float D = G.P[K] | B.Ax[A]; L[A] = FMath::Min(L[A], D); H[A] = FMath::Max(H[A], D); }
			}
			B.Mid = B.Ax[0] * ((L[0] + H[0]) / 2) + B.Ax[1] * ((L[1] + H[1]) / 2) + B.Ax[2] * ((L[2] + H[2]) / 2);
			B.Half = V3(H[0] - L[0], H[1] - L[1], H[2] - L[2]) / 2;
			// the long axis of round things
			Sum /= B.N;
			float M[3][3] = {};
			for (const int32 K : Vs[C]) { const V3 D = G.P[K] - Sum; for (int32 A = 0; A < 3; ++A) { for (int32 E = 0; E < 3; ++E) { M[A][E] += D[A] * D[E]; } } }
			V3 D(0.61f, 0.52f, 0.6f);
			for (int32 K = 0; K < 60; ++K) { D = V3(M[0][0] * D.X + M[0][1] * D.Y + M[0][2] * D.Z, M[1][0] * D.X + M[1][1] * D.Y + M[1][2] * D.Z, M[2][0] * D.X + M[2][1] * D.Y + M[2][2] * D.Z).GetSafeNormal(); }
			B.Long = D;
			float Lo = 1e9f, Hi = -1e9f;
			for (const int32 K : Vs[C]) { const V3 O = G.P[K] - Sum; const float A = O | D; Lo = FMath::Min(Lo, A); Hi = FMath::Max(Hi, A); B.Wide = FMath::Max(B.Wide, (O - D * A).Size()); }
			B.Len = (Hi - Lo) / 2;
		}
		return Out;
	}

	/** Collects faces. Uv: metres along the piece; Ed: centimetres to its two nearest edges, or whatever the material wants. */
	struct FMk
	{
		TArray<V3> P, N;
		TArray<V2> U, E;
		TArray<uint32> I;
		uint32 Seed = 1;

		void Tri(uint32 A, uint32 B, uint32 C)
		{
			// Unreal's front faces are clockwise
			if ((V3::CrossProduct(P[B] - P[A], P[C] - P[A]) | (N[A] + N[B] + N[C])) > 0) { Swap(B, C); }
			I.Append({A, B, C});
		}
		uint32 Put(const V3& Pp, const V3& Nn, const V2& Uu, const V2& Ee) { P.Add(Pp); N.Add(Nn); U.Add(Uu); E.Add(Ee); return P.Num() - 1; }

		/** A box with rounded edges. Puff lets the face along axis PuffAx swell like a cushion. */
		void Box(const V3& C, const V3* Ax, const V3& H, float Bevel, int32 Seg = 1, int32 Mid = 1, float Puff = 0, int32 PuffAx = -1, const V3& Hide = V3(0, 0, 0))
		{
			++Seed;
			const float B = FMath::Min(Bevel, FMath::Min3(H.X, H.Y, H.Z) * 0.98f);
			const V2 Off(Rnd(Seed * 7) * 9, Rnd(Seed * 13) * 9);
			TArray<float> L[3];
			for (int32 A = 0; A < 3; ++A)
			{
				for (int32 K = 0; K < Seg; ++K) { L[A].Add(-H[A] + B * K / Seg); }
				for (int32 K = 0; K <= Mid; ++K) { L[A].Add(FMath::Lerp(-H[A] + B, H[A] - B, static_cast<float>(K) / Mid)); }
				for (int32 K = 1; K <= Seg; ++K) { L[A].Add(H[A] - B + B * K / Seg); }
			}
			for (int32 F = 0; F < 6; ++F)
			{
				const int32 A = F / 2;
				int32 Ua = (A + 1) % 3, Va = (A + 2) % 3;
				if (H[Va] > H[Ua]) { Swap(Ua, Va); } // the grain runs along the piece
				const float S = F % 2 ? 1 : -1;
				if ((Ax[A] * S | Hide) > 0.9f) { continue; } // nobody sees that side
				const uint32 K0 = P.Num();
				const int32 Nu = L[Ua].Num(), Nv = L[Va].Num();
				for (const float Cv : L[Va])
				{
					for (const float Cu : L[Ua])
					{
						V3 Q;
						Q[A] = S * H[A]; Q[Ua] = Cu; Q[Va] = Cv;
						V3 In;
						for (int32 X = 0; X < 3; ++X) { In[X] = FMath::Clamp(Q[X], -H[X] + B, H[X] - B); }
						V3 Nr = (Q - In).GetSafeNormal();
						Q = In + Nr * B;
						if (Puff > 0 && (PuffAx < 0 || PuffAx == A))
						{
							const float X = Cu / H[Ua], Y = Cv / H[Va], X4 = X * X * X * X, Y4 = Y * Y * Y * Y;
							Q[A] += S * Puff * (1 - X4) * (1 - Y4);
							Nr[Ua] += Puff * 4 * X * X * X / H[Ua] * (1 - Y4); Nr[Va] += Puff * 4 * Y * Y * Y / H[Va] * (1 - X4);
							Nr = Nr.GetSafeNormal();
						}
						Put(C + Ax[0] * Q.X + Ax[1] * Q.Y + Ax[2] * Q.Z, Ax[0] * Nr.X + Ax[1] * Nr.Y + Ax[2] * Nr.Z, V2(Cu, Cv) / 100 + Off, V2(H[Ua] - FMath::Abs(Cu), H[Va] - FMath::Abs(Cv)));
					}
				}
				for (int32 Y = 0; Y + 1 < Nv; ++Y) { for (int32 X = 0; X + 1 < Nu; ++X) { const uint32 K = K0 + Y * Nu + X; Tri(K, K + 1, K + Nu); Tri(K + 1, K + Nu + 1, K + Nu); } }
			}
		}

		/** Turned on a lathe: pairs of (along, radius) from A towards D. Uv: around and along in 0..1. */
		void Lathe(const V3& A, const V3& D, TConstArrayView<V2> Pr, int32 Seg, float Flat = 1)
		{
			const V3 X = V3::CrossProduct(D, FMath::Abs(D.Z) < 0.9f ? V3(0, 0, 1) : V3(1, 0, 0)).GetSafeNormal(), Y = V3::CrossProduct(D, X);
			const uint32 K0 = P.Num();
			for (int32 R = 0; R < Pr.Num(); ++R)
			{
				const V2 T = (Pr[FMath::Min(R + 1, Pr.Num() - 1)] - Pr[FMath::Max(R - 1, 0)]).GetSafeNormal();
				for (int32 S = 0; S <= Seg; ++S)
				{
					const float W = 2 * PI * S / Seg;
					const V3 O = X * FMath::Cos(W) + Y * (FMath::Sin(W) * Flat);
					Put(A + D * Pr[R].X + O * Pr[R].Y, (O.GetSafeNormal() * T.X - D * T.Y).GetSafeNormal(), V2(static_cast<float>(S) / Seg, Pr[R].X), V2(Pr[R].X, Pr[R].Y));
				}
			}
			for (int32 R = 0; R + 1 < Pr.Num(); ++R) { for (int32 S = 0; S < Seg; ++S) { const uint32 K = K0 + R * (Seg + 1) + S; Tri(K, K + 1, K + Seg + 1); Tri(K + 1, K + Seg + 2, K + Seg + 1); } }
		}

		void Tube(const TArray<V3>& L, float R, int32 Seg = 8)
		{
			const uint32 K0 = P.Num();
			float Run = 0;
			for (int32 K = 0; K < L.Num(); ++K)
			{
				const V3 D = (L[FMath::Min(K + 1, L.Num() - 1)] - L[FMath::Max(K - 1, 0)]).GetSafeNormal(), X = V3::CrossProduct(D, FMath::Abs(D.Z) < 0.95f ? V3(0, 0, 1) : V3(1, 0, 0)).GetSafeNormal(), Y = V3::CrossProduct(D, X);
				if (K) { Run += (L[K] - L[K - 1]).Size(); }
				for (int32 S = 0; S <= Seg; ++S) { const float W = 2 * PI * S / Seg; const V3 O = X * FMath::Cos(W) + Y * FMath::Sin(W); Put(L[K] + O * R, O, V2(Run / 100, static_cast<float>(S) / Seg), V2(9, 9)); }
			}
			for (int32 K = 0; K + 1 < L.Num(); ++K) { for (int32 S = 0; S < Seg; ++S) { const uint32 Q = K0 + K * (Seg + 1) + S; Tri(Q, Q + 1, Q + Seg + 1); Tri(Q + 1, Q + Seg + 2, Q + Seg + 1); } }
		}

		/** A sports bag: a soft barrel with a flat belly, sagging a little between its ends, Rx wide and R high; Pw: 2 round, 5 a box. Web gets its handles and the pull of the zip. Uv: along -1..1, around 0..1 from the top. */
		void Bag(const V3& C, const V3& D, float Len, float Rx, float R, float Pw, FMk* Web)
		{
			++Seed;
			const V3 Z(0, 0, 1), Y = V3::CrossProduct(Z, D).GetSafeNormal();
			constexpr int32 Nl = 30, Na = 40;
			const uint32 K0 = P.Num();
			const float Of = Rnd(Seed) * 9;
			const auto At = [&](float T, float A)
			{
				const float End = FMath::Pow(FMath::Abs(T), 9.f), Sag = 1 - 0.07f * (1 - T * T) + 0.03f * FMath::Sin(T * 7 + Of) * FMath::Sin(A * 3 + Of);
				const float Cs = FMath::Cos(A), Sn = FMath::Sin(A), Sq = 1.f / FMath::Pow(FMath::Pow(FMath::Abs(Cs), Pw) + FMath::Pow(FMath::Abs(Sn), Pw), 1 / Pw);
				const float Dent = 1 - 0.09f * (Vn(T * 2.6f + Of * 7, A * 1.3f) - 0.3f) - 0.05f * Fold(T * 5 + Of, A * 0.8f);	// not packed full
				const float Rr = Sq * Sag * Dent * (1 - (Pw > 3.5f ? 0.14f : 0.24f) * End);
				return C + D * (Len * (T + 0.012f * FMath::Sin(A * 4 + Of) * (1 - End))) + Y * (Sn * Rr * Rx) + Z * FMath::Max(Cs * Rr * R * 0.93f, -R * 0.90f);
			};
			for (int32 K = 0; K <= Nl; ++K)
			{
				const float T = FMath::Sin((static_cast<float>(K) / Nl - 0.5f) * PI);
				for (int32 S = 0; S <= Na; ++S)
				{
					const float A = 2 * PI * S / Na, Eps = 0.02f;
					const V3 Tu = At(FMath::Min(T + Eps, 1.f), A) - At(FMath::Max(T - Eps, -1.f), A), Ta = At(T, A + Eps) - At(T, A - Eps);
					V3 Nr = V3::CrossProduct(Tu, Ta).GetSafeNormal();
					if ((Nr | (At(T, A) - C)) < 0) { Nr = -Nr; }
					Put(At(T, A), Nr, V2(T, static_cast<float>(S) / Na), V2(Len * T, R));
				}
			}
			for (int32 K = 0; K < Nl; ++K) { for (int32 S = 0; S < Na; ++S) { const uint32 Q = K0 + K * (Na + 1) + S; Tri(Q, Q + 1, Q + Na + 1); Tri(Q + 1, Q + Na + 2, Q + Na + 1); } }
			for (const float Sg : {-1.f, 1.f})
			{
				const uint32 M = Put(C + D * (Len * Sg * 1.02f) + Z * (R * 0.02f), D * Sg, V2(Sg * 1.2f, 0), V2(Len * Sg, 0));
				for (int32 S = 0; S <= Na; ++S) { Put(At(Sg, 2 * PI * S / Na), D * Sg, V2(Sg * 1.2f, static_cast<float>(S) / Na), V2(Len * Sg, R)); }
				for (int32 S = 0; S < Na; ++S) { Tri(M, M + 1 + S, M + 2 + S); }
			}
			if (!Web) { return; }
			// two handles: up one side, over in a loop, down again
			const auto Out = [&](float T, float A) { const V3 Q = At(T, A), M = C + D * (Len * T); return V3((Q - M) - D * ((Q - M) | D)).GetSafeNormal(); };
			for (const float Sg : {-1.f, 1.f})
			{
				TArray<V3> L, F;
				const float A0 = 2.45f, A1 = 0.50f, T0 = 0.40f;
				for (int32 K = 0; K <= 12; ++K) { const float A = Sg * FMath::Lerp(A0, A1, K / 12.f); F.Add(Out(-T0, A)); L.Add(At(-T0, A) + F.Last() * 0.35f); }
				const V3 Pa = L.Last(), Pb = At(T0, Sg * A1) + Out(T0, Sg * A1) * 0.35f, Fa = F.Last();
				for (int32 K = 1; K < 14; ++K)
				{
					const float Uk = K / 14.f, S = FMath::Sin(PI * Uk), S2 = FMath::Pow(S, 0.7f);
					// one stands up, the other has fallen to its side
					L.Add(FMath::Lerp(Pa, Pb, Uk) + (Sg > 0 ? Z * (S2 * R * 0.62f) - Y * (S * Rx * 0.18f) : Z * (S * R * 0.16f) + Y * (Sg * S2 * Rx * 0.50f)));
					F.Add(FMath::Lerp(Fa, Sg > 0 ? V3(Y * 0.9f + Z * 0.3f) : V3(Z), S).GetSafeNormal());
				}
				for (int32 K = 0; K <= 12; ++K) { const float A = Sg * FMath::Lerp(A1, A0, K / 12.f); F.Add(Out(T0, A)); L.Add(At(T0, A) + F.Last() * 0.35f); }
				Web->Band(L, F, 3.2f, 0.16f);
			}
			{
				const V3 Q = At(0.62f, 0) + Z * 0.5f;
				Web->Band({Q, Q + D * 1.5f + Y * 0.6f + Z * 0.25f, Q + D * 3.2f + Y * 1.5f}, {Z, Z, Z}, 1.0f, 0.12f);
			}
		}

		/** New normals for soft things from vertex V0 and corner I0 on: whatever lies in one place shares one. */
		void Soften(uint32 V0, int32 I0)
		{
			TMap<FIntVector, V3> At;
			const auto Key = [this](uint32 V) { return FIntVector(FMath::RoundToInt(P[V].X * 50), FMath::RoundToInt(P[V].Y * 50), FMath::RoundToInt(P[V].Z * 50)); };
			for (int32 T = I0; T + 2 < I.Num(); T += 3)
			{
				V3 X = V3::CrossProduct(P[I[T + 1]] - P[I[T]], P[I[T + 2]] - P[I[T]]);
				if ((X | (N[I[T]] + N[I[T + 1]] + N[I[T + 2]])) < 0) { X = -X; }
				for (int32 K = 0; K < 3; ++K) { At.FindOrAdd(Key(I[T + K]), V3(0, 0, 0)) += X; }
			}
			for (int32 V = V0; V < P.Num(); ++V) { if (const V3* X = At.Find(Key(V))) { N[V] = X->GetSafeNormal(1e-8f, N[V]); } }
		}

		/** A thick towel, folded twice: two soft layers that give way to each other. */
		void Towel(const V3& C, const V3* Ax, const V3& Hf, int32 Up)
		{
			for (int32 L = 0; L < 2; ++L)
			{
				const uint32 V0 = P.Num();
				const int32 I0 = I.Num();
				V3 H = Hf;
				H[Up] = Hf[Up] * 0.54f;
				V3 At = C + V3(0, 0, (L ? 0.48f : -0.48f) * Hf[Up]);
				for (int32 A = 0; A < 3; ++A) { if (A != Up) { At += Ax[A] * ((Rnd(Seed * 31 + A * 7 + L) - 0.5f) * 1.5f); H[A] -= 0.7f + Rnd(Seed * 17 + A + L * 5) * 0.8f; } }
				Box(At, Ax, H, H[Up] * 0.96f, 3, 6, 0, -1, L ? V3(0, 0, 0) : V3(0, 0, 1));
				const float Of = Rnd(Seed) * 50;
				for (int32 V = V0; V < P.Num(); ++V)
				{
					V3& Q = P[V];
					const float W = Vn(Q.X * 0.11f + Of, Q.Y * 0.11f) - 0.5f, W2 = Vn(Q.X * 0.33f, Q.Y * 0.33f + Of) - 0.5f;
					Q.Z += W * 1.1f + W2 * 0.25f;
					Q += V3(N[V].X, N[V].Y, 0) * (W * 0.7f);
				}
				Soften(V0, I0);
			}
		}

		/** A towel dropped on the floor: cloth pushed together until it folds over itself. */
		void Heap(const V3& C, float R)
		{
			++Seed;
			constexpr int32 Nn = 56;
			const uint32 V0 = P.Num();
			const int32 I0 = I.Num();
			const float Of = Rnd(Seed) * 90, Tn = Rnd(Seed * 3) * PI, Lx = 1.25f, Ly = 0.85f;
			for (int32 Y = 0; Y <= Nn; ++Y)
			{
				for (int32 X = 0; X <= Nn; ++X)
				{
					const float Uk = 2.f * X / Nn - 1, V = 2.f * Y / Nn - 1, U4 = Uk * Uk * Uk * Uk, V4 = V * V * V * V, In = (1 - U4) * (1 - V4);
					// the square pulled together, its sides wavy
					const float Px = Uk * Lx * (0.86f + 0.24f * Vn(V * 1.1f + Of, 3)) + (Vn(Uk * 1.5f + Of, V * 1.5f) - 0.5f) * 0.42f, Py = V * Ly * (0.84f + 0.28f * Vn(Uk * 1.1f + Of, 8)) + (Vn(Uk * 1.4f + 40, V * 1.4f + Of) - 0.5f) * 0.42f;
					const float H = 0.05f + 0.50f * Fold(Uk * 1.7f + V * 0.6f + Of, V * 0.8f) + 0.36f * Fold(Uk * 0.9f - V * 2.1f + Of, V * 1.1f + 20) + 0.22f * Vn(Uk * 4.5f + Of, V * 3.5f);
					const float Z = 1.3f + R * 0.46f * FMath::Pow(FMath::Max(In, 0.f), 0.45f) * H + 0.4f * Vn(Uk * 5 + Of, V * 5);
					const float Cs = FMath::Cos(Tn), Sn = FMath::Sin(Tn);
					Put(V3(C.X + (Px * Cs - Py * Sn) * R * 0.8f, C.Y + (Px * Sn + Py * Cs) * R * 0.8f, Z), V3(0, 0, 1), V2(Uk, V), V2((1 - FMath::Abs(Uk)) * R, (1 - FMath::Abs(V)) * R));
				}
			}
			for (int32 Y = 0; Y < Nn; ++Y) { for (int32 X = 0; X < Nn; ++X) { const uint32 K = V0 + Y * (Nn + 1) + X; Tri(K, K + 1, K + Nn + 1); Tri(K + 1, K + Nn + 2, K + Nn + 1); } }
			Soften(V0, I0);
			// the hem, seen from the side: cloth is a finger thick
			for (int32 Sd = 0; Sd < 4; ++Sd)
			{
				const uint32 K0 = P.Num();
				for (int32 S = 0; S <= Nn; ++S)
				{
					const uint32 K = V0 + (Sd == 0 ? S : Sd == 1 ? Nn * (Nn + 1) + S : Sd == 2 ? S * (Nn + 1) : S * (Nn + 1) + Nn);
					const V3 Q = P[K], O = V3(Q.X - C.X, Q.Y - C.Y, 0).GetSafeNormal();
					Put(Q, (O + V3(0, 0, 0.7f)).GetSafeNormal(), V2(S * 0.01f, 0), V2(0, 0)); Put(V3(Q.X, Q.Y, 0.1f) + O * 0.25f, O, V2(S * 0.01f, 0.01f), V2(0, 0));
				}
				for (int32 S = 0; S < Nn; ++S) { const uint32 K = K0 + S * 2; Tri(K, K + 1, K + 2); Tri(K + 1, K + 3, K + 2); }
			}
		}

		/** Webbing: a flat band along L, its face towards F. */
		void Band(const TArray<V3>& L, const TArray<V3>& F, float Wd, float Th)
		{
			float Run = 0;
			const uint32 K0 = P.Num();
			for (int32 K = 0; K < L.Num(); ++K)
			{
				const V3 T = (L[FMath::Min(K + 1, L.Num() - 1)] - L[FMath::Max(K - 1, 0)]).GetSafeNormal(), W = V3::CrossProduct(T, F[K]).GetSafeNormal(), Nf = V3::CrossProduct(W, T);
				if (K) { Run += (L[K] - L[K - 1]).Size(); }
				const V3 A = L[K] - W * (Wd / 2), B = L[K] + W * (Wd / 2), Q = Nf * Th;
				Put(A + Q, Nf, V2(Run / 100, 0), V2(0, 9)); Put(B + Q, Nf, V2(Run / 100, Wd / 100), V2(0, 9));
				Put(B + Q, W, V2(Run / 100, 0), V2(0, 9)); Put(B - Q, W, V2(Run / 100, 0), V2(0, 9));
				Put(B - Q, -Nf, V2(Run / 100, Wd / 100), V2(0, 9)); Put(A - Q, -Nf, V2(Run / 100, 0), V2(0, 9));
				Put(A - Q, -W, V2(Run / 100, 0), V2(0, 9)); Put(A + Q, -W, V2(Run / 100, 0), V2(0, 9));
			}
			for (int32 K = 0; K + 1 < L.Num(); ++K) { for (int32 S = 0; S < 8; S += 2) { const uint32 Q = K0 + K * 8 + S; Tri(Q, Q + 1, Q + 8); Tri(Q + 1, Q + 9, Q + 8); } }
		}

		void Raw(const FVFRoomGeo& G, const FPiece& B)
		{
			TMap<uint32, uint32> Of;
			for (const uint32 V : B.Tri)
			{
				uint32* K = Of.Find(V);
				I.Add(K ? *K : Of.Add(V, Put(G.P[V], G.N[V], G.U.IsValidIndex(V) ? G.U[V] : V2(0, 0), V2(9, 9))));
			}
		}
	};
}

using namespace VFRoom;

// ---- what arrives

bool AVFDirector::RoomJson(const FString& K, const FJsonObject& J, const uint8* D, int64 N)
{
	if (K == TEXT("room"))
	{
		RoomClear();
		bRoomIn = true;
		RoomT0 = FPlatformTime::Seconds();
		RoomInfo = MakeShared<FJsonObject>(J);
		return true;
	}
	if (K == TEXT("roomend"))
	{
		const bool bWas = bRoom;
		RoomClear();
		if (bWas) { Frames.Reset(); bClock = false; GEngine->ForceGarbageCollection(true); }	// a room is 0.3 GB, and the clean-up by the clock comes only every ten minutes; here the picture cuts anyway
		return true;
	}
	if (!bRoomIn) { return false; }
	const uint32 Id = static_cast<uint32>(VFRoom::Num(J, TEXT("id")));
	if (K == TEXT("ready") && VFRoom::Num(J, TEXT("room")) != 0) { RoomBuild(); return true; }
	if (!RoomId(Id)) { return false; }
	if (K == TEXT("geo")) { RoomGeometry(J, D, N); return true; }
	if (K == TEXT("mat"))
	{
		FVFRoomMat& M = RoomMats.FindOrAdd(Id);
		M.Kind = Str(J, TEXT("kind"));
		const TArray<float> C = Nums(J, TEXT("c"));
		if (C.Num() == 3) { M.C = FLinearColor(C[0], C[1], C[2]); }
		M.Map = static_cast<uint32>(VFRoom::Num(J, TEXT("map")));
		M.Glow = VFRoom::Num(J, TEXT("ei"));
		return true;
	}
	if (K == TEXT("mesh"))
	{
		const TArray<float> E = Nums(J, TEXT("m"));
		if (E.Num() != 16) { return true; }
		FVFRoomMesh& M = RoomMeshes.AddDefaulted_GetRef();
		M.Id = Id;
		M.Geo = static_cast<uint32>(VFRoom::Num(J, TEXT("geo")));
		M.Mat = static_cast<uint32>(VFRoom::Num(J, TEXT("mat")));
		M.Who = static_cast<int32>(VFRoom::Num(J, TEXT("who"), -1));
		FMatrix X = FMatrix::Identity;
		const int32 S[3] = {0, 2, 1};
		for (int32 C = 0; C < 3; ++C) { for (int32 R = 0; R < 3; ++R) { X.M[C][R] = E[S[C] * 4 + S[R]]; } X.M[3][C] = E[12 + S[C]] * 100.0; }
		M.X.SetFromMatrix(X);
		return true;
	}
	if (K == TEXT("char"))
	{
		RoomWho.Add(MakeShared<FJsonObject>(J));
		// his head and hair may not be here yet: read them while the rest of the room comes in
		const TSharedPtr<FJsonObject>* Who;
		if (J.TryGetObjectField(TEXT("who"), Who)) { for (const FString& N : FVFAthlete::Files(**Who)) { RoomRead(N); } }
		return true;
	}
	return false; // pictures go the usual way
}

void AVFDirector::RoomGeometry(const FJsonObject& J, const uint8* D, int64 Size)
{
	const int32 N = static_cast<int32>(VFRoom::Num(J, TEXT("n"))), Ni = static_cast<int32>(VFRoom::Num(J, TEXT("ni")));
	bool bUv = false;
	if (!J.TryGetBoolField(TEXT("uv"), bUv)) { bUv = VFRoom::Num(J, TEXT("uv")) != 0; }
	const int32 Wd = bUv ? 8 : 6;
	if (N <= 0 || Ni <= 0 || Size < static_cast<int64>(N) * Wd * 4 + static_cast<int64>(Ni) * 4) { return; }
	TArray<float> F;
	F.SetNumUninitialized(N * Wd);
	FMemory::Memcpy(F.GetData(), D, F.Num() * 4);
	FVFRoomGeo G;
	for (int32 K = 0; K < N; ++K)
	{
		G.P.Add(V3(F[K * 3], F[K * 3 + 2], F[K * 3 + 1]) * 100.f);
		const float* Q = &F[(N + K) * 3];
		G.N.Add(V3(Q[0], Q[2], Q[1]));
		if (bUv) { G.U.Add(V2(F[N * 6 + K * 2], F[N * 6 + K * 2 + 1])); }
	}
	G.I.SetNumUninitialized(Ni);
	FMemory::Memcpy(G.I.GetData(), D + static_cast<int64>(F.Num()) * 4, static_cast<int64>(Ni) * 4);
	for (const uint32 X : G.I) { if (X >= static_cast<uint32>(N)) { return; } }
	RoomGeos.Add(static_cast<uint32>(VFRoom::Num(J, TEXT("id"))), MoveTemp(G));
}

void AVFDirector::ReadRoom(const uint8* D, int64 Num)
{
	if (!bRoomIn || Num < 56) { return; }
	int64 O = 4;
	const auto F = [&]() { float V = 0; if (O + 4 <= Num) { FMemory::Memcpy(&V, D + O, 4); } O += 4; return V; };
	const auto U = [&]() { uint32 V = 0; if (O + 4 <= Num) { FMemory::Memcpy(&V, D + O, 4); } O += 4; return V; };
	FVFRoomFrame R;
	R.bCut = D[1] == 1;
	FMemory::Memcpy(&R.T, D + O, 8); O += 8;
	const float Px = F(), Py = F(), Pz = F(), Qx = F(), Qy = F(), Qz = F(), Qw = F();
	R.Cam = Pt(Px, Py, Pz) + RoomAt();
	const FQuat Q = Qt(Qx, Qy, Qz, Qw);
	R.Rot = FRotationMatrix::MakeFromXZ(Q.RotateVector(FVector(0, -1, 0)), Q.RotateVector(FVector(0, 0, 1))).ToQuat();
	R.Fov = F(); R.Aspect = F();
	const uint32 Nc = U(), Nb = U();
	if (Nb != 44) { return; }
	for (uint32 K = 0; K < Nc && O + 44 + Nb * 28 <= Num; ++K)
	{
		FVFRoomPose& P = R.People.AddDefaulted_GetRef();
		P.Id = U();
		const float X = F(), Y = F(), Z = F();
		P.Pos = Pt(X, Y, Z) + RoomAt();
		P.Yaw = F(); P.Scale = F();
		for (float& V : P.Face) { V = F(); }
		P.Q.Reserve(Nb); P.P.Reserve(Nb);
		for (uint32 B = 0; B < Nb; ++B)
		{
			const float A = F(), Be = F(), C = F(), E = F(), G = F(), H = F(), W = F();
			P.P.Add(Pt(A, Be, C)); P.Q.Add(Qt(E, G, H, W));
		}
	}
	const double Off = FPlatformTime::Seconds() * 1000.0 - R.T;
	if (!bRoomClock || FMath::Abs(Off - RoomOffset) > 400) { RoomOffset = Off; bRoomClock = true; }
	else { RoomOffset = Off < RoomOffset ? Off : RoomOffset + (Off - RoomOffset) * 0.01; }
	if (RoomFrames.Num() && R.T < RoomFrames.Last().T) { RoomFrames.Reset(); }
	RoomFrames.Add(MoveTemp(R));
	if (RoomFrames.Num() > 60) { RoomFrames.RemoveAt(0, 30); }
}

// ---- building

UStaticMeshComponent* AVFDirector::RoomMesh(UStaticMesh* M, UMaterialInterface* Mat, const FTransform& X, bool bCast)
{
	UStaticMeshComponent* C = Add<UStaticMeshComponent>();
	C->SetStaticMesh(M);
	C->SetMobility(EComponentMobility::Movable);
	C->SetWorldTransform(X * FTransform(RoomAt()));
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCastShadow(bCast);
	if (Mat) { C->SetMaterial(0, Mat); }
	C->SetVisibility(false);
	C->RegisterComponent();
	RoomParts.Add(C);
	return C;
}

UMaterialInstanceDynamic* AVFDirector::RoomMat(const TCHAR* Name, const FLinearColor& C, uint32 Map)
{
	UMaterialInterface* B = Asset<UMaterialInterface>(Name);
	if (!B) { B = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/VF/%s.%s"), Name, *FPaths::GetCleanFilename(Name)), nullptr, LOAD_NoWarn | LOAD_Quiet); }
	if (!B) { UE_LOG(LogVFRoom, Error, TEXT("missing material %s"), Name); return nullptr; }
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(B, this);
	M->SetVectorParameterValue(TEXT("Color"), C);
	if (Map) { if (UTexture2D* T = Tex(Map)) { M->SetTextureParameterValue(TEXT("Map"), T); } }
	return M;
}

/** What one mesh of the game turns into: worked out on every core, made into parts of the scene a few at a time. */
struct FRoomWork
{
	TArray<FPiece> Bs;
	FMk K, Web, Side;
	TUniquePtr<FStaticMeshRenderData> Dk, Dweb, Dside;	// the same, ready to become meshes
	const TCHAR* Name = nullptr;
	FLinearColor C = FLinearColor::White;
	bool bCast = true, bPlain = false, bOwn = false;	// bOwn: built where it is made, not from K
	TArray<FVector> Bags, Shade;						// Shade: x, y, half size of what stands on the floor
};

void AVFDirector::RoomBuild()
{
	if (bRoom || RoomQueue.Num()) { return; }
	const double T0 = FPlatformTime::Seconds();
	const float Hx = VFRoom::Num(*RoomInfo, TEXT("w"), 12) * 50, Hz = VFRoom::Num(*RoomInfo, TEXT("d"), 8.2) * 50, Top = VFRoom::Num(*RoomInfo, TEXT("h"), 3.05) * 100;

	FLinearColor Club(0.5f, 0.01f, 0.02f);
	{ const FString Ac = VFRoom::Str(*RoomInfo, TEXT("ac")); if (Ac.StartsWith(TEXT("#"))) { Club = FLinearColor(FColor::FromHex(Ac)); } }

	TArray<TSharedPtr<FRoomWork>> Work;
	for (int32 K = 0; K < RoomMeshes.Num(); ++K) { Work.Add(MakeShared<FRoomWork>()); }
	const TSharedRef<double> Took = MakeShared<double>(0);
	// beside the match, and beside the people who are built meanwhile. RoomClear waits for it before it takes anything away
	RoomShapes = Async(EAsyncExecution::ThreadPool, [this, Work, Took]()
	{
	const double Ts = FPlatformTime::Seconds();
	// where the caps are: they tell which end of a bottle is up
	TArray<V3> Caps, Folded;				// Folded: the towels on the shelves
	TArray<TPair<V3, float>> Big;		// the kit bags up there, and how long
	for (const FVFRoomMesh& M : RoomMeshes)
	{
		const FVFRoomGeo* G = RoomGeos.Find(M.Geo);
		if (G && RoomMats.FindRef(M.Mat).Kind == TEXT("plastic")) { for (const FPiece& B : Split(*G)) { if (B.N < 200) { Caps.Add(B.Mid); } } }
		if (G && RoomMats.FindRef(M.Mat).Kind == TEXT("towel")) { for (const FPiece& B : Split(*G)) { if (B.N == 1716 && B.Mid.Z > 185) { Folded.Add(B.Mid); } } }
		if (G && RoomMats.FindRef(M.Mat).Kind == TEXT("dark")) { for (const FPiece& B : Split(*G)) { if (B.Mid.Z > 185 && B.Mid.Z < 235 && B.N != 130 && B.N != 1716 && B.N != 24) { Big.Emplace(B.Mid, B.Len * 0.84f); } } }
	}
	const auto Room4 = [&Big](const V3& At, float Half) { for (const TPair<V3, float>& Q : Big) { if (FVector2f(Q.Key.X - At.X, Q.Key.Y - At.Y).Size() < Q.Value + Half + 9) { return false; } } return true; };	// a small bag only where no big one lies
	ParallelFor(RoomMeshes.Num(), [&](int32 Ix)
	{
		const FVFRoomMesh& M = RoomMeshes[Ix];
		const FVFRoomGeo* G = RoomGeos.Find(M.Geo);
		const FVFRoomMat* Mp = RoomMats.Find(M.Mat);
		if (!G || !Mp) { return; }
		const FVFRoomMat& Mt = *Mp;
		const FString& Kd = Mt.Kind;
		FRoomWork& Wk = *Work[Ix];
		if (Kd == TEXT("slat") || Kd == TEXT("shirt")) { Wk.bOwn = true; return; }
		if (Kd == TEXT("ball") || Kd == TEXT("boot")) { Wk.bOwn = true; Wk.Bs = Split(*G); return; }
		FMk &K = Wk.K, &Web = Wk.Web, &Side = Wk.Side;	// Side: pieces of the same mesh that are bags
		K.Seed = Web.Seed = Side.Seed = M.Geo;
		const TCHAR*& Name = Wk.Name;
		FLinearColor& C = Wk.C;
		C = Mt.C;
		bool& bCast = Wk.bCast;
		const bool bPlain = Kd == TEXT("floor") || Kd == TEXT("ceiling") || Kd == TEXT("sign") || Kd == TEXT("plate") || Kd == TEXT("screen") || Kd == TEXT("backlit");
		Wk.bPlain = bPlain;
		TArray<FPiece> Bs;
		if (!bPlain) { Bs = Split(*G); }
		if (Kd == TEXT("floor")) { Name = TEXT("M_RoomFloor"); bCast = false; }
		else if (Kd == TEXT("ceiling")) { Name = TEXT("M_RoomPaint"); C = FLinearColor(0.040f, 0.037f, 0.035f); }
		else if (Kd == TEXT("sign")) { Name = TEXT("M_RoomSign"); bCast = false; }
		else if (Kd == TEXT("plate") || Kd == TEXT("screen")) { Name = TEXT("M_RoomScreen"); bCast = false; }
		else if (Kd == TEXT("backlit")) { Name = TEXT("M_RoomLit"); C = FLinearColor(1, 1, 1) * (Mt.Glow > 0 ? Mt.Glow : 0.42f); bCast = false; }
		else if (Kd == TEXT("lamp") || Kd == TEXT("led")) { Name = TEXT("M_RoomGlow"); bCast = false; for (const FPiece& B : Bs) { K.Raw(*G, B); } }
		else if (Kd == TEXT("wood"))
		{
			Name = TEXT("M_RoomWood");
			C = FLinearColor::White;
			for (const FPiece& B : Bs) { K.Box(B.Mid, B.Ax, B.Half, B.N > 100 ? 1.2f : 0.22f, B.N > 100 ? 3 : 1); }
		}
		else if (Kd == TEXT("leather"))
		{
			Name = TEXT("M_RoomLeather");
			for (const FPiece& B : Bs)
			{
				if (B.Mid.Z > 185) { int32 Lg = 0; for (int32 A = 1; A < 3; ++A) { if (FMath::Abs(B.Ax[A].Z) < 0.5f && (FMath::Abs(B.Ax[Lg].Z) > 0.5f || B.Half[A] > B.Half[Lg])) { Lg = A; } } if (Room4(B.Mid, B.Half[Lg])) Side.Bag(B.Mid - V3(0, 0, 0.6f), V3(B.Ax[Lg].X, B.Ax[Lg].Y, 0).GetSafeNormal(), B.Half[Lg], 12.5f, 8.2f, 4.2f, &Web); continue; }	// a wash bag
				int32 Thin = 0;
				for (int32 A = 1; A < 3; ++A) { if (B.Half[A] < B.Half[Thin]) { Thin = A; } }
				K.Box(B.Mid, B.Ax, B.Half - V3(0.3f), FMath::Min(2.2f, B.Half[Thin] * 0.7f), 3, 8, FMath::Min(1.6f, B.Half[Thin] * 0.35f), Thin);
			}
		}
		else if (Kd == TEXT("towel"))
		{
			Name = TEXT("M_RoomTowel");
			C = FLinearColor(C.R * 0.80f, C.G * 0.785f, C.B * 0.755f);
			for (const FPiece& B : Bs)
			{
				if (B.N != 1716) { const float R = FMath::Max(B.Half.X, FMath::Max(B.Half.Y, B.Half.Z)); K.Heap(V3(B.Mid.X, B.Mid.Y, 0), FMath::Clamp(R * 0.72f, 18.f, 26.f)); Wk.Shade.Add(FVector(B.Mid.X, B.Mid.Y, 34)); continue; }
				int32 Up = 0;
				for (int32 A = 1; A < 3; ++A) { if (FMath::Abs(B.Ax[A].Z) > FMath::Abs(B.Ax[Up].Z)) { Up = A; } }
				K.Seed += 3;
				K.Towel(B.Mid, B.Ax, B.Half, Up);
			}
		}
		else if (Kd == TEXT("bottle"))
		{
			Name = TEXT("M_RoomBottle");
			bCast = false;
			for (const FPiece& B : Bs)
			{
				V3 D = B.Long;
				if (B.Half.X > 0) { float Bd = 1e9f; V3 Near = B.Mid + V3(0, 0, 1); for (const V3& Q : Caps) { const float E = (Q - B.Mid).SizeSquared(); if (E < Bd) { Bd = E; Near = Q; } } if (((Near - B.Mid) | D) < 0) { D = -D; } }
				const float R = FMath::Min(B.Wide, B.Len * 0.36f), L = B.Len * 2;
				TArray<V2> Pr = {{0.5f, 0}, {0.35f, R * 0.55f}, {0, R * 0.72f}, {0.25f, R * 0.93f}, {0.9f, R}};
				for (int32 S = 1; S <= 22; ++S) { const float T = S / 22.f; Pr.Add(V2(0.9f + T * L * 0.62f, R * (1 - 0.055f * FMath::Square(FMath::Max(0.f, FMath::Sin(T * PI * 7))) - 0.07f * FMath::Exp(-FMath::Square((T - 0.55f) / 0.12f))))); }
				for (int32 S = 1; S <= 8; ++S) { const float T = S / 8.f; Pr.Add(V2(0.9f + L * (0.62f + 0.26f * T), FMath::Lerp(R, R * 0.36f, T * T * (3 - 2 * T)))); }
				Pr.Add(V2(L, R * 0.34f));
				K.Lathe(B.Mid - D * B.Len, D, Pr, 18);
				if (B.Mid.Z < 40) { Wk.Shade.Add(FVector(B.Mid.X, B.Mid.Y, FMath::Abs(D.Z) > 0.7f ? 8 : 12)); }
			}
		}
		else if (Kd == TEXT("bag"))
		{
			Name = TEXT("M_RoomBag");
			for (const FPiece& B : Bs) { V3 D(B.Long.X, B.Long.Y, 0); if (B.Mid.Z < 40) { for (int32 A = -1; A < 2; ++A) { Wk.Bags.Add(FVector(B.Mid + D.GetSafeNormal() * (B.Len * 0.7f * A)) + RoomAt()); const V3 Q = B.Mid + D.GetSafeNormal() * (B.Len * 0.55f * A); Wk.Shade.Add(FVector(Q.X, Q.Y, 27)); } } K.Bag(B.Mid, D.GetSafeNormal(), B.Len, 14.5f, 12.6f, 2.7f, &Web); }
		}
		else
		{
			// painted things and metal: boxes get edges, everything already round stays as it came
			Name = Kd == TEXT("metal") ? TEXT("M_RoomMetal") : Kd == TEXT("plastic") || Kd == TEXT("tape") ? TEXT("M_RoomPlastic") : Kd == TEXT("strap") ? TEXT("M_RoomTowel") : TEXT("M_RoomPaint");
			for (const FPiece& B : Bs)
			{
				if (Kd == TEXT("strap")) { continue; }	// the bags bring their own
				if (Kd == TEXT("tape"))
				{
					// a few torn ends, no more
					if (Rnd(static_cast<uint32>(FMath::RoundToInt(B.Mid.X * 10 + B.Mid.Y * 77))) > 0.32f) { continue; }
					const int32 V0 = K.P.Num();
					K.Raw(*G, B);
					for (int32 V = V0; V < K.P.Num(); ++V) { K.P[V] = V3(B.Mid.X, B.Mid.Y, 0.05f) + (K.P[V] - V3(B.Mid.X, B.Mid.Y, 0)) * 0.55f; }
					continue;
				}
				if (B.N == 24) { K.Box(B.Mid, B.Ax, B.Half, 0.18f); }
				else if (Kd == TEXT("dark") && B.Mid.Z > 185 && B.Mid.Z < 235 && B.N != 130)
				{
					// what looked like pills: a boot bag, and a kit bag behind it
					V3 D = B.N == 1716 ? V3(1, 0, 0) : B.Long;
					if (B.N == 1716) { int32 Lg = -1; for (int32 A = 0; A < 3; ++A) { if (FMath::Abs(B.Ax[A].Z) < 0.5f && (Lg < 0 || B.Half[A] > B.Half[Lg])) { Lg = A; } } D = B.Ax[Lg]; if (Room4(B.Mid, B.Half[Lg])) Side.Bag(B.Mid - V3(0, 0, 0.6f), V3(D.X, D.Y, 0).GetSafeNormal(), B.Half[Lg], 12.5f, 8.2f, 4.2f, &Web); }
					else
					{
						const V3 Dn = V3(D.X, D.Y, 0).GetSafeNormal();
						float By = 0;
						for (const V3& Q : Folded) { const V3 E(B.Mid.X - Q.X, B.Mid.Y - Q.Y, 0); const float Al = E | Dn; if (E.Size() < 90 && FMath::Abs(Al) < B.Len * 0.84f + 20) { By = FMath::Sign(Al) * FMath::Min(B.Len * 0.84f + 20 - FMath::Abs(Al), 9.f); } }
						Side.Bag(V3(B.Mid.X, B.Mid.Y, 195.5f + 10.6f) + Dn * By, Dn, B.Len * 0.84f, 12.2f, 11.6f, 2.9f, &Web);
					}
				}
				else { K.Raw(*G, B); }
			}
		}
		if (bPlain) { Wk.Dk = Pack(G->P, G->N, G->U, G->I); }
		else if (K.I.Num()) { Wk.Dk = Pack(K.P, K.N, K.U, K.I, &K.E); }
		if (Side.I.Num()) { Wk.Dside = Pack(Side.P, Side.N, Side.U, Side.I, &Side.E); }
		if (Web.I.Num()) { Wk.Dweb = Pack(Web.P, Web.N, Web.U, Web.I, &Web.E); }
	}, EParallelForFlags::Unbalanced);
	*Took = FPlatformTime::Seconds() - Ts;
	});

	RoomClub = Club;
	RoomQueue.Add([this]() { RoomLights(); });
	for (int32 K = 0; K < RoomWho.Num(); ++K) { RoomQueue.Add([this, K]() { RoomPerson(K); }); }
	RoomShapesAt = RoomQueue.Num();

	const TSharedRef<int32> Boots = MakeShared<int32>(0);
	const TSharedRef<FMk> Wall = MakeShared<FMk>();
	for (int32 Ix = 0; Ix < RoomMeshes.Num(); ++Ix) { RoomQueue.Add([this, Ix, W = Work[Ix], Boots, Wall, Hx, Hz, Top]()
	{
		const FVFRoomMesh& M = RoomMeshes[Ix];
		const FVFRoomGeo* G = RoomGeos.Find(M.Geo);
		const FVFRoomMat Mt = RoomMats.FindRef(M.Mat);
		const FString& Kd = Mt.Kind;
		if (!G) { return; }
		if (Kd == TEXT("slat"))
		{
			// battens of wood in front of a dark felt. The wall's own frame: x along, y out of it
			const FVector At = M.X.GetLocation();
			const bool bSide = FMath::Abs(At.X) > FMath::Abs(At.Y);
			const V3 Al = bSide ? V3(0, 1, 0) : V3(1, 0, 0), Out = bSide ? V3(At.X > 0 ? -1 : 1, 0, 0) : V3(0, At.Y > 0 ? -1 : 1, 0);
			const float Half = bSide ? Hz : Hx, Step = 8.6f;
			const V3 Ax[3] = {Al, Out, V3(0, 0, 1)};
			const int32 N = FMath::FloorToInt(Half * 2 / Step);
			for (int32 K = 0; K <= N; ++K)
			{
				const float A = -Half + (K + 0.5f) * Half * 2 / (N + 1);
				if (At.Y > 0 && !bSide && A > 262 && A < 378) { continue; } // the door
				Wall->Box(V3(At.X, At.Y, 0) + Al * A + Out * 1.05f + V3(0, 0, Top / 2), Ax, V3(2.35f, 1.0f, Top / 2), 0.28f, 1, 1, 0, -1, -Out);
			}
			RoomMesh(Build(G->P, G->N, G->U, G->I, nullptr), RoomMat(TEXT("M_RoomPaint"), FLinearColor(0.016f, 0.014f, 0.013f)), M.X, true);
			return;
		}
		if (Kd == TEXT("shirt"))
		{
			if (UStaticMesh* S = Asset<UStaticMesh>(TEXT("SM_Shirt")))
			{
				UStaticMeshComponent* C = RoomMesh(S, nullptr, M.X, true);
				C->SetForcedLodModel(1);
				C->ComponentTags.Add(FName(TEXT("shirt"), M.Who + 1));
				FMk H; // the hanger: a bent piece of wood and its hook
				TArray<V3> L, Hk;
				for (int32 K = 0; K <= 16; ++K) { const float T = K / 8.f - 1; L.Add(V3(T * 20.5f, 0, 27.2f - 4.6f * FMath::Pow(FMath::Abs(T), 1.6f))); }
				for (int32 K = 0; K <= 5; ++K) { Hk.Add(V3(0, 0, 27 + K * 3.1f)); }
				for (int32 K = 1; K <= 10; ++K) { const float A = PI * K / 10 * 1.15f; Hk.Add(V3(0, -2.2f + 2.2f * FMath::Cos(A), 42.5f + 2.6f * FMath::Sin(A))); }
				H.Tube(L, 0.95f, 10);
				RoomMesh(Build(H.P, H.N, H.U, H.I, nullptr, &H.E), RoomMat(TEXT("M_RoomWood"), FLinearColor(1.5f, 1.35f, 1.1f)), M.X, true);
				FMk Hw;
				Hw.Tube(Hk, 0.17f, 6);
				RoomMesh(Build(Hw.P, Hw.N, Hw.U, Hw.I, nullptr, &Hw.E), RoomMat(TEXT("M_RoomMetal"), FLinearColor(0.6f, 0.62f, 0.65f)), M.X, false);
			}
			return;
		}
		if (Kd == TEXT("ball"))
		{
			for (const FPiece& B : W->Bs)
			{
				const float R = FMath::Max3(B.Half.X, B.Half.Y, B.Half.Z);
				UMaterialInterface* Bm = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/VF/Stadium/M_Ball.M_Ball"), nullptr, LOAD_NoWarn | LOAD_Quiet);
				RoomMesh(BallMesh(R), Bm, FTransform(FRotator(B.Mid.X * 7, B.Mid.Y * 11, 20), FVector(B.Mid)), true);
			}
			return;
		}
		if (Kd == TEXT("boot"))
		{
			UStaticMesh* S = Asset<UStaticMesh>(TEXT("SM_Boot"));
			for (const FPiece& B : W->Bs)
			{
				if (!S) { break; }
				V3 D(B.Long.X, B.Long.Y, 0);
				D = D.GetSafeNormal();
				if ((D | V3(-B.Mid.X / Hx, -B.Mid.Y / Hz, 0)) < 0) { D = -D; }
				const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)) - 90;
				UMaterialInstanceDynamic* K = RoomMat(TEXT("Players/M_Kit"), FLinearColor::White);
				static const TCHAR* Shade[6] = {TEXT("16181d"), TEXT("e8452c"), TEXT("dfe3e6"), TEXT("c8ea1c"), TEXT("2f7fe0"), TEXT("16181d")};
				if (K) { K->SetVectorParameterValue(TEXT("Boot"), FLinearColor(FColor::FromHex(Shade[(*Boots / 2) % 6]))); }
				RoomMesh(S, K, FTransform(FRotator(0, Yaw, 0), FVector(B.Mid.X, B.Mid.Y, 0), FVector(*Boots % 2 ? -1 : 1, 1, 1)), true)->ComponentTags.Add(FName(TEXT("boot"), *Boots / 2 + 1));
				++*Boots;
			}
			return;
		}

		FMk& K = W->K;
		const TCHAR* Name = W->Name;
		const FLinearColor C = W->C;
		const bool bCast = W->bCast, bPlain = W->bPlain;
		RoomBags.Append(W->Bags);
		RoomSpots.Append(W->Shade);
		UMaterialInstanceDynamic* Mi = RoomMat(Name, C, Mt.Map);
		UStaticMesh* Ms = bPlain || K.I.Num() ? BuildFrom(MoveTemp(W->Dk), nullptr) : nullptr;
		if (Ms)
		{
			UStaticMeshComponent* Cp = RoomMesh(Ms, Mi, M.X, bCast);
			if (Kd == TEXT("sign") || Kd == TEXT("bottle")) { Cp->SetTranslucentSortPriority(5); }
		}
		for (FMk* Q : {&W->Side, &W->Web})
		{
			if (!Q->I.Num()) { continue; }
			const bool bSide = Q == &W->Side, bRed = Kd == TEXT("leather");
			UMaterialInstanceDynamic* Bm = RoomMat(bSide ? TEXT("M_RoomBag") : TEXT("M_RoomWeb"), bSide ? bRed ? FLinearColor(Mt.C * 0.75f) : FLinearColor(0.040f, 0.041f, 0.045f) : bRed ? FLinearColor(0.35f, 0.35f, 0.35f) : FLinearColor(0.030f, 0.030f, 0.032f));
			if (Bm && bSide) { Bm->SetVectorParameterValue(TEXT("Side"), bRed ? FLinearColor(0.05f, 0.05f, 0.055f) : RoomClub * 0.8f); }
			RoomMesh(BuildFrom(MoveTemp(bSide ? W->Dside : W->Dweb), nullptr), Bm, M.X, true);
		}
	}); }
	RoomQueue.Add([this, Wall, Hx, Hz, Top]()
	{
	const V3 One[3] = {V3(1, 0, 0), V3(0, 1, 0), V3(0, 0, 1)};
	const FTransform Here = FTransform::Identity;
	FMk Ceiling;
	if (Wall->I.Num()) { RoomMesh(Build(Wall->P, Wall->N, Wall->U, Wall->I, nullptr, &Wall->E), RoomMat(TEXT("M_RoomWood"), FLinearColor(0.46f, 0.43f, 0.41f)), Here, false); }
	// a skirting board and a cove around the ceiling
	for (int32 S = 0; S < 4; ++S)
	{
		const bool bSide = S > 1;
		const float Sg = S % 2 ? 1 : -1;
		const V3 At = bSide ? V3(Sg * (Hx - 1.6f), 0, 0) : V3(0, Sg * (Hz - 1.6f), 0), H = bSide ? V3(1.6f, Hz, 5) : V3(Hx, 1.6f, 5);
		Ceiling.Box(At + V3(0, 0, Top - 5), One, H, 0.3f);
		if (S != 1) { Ceiling.Box(At + V3(0, 0, 5), One, H, 0.3f); }
	}
	RoomMesh(Build(Ceiling.P, Ceiling.N, Ceiling.U, Ceiling.I, nullptr, &Ceiling.E), RoomMat(TEXT("M_RoomPaint"), FLinearColor(0.030f, 0.028f, 0.027f)), Here, false);
	});

	RoomQueue.Add([this]() { RoomSpotsMake(); RoomDress(); });
	const int32 Steps = RoomQueue.Num();
	RoomQueue.Add([this, T0, Took, Steps]()
	{
		RoomGeos.Empty(); RoomMeshes.Empty(); RoomShirts.Empty();
		bRoom = true;
		RoomShow(true);
		RoomWait = 4;
		RoomSeen = 0;
		UE_LOG(LogVFRoom, Log, TEXT("dressing room: %d parts, %d people (%d of them new), shapes %.2f s, all of it %.2f s in %d frames, longest step %.0f ms, %.2f s since its first word"), RoomParts.Num(), RoomChars.Num(), RoomNew, *Took, FPlatformTime::Seconds() - T0, RoomFramesUsed, RoomLongest * 1000, FPlatformTime::Seconds() - RoomT0);
	});
	RoomNew = RoomFramesUsed = 0;
	RoomLongest = 0;
	RoomAtStep = 0;
}

/** A little of the room in every picture: the match behind it never stands still for long. */
void AVFDirector::RoomStep()
{
	const double T0 = FPlatformTime::Seconds();
	++RoomFramesUsed;
	while (RoomAtStep < RoomQueue.Num())
	{
		if (RoomAtStep == RoomShapesAt && !RoomShapes.IsReady()) { break; }
		const double T1 = FPlatformTime::Seconds();
		const TFunction<void()> F = MoveTemp(RoomQueue[RoomAtStep++]);
		F();
		const double Took = FPlatformTime::Seconds() - T1;
		if (Took > 0.04) { UE_LOG(LogVFRoom, Log, TEXT("step %d of %d took %.0f ms"), RoomAtStep, RoomQueue.Num(), Took * 1000); }
		RoomLongest = FMath::Max(RoomLongest, Took);
		if (FPlatformTime::Seconds() - T0 > 0.035) { break; }
	}
	if (RoomAtStep >= RoomQueue.Num()) { RoomQueue.Empty(); }
}

/** Soft dark spots where things touch what they stand on. */
void AVFDirector::RoomSpotsMake()
{
	UInstancedStaticMeshComponent* S = Add<UInstancedStaticMeshComponent>();
	const TArray<V3> P = {V3(-50, -50, 0), V3(50, -50, 0), V3(50, 50, 0), V3(-50, 50, 0)}, N = {V3(0, 0, 1), V3(0, 0, 1), V3(0, 0, 1), V3(0, 0, 1)};
	S->SetStaticMesh(Build(P, N, {V2(0, 0), V2(1, 0), V2(1, 1), V2(0, 1)}, {0, 2, 1, 0, 3, 2}, nullptr));
	S->SetMaterial(0, Asset<UMaterialInterface>(TEXT("M_RoomShade")));
	S->SetMobility(EComponentMobility::Movable);
	S->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	S->SetCastShadow(false);
	S->SetNumCustomDataFloats(1);
	S->SetTranslucentSortPriority(-5);
	S->SetVisibility(false);
	S->RegisterComponent();
	for (const FVector& Q : RoomSpots) { const int32 I = S->AddInstance(FTransform(FQuat::Identity, FVector(Q.X, Q.Y, 0.25) + RoomAt(), FVector(Q.Z / 50)), true); S->SetCustomDataValue(I, 0, 0.75f); }
	RoomShadeAt = RoomSpots.Num();
	RoomSpots.Empty();
	RoomShade = S;
	RoomParts.Add(S);
}


void AVFDirector::RoomLights()
{
	const auto Rect = [this](const FVector& At, const FVector& To, float W, float H, float Cd, const FLinearColor& C, float Reach, bool bShadow)
	{
		URectLightComponent* L = Add<URectLightComponent>();
		L->SetMobility(EComponentMobility::Movable);
		L->SetWorldLocationAndRotation(At + RoomAt(), To.Rotation());
		L->SetSourceWidth(W); L->SetSourceHeight(H);
		L->SetBarnDoorLength(0); L->SetBarnDoorAngle(88);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(Cd);
		L->SetLightColor(C);
		L->SetAttenuationRadius(Reach);
		L->SetCastShadows(bShadow);
		L->SetShadowBias(0.25f);
		L->ContactShadowLength = bShadow ? 0.05f : 0;
		L->SetVisibility(false);
		L->RegisterComponent();
		RoomParts.Add(L);
		return L;
	};
	const FLinearColor Warm(1.f, 0.90f, 0.78f), White(1.f, 0.97f, 0.93f);
	const FVector Down(0, 0, -1);
	// the three panels lead and throw the shadows
	for (const float X : {-160.f, 0.f, 160.f}) { Rect(FVector(X, -20, 299), Down, 50, 95, 9.6f, White, 1100, true); }
	// the oval ring around them, as eight soft lamps of its own size
	for (int32 K = 0; K < 8; ++K)
	{
		const float A = PI / 4 * (K + 0.5f);
		Rect(FVector(350 * FMath::Cos(A), -20 + 175 * FMath::Sin(A), 298), Down, 60, 60, 3.4f, Warm, 750, false);
	}
	// every locker: the strip under its shelf and the lit panel behind the shirt
	const TArray<TSharedPtr<FJsonValue>>* Seats;
	if (RoomInfo->TryGetArrayField(TEXT("seats"), Seats))
	{
		for (const TSharedPtr<FJsonValue>& V : *Seats)
		{
			const TArray<TSharedPtr<FJsonValue>>& S = V->AsArray();
			if (S.Num() < 3) { continue; }
			const double Yaw = S[2]->AsNumber();
			const FVector At = Pt(S[0]->AsNumber(), 0, S[1]->AsNumber()), Out = Pt(FMath::Sin(Yaw), 0, FMath::Cos(Yaw)).GetSafeNormal();
			Rect(At + Out * 44 + FVector(0, 0, 187), (Down - Out * 0.75).GetSafeNormal(), 112, 4, 0.55f, Warm, 190, false);
		}
	}
	// what comes back from the wood, the red seats and the floor: wide, warm, from the height of the eyes. No shadows and next to no shine
	const FLinearColor Wood(1.f, 0.83f, 0.68f);
	// All of them stand at the walls and on the floor: a flat lamp only shines ahead, and whoever stands across it is cut in two by a hard line
	const auto Soft = [&](const FVector& At, const FVector& To, float W, float H, float Cd) { URectLightComponent* L = Rect(At, To.GetSafeNormal(), W, H, Cd, Wood, 1700, false); L->SetSpecularScale(0.12f); };
	Soft(FVector(0, 425, 165), FVector(0, -1, -0.04), 1000, 200, 21.f);		// to the long row of lockers
	Soft(FVector(-625, 0, 165), FVector(1, 0, -0.04), 700, 200, 12.f);
	Soft(FVector(625, 0, 165), FVector(-1, 0, -0.04), 700, 200, 12.f);
	Soft(FVector(0, -430, 165), FVector(0, 1, -0.04), 1000, 200, 15.f);		// to the board and whoever stands in front of the players
	Soft(FVector(0, 0, 1), FVector(0, 0, 1), 1000, 640, 6.f);				// up from the floor to the ceiling
	USkyLightComponent* S = Add<USkyLightComponent>();
	S->SetMobility(EComponentMobility::Movable);
	S->SourceType = ESkyLightSourceType::SLS_SpecifiedCubemap;
	S->Cubemap = LoadObject<UTextureCube>(nullptr, TEXT("/Game/VF/Room/T_RoomSky.T_RoomSky"));
	S->bLowerHemisphereIsBlack = false;
	S->SetIntensity(0.36f);
	S->SetLightColor(FLinearColor(1.f, 0.91f, 0.83f));
	S->SetVisibility(false);
	S->RegisterComponent();
	RoomParts.Add(S);

	UPostProcessComponent* Pp = Add<UPostProcessComponent>();
	Pp->bUnbound = true;
	Pp->Priority = 10;
	FPostProcessSettings& P = Pp->Settings;
	P.bOverride_AutoExposureMethod = true; P.AutoExposureMethod = AEM_Manual;
	P.bOverride_AutoExposureApplyPhysicalCameraExposure = true; P.AutoExposureApplyPhysicalCameraExposure = false;
	P.bOverride_AutoExposureBias = true; P.AutoExposureBias = 0.55f;
	P.bOverride_BloomIntensity = true; P.BloomIntensity = 0.45f;
	P.bOverride_VignetteIntensity = true; P.VignetteIntensity = 0.3f;
	P.bOverride_MotionBlurAmount = true; P.MotionBlurAmount = 0;
	P.bOverride_AmbientOcclusionIntensity = true; P.AmbientOcclusionIntensity = 1;
	P.bOverride_AmbientOcclusionPower = true; P.AmbientOcclusionPower = 1.6f;
	P.bOverride_AmbientOcclusionRadius = true; P.AmbientOcclusionRadius = 90;
	P.bOverride_ColorContrast = true; P.ColorContrast = FVector4(1, 1, 1, 1.05);
	P.bOverride_DynamicGlobalIlluminationMethod = true; P.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::None;
	P.bOverride_ReflectionMethod = true; P.ReflectionMethod = EReflectionMethod::ScreenSpace;
	Pp->RegisterComponent();
	RoomParts.Add(Pp);
}

/** Called when a match stands: everything the room will want, one file after another and in the background, once the match has settled. */
void AVFDirector::RoomPreload()
{
	if (RoomKeep.Num() || RoomFetch.Num()) { return; }
	for (const TCHAR* N : {TEXT("Room/M_RoomWood"), TEXT("Room/M_RoomPaint"), TEXT("Room/M_RoomLeather"), TEXT("Room/M_RoomMetal"), TEXT("Room/M_RoomPlastic"), TEXT("Room/M_RoomTowel"), TEXT("Room/M_RoomBag"), TEXT("Room/M_RoomWeb"), TEXT("Room/M_RoomFloor"), TEXT("Room/M_RoomGlow"), TEXT("Room/M_RoomScreen"), TEXT("Room/M_RoomSign"), TEXT("Room/M_RoomLit"), TEXT("Room/M_RoomBottle"), TEXT("Room/M_RoomShade"), TEXT("Room/SM_Shirt"), TEXT("Room/SM_Boot"), TEXT("Players/SKM_Body_U"), TEXT("Players/SKM_Body_T"), TEXT("Players/M_Staff"), TEXT("Stadium/M_Ball"), TEXT("Players/SKM_Body_S"), TEXT("Players/SKM_Body_L"), TEXT("Players/SKM_Body_K")}) { RoomFetch.Add(N); }
	// the substitutes: their heads may not have been on the pitch
	for (const TCHAR C : FString(TEXT("PABCDEFGHIJK")))
	{
		if (!C) { continue; }
		RoomFetch.Add(FString::Printf(TEXT("Players/SKM_Head_%c"), C));
		if (C != TEXT('D') && C != TEXT('F')) { for (const TCHAR* T : {TEXT("BC"), TEXT("N"), TEXT("S")}) { RoomFetch.Add(FString::Printf(TEXT("Players/T_Head_%c_%s"), C, T)); } }
	}
	for (const TCHAR* H : {TEXT("S_Clean"), TEXT("S_Casual"), TEXT("S_SweptUp"), TEXT("S_SideSweptFringe"), TEXT("S_Messy"), TEXT("S_SlickBack"), TEXT("S_PulledBack"), TEXT("S_CurlyFade"), TEXT("S_AfroFade"), TEXT("S_Coil"), TEXT("L_AfroCurly"), TEXT("S_Cornrows"), TEXT("M_TwistedBraids")}) { RoomFetch.Add(FString(TEXT("Players/MI_Hair_")) + H + TEXT("_Cards")); RoomFetch.Add(FString(TEXT("Players/MI_Hair_")) + H + TEXT("_Helmet")); }
	RoomFetchT = FPlatformTime::Seconds() + 4;
}

void AVFDirector::RoomFetchNext()
{
	if (!RoomFetch.Num() || FPlatformTime::Seconds() < RoomFetchT) { return; }
	RoomFetchT = FPlatformTime::Seconds() + 0.2;
	const FString N = RoomFetch[0];
	RoomFetch.RemoveAt(0);
	RoomRead(N);
}

void AVFDirector::RoomRead(const FString& N)
{
	const TWeakObjectPtr<AVFDirector> Me(this);
	LoadPackageAsync(TEXT("/Game/VF/") + N, FLoadPackageAsyncDelegate::CreateLambda([Me, N](const FName&, UPackage* Pk, EAsyncLoadingResult::Type)
	{
		if (AVFDirector* D = Me.Get()) { if (UObject* O = Pk ? FindObject<UObject>(Pk, *FPaths::GetCleanFilename(N)) : nullptr) { D->RoomKeep.AddUnique(O); } }
	}));
}

void AVFDirector::RoomTidy()
{
	TArray<FVector> Feet;
	for (const TPair<uint32, FVFChar>& P : RoomChars)
	{
		for (const TCHAR* B : {TEXT("foot_l"), TEXT("ball_l"), TEXT("foot_r"), TEXT("ball_r")}) { if (P.Value.Lead) { Feet.Add(P.Value.Lead->GetSocketLocation(B)); } }
	}
	TMap<int32, TArray<USceneComponent*>> Pairs;
	for (USceneComponent* S : RoomParts) { for (const FName& T : S->ComponentTags) { if (T.GetPlainNameString() == TEXT("boot")) { Pairs.FindOrAdd(T.GetNumber()).Add(S); } } }
	int32 Moved = 0;
	for (const TPair<int32, TArray<USceneComponent*>>& Pair : Pairs)
	{
		const auto Free = [&](const FVector2D& By)
		{
			for (const USceneComponent* S : Pair.Value)
			{
				const FVector2D At = FVector2D(S->GetComponentLocation()) + By;
				if (FMath::Abs(At.X - RoomAt().X) > 560 || FMath::Abs(At.Y - RoomAt().Y) > 370) { return false; }
				for (const FVector& F : Feet) { if (FVector2D::Distance(FVector2D(F), At) < 21) { return false; } }
				for (const FVector& F : RoomBags) { if (By.Size() > 1 && FVector2D::Distance(FVector2D(F), At) < 32) { return false; } }
			}
			return true;
		};
		if (Free(FVector2D::ZeroVector)) { continue; }
		bool bDone = false;
		for (int32 R = 1; R < 9 && !bDone; ++R)
		{
			for (int32 A = 0; A < 8 && !bDone; ++A)
			{
				const FVector2D By = FVector2D(FMath::Cos(A * PI / 4), FMath::Sin(A * PI / 4)) * (R * 10);
				if (!Free(By)) { continue; }
				for (USceneComponent* S : Pair.Value) { S->AddWorldOffset(FVector(By, 0)); }
				bDone = true; ++Moved;
			}
		}
	}
	UE_LOG(LogVFRoom, Log, TEXT("%d of %d loose pairs of boots moved out of the way"), Moved, Pairs.Num());
}

void AVFDirector::RoomPerson(int32 Ix)
{
	TSet<uint32>& Taken = RoomTaken;
	TArray<uint32>& Order = RoomOrder;
	if (Ix == 0) { Taken.Empty(); Order.Empty(); }
	{
		const TSharedPtr<FJsonObject> J = RoomWho[Ix];
		const uint32 Id = static_cast<uint32>(VFRoom::Num(*J, TEXT("id")));
		const FString Part = Str(*J, TEXT("role"));
		const TSharedPtr<FJsonObject>* Who;
		if (Part == TEXT("player")) { Order.Add(Id); }
		if (!J->TryGetObjectField(TEXT("who"), Who)) { return; }
		const int32 Nr = static_cast<int32>(VFRoom::Num(**Who, TEXT("id"), -2));
		// somebody who was on the pitch a moment ago walks in as he is
		FVFChar C;
		for (const TPair<uint32, FVFChar>& P : Chars)
		{
			if (P.Value.bNew && P.Value.New.WhoId == Nr && !Taken.Contains(P.Key)) { C = P.Value; Taken.Add(P.Key); break; }
		}
		if (!C.bNew)
		{
			if (!C.New.Build(this, RootComponent, **Who, Part == TEXT("coach") ? 2 : Part == TEXT("staff") ? 1 : 0)) { return; }
			++RoomNew;
			C.New.Lead->SetVisibility(false, true);
			C.bNew = true;
			C.Lead = C.New.Lead; C.Parts = C.New.Parts; C.HeadParts = C.New.HeadParts;
			C.bFirstPerson = true; // here it only marks: built for the room, goes with it
		}
		else { C.bFirstPerson = false; }
		{
			if (Part == TEXT("player") && !C.New.Mark)
			{
				// his name and number, cut from the picture of the shirt that hangs in his locker
				for (const FVFRoomMesh& M : RoomMeshes)
				{
					if (M.Who != Order.Num() - 1) { continue; }
					if (const TArray<FColor>* S = RoomShirts.Find(RoomMats.FindRef(M.Mat).Map))
					{
						TArray<FColor> Crop;
						Crop.SetNumUninitialized(FVFAthlete::CropW * FVFAthlete::CropH);
						// there the name stands around (256,118) and the number around (256,229); on the shirt's own picture around (187,112) and (187,232)
						for (int32 Y = 0; Y < FVFAthlete::CropH; ++Y)
						{
							for (int32 X = 0; X < FVFAthlete::CropW; ++X)
							{
								const int32 Sx = FMath::Clamp(256 + (X + 87 - 187), 0, 511), Sy = FMath::Clamp(FMath::RoundToInt(118 + (Y + 88 - 112) * 0.925f), 0, 543);
								Crop[Y * FVFAthlete::CropW + X] = (*S)[Sy * 512 + Sx];
							}
						}
						C.New.SetMark(Crop);
					}
					break;
				}
			}
		}
		RoomChars.Add(Id, C);
	}
}

void AVFDirector::RoomDress()
{
	const TArray<uint32>& Order = RoomOrder;
	// the shirts on the hangers are the ones their owners wear
	for (USceneComponent* S : RoomParts)
	{
		for (const FName& T : S->ComponentTags)
		{
			if (T.GetPlainNameString() != TEXT("shirt")) { continue; }
			const int32 I = T.GetNumber() - 1;
			const FVFChar* C = Order.IsValidIndex(I) ? RoomChars.Find(Order[I]) : nullptr;
			if (!C || !C->New.Kit) { continue; }
			UMaterialInstanceDynamic* K = UMaterialInstanceDynamic::Create(C->New.Kit->Parent, this);
			K->CopyParameterOverrides(C->New.Kit);
			K->SetVectorParameterValue(TEXT("PoseA"), FLinearColor(0, 0, 0, Rnd(I * 17 + 5)));
			K->SetVectorParameterValue(TEXT("PoseB"), FLinearColor(0, 0, 0.1f, 0.1f));
			Cast<UStaticMeshComponent>(S)->SetMaterial(0, K);
		}
	}
}

// ---- in and out

void AVFDirector::RoomShow(bool bOn)
{
	if (bOn)
	{
		Rested.Empty();
		TArray<USceneComponent*> All;
		GetComponents<USceneComponent>(All);
		for (USceneComponent* C : All)
		{
			if (C == RootComponent || C == Camera || RoomParts.Contains(C) || !C->GetVisibleFlag()) { continue; }
			if (C->IsA<UPrimitiveComponent>() || C->IsA<ULightComponentBase>() || !C->IsA<UPostProcessComponent>()) { C->SetVisibility(false); Rested.Add(C); }
		}
		if (Post) { Post->bEnabled = false; }
		for (USceneComponent* C : RoomParts) { C->SetVisibility(true); }
		for (TPair<uint32, FVFChar>& P : RoomChars) { P.Value.Lead->SetVisibility(true, true); P.Value.New.SetLod(0); }
		World(TEXT("Wet"), 0);
		return;
	}
	for (TPair<uint32, FVFChar>& P : RoomChars)
	{
		if (P.Value.Lead) { P.Value.Lead->SetVisibility(false, true); }
		for (UMaterialInstanceDynamic* M : P.Value.New.FaceMats) { M->SetVectorParameterValue(TEXT("Face"), FLinearColor(0, 0, 0, 0)); }
	}
	for (USceneComponent* C : Rested) { if (IsValid(C)) { C->SetVisibility(true); } }
	Rested.Empty();
	// the sky's light takes several frames to look at the sky again and is far too strong until then: the pitch went white for 0.2 s
	if (Sky) { if (SkyWake < 0) { SkyFull = Sky->Intensity; } SkyWake = 0; Sky->SetIntensity(0); }
	if (Post) { Post->bEnabled = true; }
	World(TEXT("Wet"), bRain);
}

void AVFDirector::RoomClear()
{
	if (RoomShapes.IsValid()) { RoomShapes.Wait(); RoomShapes.Reset(); }
	if (bRoom) { RoomShow(false); }
	for (TPair<uint32, FVFChar>& P : RoomChars)
	{
		if (!P.Value.bFirstPerson) { continue; }
		for (USkinnedMeshComponent* S : P.Value.Parts) { S->DestroyComponent(); }
		if (P.Value.Lead) { P.Value.Lead->DestroyComponent(); }
	}
	for (USceneComponent* C : RoomParts) { if (IsValid(C)) { C->DestroyComponent(); } }
	for (auto It = Texs.CreateIterator(); It; ++It) { if (RoomId(It.Key())) { It.RemoveCurrent(); } }
	RoomParts.Empty(); RoomChars.Empty(); RoomWho.Empty(); RoomGeos.Empty(); RoomMats.Empty(); RoomMeshes.Empty(); RoomShirts.Empty(); RoomFrames.Empty();
	RoomInfo.Reset();
	bRoom = bRoomIn = bRoomClock = false;
	RoomBags.Empty(); RoomSpots.Empty(); RoomQueue.Empty(); RoomTaken.Empty(); RoomOrder.Empty();
	RoomAtStep = 0;
	RoomShade = nullptr;
	RoomWait = -1;
}

void AVFDirector::RoomTick()
{
	if (RoomFrames.Num())
	{
		const double Want = FPlatformTime::Seconds() * 1000.0 - RoomOffset - Lag;
		int32 I = 0;
		bool bCut = false;
		while (I + 1 < RoomFrames.Num() && RoomFrames[I + 1].T <= Want) { ++I; bCut |= RoomFrames[I].bCut; }
		const FVFRoomFrame& A = RoomFrames[I];
		const FVFRoomFrame& N = RoomFrames[FMath::Min(I + 1, RoomFrames.Num() - 1)];
		const FVFRoomFrame& B = N.bCut ? A : N; // nothing in between two cameras
		const float K = B.T > A.T ? FMath::Clamp(static_cast<float>((Want - A.T) / (B.T - A.T)), 0.f, 1.f) : 1.f;
		Camera->SetWorldLocationAndRotation(FMath::Lerp(A.Cam, B.Cam, K), FQuat::Slerp(A.Rot, B.Rot, K));
		const float V = FMath::DegreesToRadians(FMath::Lerp(A.Fov, B.Fov, K));
		Camera->SetFieldOfView(FMath::RadiansToDegrees(2 * FMath::Atan(FMath::Tan(V / 2) * B.Aspect)));
		if (bCut || A.bCut)
		{
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->PlayerCameraManager) { PC->PlayerCameraManager->SetGameCameraCutThisFrame(); }
			RoomFrames[I].bCut = false;
		}
		for (const FVFRoomPose& P : B.People)
		{
			FVFChar* C = RoomChars.Find(P.Id);
			if (!C) { continue; }
			const FVFRoomPose* From = A.People.FindByPredicate([&P](const FVFRoomPose& X) { return X.Id == P.Id; });
			if (!From || From->Q.Num() != P.Q.Num()) { From = &P; }
			TArray<FQuat, TInlineAllocator<44>> Q;
			TArray<FVector, TInlineAllocator<44>> L;
			for (int32 X = 0; X < P.Q.Num(); ++X) { Q.Add(FQuat::Slerp(From->Q[X], P.Q[X], K)); L.Add(FMath::Lerp(From->P[X], P.P[X], K)); }
			float F[5];
			for (int32 X = 0; X < 5; ++X) { F[X] = FMath::Lerp(From->Face[X], P.Face[X], K); }
			const float Yaw = From->Yaw + FMath::FindDeltaAngleRadians(From->Yaw, P.Yaw) * K;
			const FVector At = FMath::Lerp(From->Pos, P.Pos, K);
			C->Lead->SetWorldTransform(FTransform(Qt(0, FMath::Sin(Yaw / 2), 0, FMath::Cos(Yaw / 2)), At, FVector(P.Scale * FVFAthlete::Grow)));
			C->New.PoseRoom(Q.GetData(), L.GetData(), F);
			const double Tan = FMath::Tan(FMath::DegreesToRadians(Camera->FieldOfView / 2)) / 1.78;
			const double Px = 1080 * 180 / (2 * Tan * FMath::Max(50.0, FVector::Dist(Camera->GetComponentLocation(), At + FVector(0, 0, 100))));
			C->New.SetLod(Px > (Quality > 2 ? 620 : Quality > 1 ? 900 : 1400) ? 0 : Px > 330 ? 1 : 2);
		}
		if (I > 0) { RoomFrames.RemoveAt(0, I); }
		if (RoomSeen < 3 && ++RoomSeen == 3) { RoomTidy(); }
		if (RoomShade && RoomSeen == 3)
		{
			// under every foot and every seated person, softer as the foot lifts
			int32 I2 = RoomShadeAt;
			const auto Spot = [&](const FVector& At, float Yaw, float Lx, float Ly, float Dark)
			{
				const FTransform X(FRotator(0, Yaw, 0), At, FVector(Lx / 50, Ly / 50, 1));
				if (I2 >= RoomShade->GetInstanceCount()) { RoomShade->AddInstance(X, true); } else { RoomShade->UpdateInstanceTransform(I2, X, true, false, true); }
				RoomShade->SetCustomDataValue(I2++, 0, Dark);
			};
			const double Ground = RoomAt().Z;
			for (const TPair<uint32, FVFChar>& P : RoomChars)
			{
				if (!P.Value.Lead) { continue; }
				const auto At = [&](const TCHAR* B) { return P.Value.Lead->GetSocketLocation(B); };
				for (int32 S = 0; S < 2; ++S)
				{
					const FVector F = At(S ? TEXT("foot_l") : TEXT("foot_r")), T = At(S ? TEXT("ball_l") : TEXT("ball_r")), M = (F * 0.4 + T * 0.6);
					const float Up = FMath::Clamp((M.Z - Ground - 5) / 12, 0.0, 1.0);
					Spot(FVector(M.X, M.Y, Ground + 0.3), FMath::RadiansToDegrees(FMath::Atan2(T.Y - F.Y, T.X - F.X)), 23, 12.5f, 0.92f * (1 - Up));
				}
				const FVector Pv = At(TEXT("pelvis"));
				if (Pv.Z - Ground < 82) { Spot(FVector(Pv.X, Pv.Y, Ground + 52.6), 0, 33, 33, 0.85f); }
			}
			for (const USceneComponent* C : RoomParts) { if (C->ComponentTags.Num() && C->ComponentTags[0].GetPlainNameString() == TEXT("boot")) { const FVector Bl = C->GetComponentLocation(); Spot(FVector(Bl.X, Bl.Y, Ground + 0.28), C->GetComponentRotation().Yaw + 90, 21, 11, 0.85f); } }
			RoomShade->MarkRenderStateDirty();
		}
	}
	else if (RoomWait >= 0)
	{
		// nobody has said yet where to look from: the wide view, with everybody in it, so that all of it is made ready
		const FVector Eye = Pt(2.7, 1.78, 3.55) + RoomAt();
		Camera->SetWorldLocationAndRotation(Eye, (Pt(-0.9, 1.25, -1.6) + RoomAt() - Eye).Rotation());
		Camera->SetFieldOfView(79);
		int32 K = 0;
		for (TPair<uint32, FVFChar>& P : RoomChars) { P.Value.Lead->SetWorldLocation(Pt(-3.6 + 0.45 * K++, 0, -2.2) + RoomAt()); }
	}
	if (RoomWait > 0 && --RoomWait == 0)
	{
		RoomWait = -1;
		Link->Send(TEXT("{\"k\":\"ready\",\"room\":1}"));
		UE_LOG(LogVFRoom, Log, TEXT("dressing room stands"));
	}
}
