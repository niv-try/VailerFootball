#pragma once
#include "CoreMinimal.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "VFAthlete.generated.h"

class AActor;
class FJsonObject;
class UPoseableMeshComponent;
class USkinnedMeshComponent;
class UMaterialInstanceDynamic;
class UTexture2D;
class USkeletalMesh;

/**
 * A body and everything that follows it share one box around the whole person, whatever the pose. The engine keeps the box of a follower without a
 * physics asset where its mesh was made: a head was dropped although the body stood in the picture.
 */
UCLASS()
class UVFLead : public UPoseableMeshComponent
{
	GENERATED_BODY()
public:
	static bool bShared; // off only to show what happened before
	static FBoxSphereBounds Around(const FTransform& T) { return FBoxSphereBounds(FBox(FVector(-170, -170, -40), FVector(170, 170, 260))).TransformBy(T); }
	virtual FBoxSphereBounds CalcBounds(const FTransform& T) const override { return bShared ? Around(T) : Super::CalcBounds(T); }
};

UCLASS()
class UVFPart : public USkeletalMeshComponent
{
	GENERATED_BODY()
public:
	virtual FBoxSphereBounds CalcBounds(const FTransform& T) const override { return UVFLead::bShared ? UVFLead::Around(T) : Super::CalcBounds(T); }
};

/** What the shared player skeleton looks like at rest; worked out once. */
struct FVFRig
{
	TArray<FTransform> Ref;      // component space
	TArray<int32> Parent;
	TArray<FName> Name;
	int32 Pelvis, Spine[5], Neck[2], Head;
	struct FSide
	{
		int32 Clav, Upper, Fore, Hand, UpperTw[2], ForeTw[2], Thigh, Calf, Foot, Ball, ThighTw[2], CalfTw[2];
		int32 Finger[5][3];
		FVector Palm, Hinge[5];
	} Side[2]; // 0 right, 1 left, in the order the game sends them
	bool Init(const USkeletalMesh* Mesh);
	int32 Find(const TCHAR* N) const { return Name.IndexOfByKey(FName(N)); }
};

/** One new player: the shared athletic body in its kit, a head, hair, and the pose carried over from the game's fifteen joints. */
USTRUCT()
struct FVFAthlete
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Lead;
	UPROPERTY() TArray<TObjectPtr<USkinnedMeshComponent>> Parts;
	UPROPERTY() TArray<TObjectPtr<USkinnedMeshComponent>> HeadParts;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Kit;
	UPROPERTY() TObjectPtr<UTexture2D> Mark;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> FaceMats;
	uint32 MapId = 0;
	int32 WhoId = -1;
	int32 Lod = -1;
	float Grip = 0.5f;
	float Own = 0; // a number of the player's own: two shirts never fold alike
	bool bKeeper = false;
	int32 Sits = -1; // how somebody on the bench sits; -1: as the game says
	FColor Shirt = FColor::Black, NumC = FColor::White;
	bool bPattern = false;

	/** False when the assets are not there: the caller then builds the old character. */
	/** The files of his own head and hair, below /Game/VF, to be read ahead of Build. */
	static TArray<FString> Files(const FJsonObject& Who);
	bool Build(AActor* Owner, USceneComponent* Root, const FJsonObject& Who, int32 Staff = 0); // Staff: 1 on the bench, 2 a coach
	/** The name and the number, cut from the shirt picture the game painted. */
	void SetMark(const TArray<FColor>& Crop);
	void SetLod(int32 Want);
	/** Q and P: the game's joints relative to their parents, already in Unreal's axes. */
	void Pose(const FQuat* Q, const FVector* P);
	/** The dressing room sends 44 joints with fingers, turned from the rest pose, in root space; Face: blink, angry, smile, sad, mouth open. */
	void PoseRoom(const FQuat* Q, const FVector* P, const float* Face);
	using FTurns = TMap<int32, FQuat, TInlineSetAllocator<128>>;
	void Commit(const FTurns& Turned, const FVector& PelvisAt);
	void Folds(const FQuat& Trunk, const FVector* Thigh, const FVector* Arm); // both: right, left, seen from the hips and the chest
	static const FVFRig& Rig(const USkeletalMesh* Mesh = nullptr);
	/** For looking at every head: -1 off, else the next one to hand out. */
	static int32 Parade;
	static constexpr double Grow = 1.03; // the game's legs are a little longer
	static constexpr int32 CropX = 87, CropY = 88, CropW = 200, CropH = 240;
};
