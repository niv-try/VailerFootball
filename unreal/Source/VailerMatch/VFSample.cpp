// Test only: puts MetaHuman samples on the pitch for review pictures and measurements. The match itself never calls this.
#include "CoreMinimal.h"
#if !UE_BUILD_SHIPPING
#include "Animation/AnimSequenceBase.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"

namespace
{
	const FName SampleTag(TEXT("VFSample"));
	FString KitPath, FeetPath, SkinPath;
	float Lift = 0;

	/** VF.SampleKit <outfit mesh> <socks and boots mesh> <height of the studs in cm> [body mesh without the covered skin]: used by the samples placed afterwards. */
	void SampleKit(const TArray<FString>& A, UWorld*)
	{
		KitPath = A.Num() > 0 ? A[0] : FString(); FeetPath = A.Num() > 1 ? A[1] : FString(); Lift = A.Num() > 2 ? FCString::Atof(*A[2]) : 0.f; SkinPath = A.Num() > 3 ? A[3] : FString();
	}

	/** VF.Sample <class path> X Y Yaw [animation|-] [seconds, below 0 plays] [copies] [spacing]. X and Y in cm. */
	void Sample(const TArray<FString>& A, UWorld* W)
	{
		if (!W || A.Num() < 4) { return; }
		UClass* C = LoadClass<AActor>(nullptr, *A[0]);
		if (!C) { UE_LOG(LogTemp, Error, TEXT("VFSample: no class %s"), *A[0]); return; }
		UAnimSequenceBase* An = A.Num() > 4 && A[4] != TEXT("-") ? LoadObject<UAnimSequenceBase>(nullptr, *A[4]) : nullptr;
		const float T = A.Num() > 5 ? FCString::Atof(*A[5]) : 0.f, Gap = A.Num() > 7 ? FCString::Atof(*A[7]) : 600.f;
		const int32 N = A.Num() > 6 ? FMath::Clamp(FCString::Atoi(*A[6]), 1, 40) : 1;
		const int32 Row = FMath::CeilToInt(FMath::Sqrt(static_cast<float>(N)));
		for (int32 I = 0; I < N; ++I)
		{
			const FVector At(FCString::Atof(*A[1]) + (I % Row) * Gap, FCString::Atof(*A[2]) + (I / Row) * Gap, Lift);
			FActorSpawnParameters P;
			P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AActor* X = W->SpawnActor<AActor>(C, At, FRotator(0, FCString::Atof(*A[3]) + (N > 1 ? I * 47.f : 0.f), 0), P);
			if (!X) { continue; }
			X->Tags.Add(SampleTag);
			TArray<USkeletalMeshComponent*> S;
			X->GetComponents(S);
			USkeletalMeshComponent* Body = nullptr;
			for (USkeletalMeshComponent* M : S) { if (M->GetFName() == TEXT("Body")) { Body = M; } }
			USkeletalMesh* Kit = KitPath.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *KitPath);
			USkeletalMesh* Feet = FeetPath.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *FeetPath);
			USkeletalMesh* Skin = SkinPath.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *SkinPath);
			if (const USkeletalMesh* Ref = Body && I == 0 ? Body->GetSkeletalMeshAsset() : nullptr)
			{
				for (USkeletalMesh* K : {Kit, Feet, Skin})
				{
					for (int32 L = 0; K && L < K->GetLODNum() && L < Ref->GetLODNum(); ++L) { K->GetLODInfo(L)->ScreenSize = Ref->GetLODInfo(L)->ScreenSize; }
				}
			}
			if (Skin && Body) { Body->SetSkeletalMesh(Skin); }
			if (Feet && Body)
			{
				USkeletalMeshComponent* F = NewObject<USkeletalMeshComponent>(X, TEXT("Feet"));
				F->SetupAttachment(Body);
				F->SetSkeletalMesh(Feet);
				F->SetLeaderPoseComponent(Body, true);
				F->RegisterComponent();
			}
			for (USkeletalMeshComponent* M : S)
			{
				if (Kit && M->GetName().StartsWith(TEXT("SkeletalMesh")))
				{
					M->EmptyOverrideMaterials();
					M->SetSkeletalMesh(Kit);
					M->SetLeaderPoseComponent(Body, true);
				}
				if (I == 0) { UE_LOG(LogTemp, Display, TEXT("VFSample: %s mesh %s lods %d"), *M->GetName(), *GetNameSafe(M->GetSkeletalMeshAsset()), M->GetNumLODs()); }
				if (An && M->GetFName() == TEXT("Body"))
				{
					M->PlayAnimation(An, true);
					if (T >= 0) { M->SetPosition(T, false); M->SetPlayRate(0); }
					else { M->SetPosition(FMath::Fmod(I * 0.37f, An->GetPlayLength()), false); }
				}
			}
		}
		UE_LOG(LogTemp, Display, TEXT("VFSample: placed %d"), N);
	}

	void SampleClear(const TArray<FString>&, UWorld* W)
	{
		if (!W) { return; }
		for (TActorIterator<AActor> It(W); It; ++It) { if (It->ActorHasTag(SampleTag)) { It->Destroy(); } }
	}

	FAutoConsoleCommandWithWorldAndArgs GSample(TEXT("VF.Sample"), TEXT("Test only"), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&Sample));
	FAutoConsoleCommandWithWorldAndArgs GSampleKit(TEXT("VF.SampleKit"), TEXT("Test only"), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SampleKit));
	FAutoConsoleCommandWithWorldAndArgs GSampleClear(TEXT("VF.SampleClear"), TEXT("Test only"), FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&SampleClear));
}
#endif
