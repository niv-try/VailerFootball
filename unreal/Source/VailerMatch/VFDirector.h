#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Async/Future.h"
#include "VFAthlete.h"
#include "VFDirector.generated.h"

class FVFLink;
class FJsonObject;
class UCameraComponent;
class UDirectionalLightComponent;
class USpotLightComponent;
class USkyLightComponent;
class USkyAtmosphereComponent;
class UVolumetricCloudComponent;
class UExponentialHeightFogComponent;
class UPostProcessComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UInstancedStaticMeshComponent;
class UPoseableMeshComponent;
class USkinnedMeshComponent;
class UMaterialInstanceDynamic;
class UTexture2D;
class FStaticMeshRenderData;

/** One player, coach or referee: a posed leader mesh and the parts that follow it. */
USTRUCT()
struct FVFChar
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Lead;
	UPROPERTY() TArray<TObjectPtr<USkinnedMeshComponent>> Parts;
	UPROPERTY() TArray<TObjectPtr<USkinnedMeshComponent>> HeadParts;
	TArray<int32> Bones;
	bool bShown = false;
	bool bFirstPerson = false;
	/** The new players; the parts above are then filled from here. */
	UPROPERTY() FVFAthlete New;
	bool bNew = false;
};

struct FVFCharPose
{
	uint32 Flags = 0;
	FVector Pos = FVector::ZeroVector;
	float Yaw = 0;
	FVector Scale = FVector::OneVector;
	FQuat Q[15];
	FVector P[15];
};

struct FVFObjPose
{
	uint32 Id = 0;
	float Op = -1;
	FTransform X;
};

/** One picture as the game computed it. */
struct FVFFrame
{
	double T = 0;
	bool bCoach = false;
	FVector Cam = FVector::ZeroVector;
	FQuat Rot = FQuat::Identity;
	float Fov = 50, Aspect = 1.78f;
	float Crowd[7] = {};
	FVector4 Net[2];
	TMap<uint32, FVFCharPose> Chars;
	TArray<FVFObjPose> Objs;
};

/** Somebody in the stands, as the game placed them; C as the crowd's material takes it. */
struct FVFFan
{
	FTransform X;
	float C[5];
};

/** The plank in a dugout, in the colour of its club. */
struct FVFBench
{
	FVector At;
	FLinearColor Color;
};

/** Somebody in the dressing room, and one picture of it. */
struct FVFRoomPose
{
	uint32 Id = 0;
	FVector Pos = FVector::ZeroVector;
	float Yaw = 0, Scale = 1, Face[5] = {};
	TArray<FQuat> Q;
	TArray<FVector> P;
};
struct FVFRoomFrame
{
	double T = 0;
	bool bCut = false;
	FVector Cam = FVector::ZeroVector;
	FQuat Rot = FQuat::Identity;
	float Fov = 50, Aspect = 1.78f;
	TArray<FVFRoomPose> People;
};
/** What the room is made of, kept as it came until all of it is there. */
struct FVFRoomGeo { TArray<FVector3f> P, N; TArray<FVector2f> U; TArray<uint32> I; };
struct FVFRoomMat { FString Kind; FLinearColor C = FLinearColor::White; uint32 Map = 0; float Glow = 0; };
struct FVFRoomMesh { uint32 Id = 0, Geo = 0, Mat = 0; int32 Who = -1; FTransform X; };

/** Mirrors the match the game sends: builds the scene once, then plays back the frames. No match logic lives here. */
UCLASS()
class AVFDirector : public AActor
{
	GENERATED_BODY()
public:
	AVFDirector();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

private:
	void Message(const TArray<uint8>& M);
	void Json(const FJsonObject& J, const uint8* Data, int64 Num);
	void ReadFrame(const uint8* D, int64 Num);
	void Begin(const FJsonObject& J);
	void Clear();
	void SetQuality(int32 Q);
	void Geometry(const FJsonObject& J, const uint8* D, int64 Num);
	void Texture(const FJsonObject& J, const uint8* D, int64 Num);
	void Material(const FJsonObject& J);
	void Mesh(const FJsonObject& J, const uint8* D, int64 Num);
	void Character(const FJsonObject& J);
	void Remove(uint32 Id);
	void Window(const FJsonObject& J);
	void Apply(const FVFFrame& A, const FVFFrame& B, float K);
	void Pose(FVFChar& C, const FVFCharPose& A, const FVFCharPose& B, float K);
	void Grass(const FVector& Cam, bool bOn);
	UStaticMesh* GrassPatch(int32 Layer, int32 Blades, float Size, int32 Seed);
	/** The goal net from its few corners: its sides follow the curve of its back, and it is fine enough to give way to the ball. */
	UStaticMesh* NetMesh(const TArray<FVector3f>& Corners);
	UStaticMesh* RainMesh(int32 Drops, float Size, int32 Seed);
	void SetRain(bool bOn);
	/** Values every material can read: wet, rain, blades, night. */
	void World(const TCHAR* Name, float V);
	UStaticMesh* Build(const TArray<FVector3f>& P, const TArray<FVector3f>& N, const TArray<FVector2f>& U, const TArray<uint32>& I, UMaterialInterface* Mat, const TArray<FVector2f>* U1 = nullptr);
	UMaterialInstanceDynamic* Mid(uint32 Id);
	UTexture2D* Tex(uint32 Id);
	void Stats(float Dt);
	void Move(FVFFrame& F);	// the objects of one picture go to their places
	// test only: -VFClip=folder draws a recording picture by picture
	void ClipBegin();
	void ClipTick();
	FString ClipDir;
	float ClipBlur = 0.5f;	// share of the time between two pictures the shutter is open
	double ClipFrom = 0, ClipUntil = 0;
	int32 ClipNo = 0, ClipSeen = 0, ClipHold = 0;
	FVFFrame ClipWas, ClipNow;
	// the dressing room at half time, VFRoom.cpp
	bool RoomJson(const FString& K, const FJsonObject& J, const uint8* Data, int64 Num); // true when the message was the room's
	void RoomGeometry(const FJsonObject& J, const uint8* D, int64 Num);
	void ReadRoom(const uint8* D, int64 Num);
	void RoomBuild();
	void RoomLights();
	/** The slow half of making a mesh, for any thread: straight into the buffers the graphics card gets. */
	static TUniquePtr<FStaticMeshRenderData> Pack(const TArray<FVector3f>& P, const TArray<FVector3f>& N, const TArray<FVector2f>& U, const TArray<uint32>& I, const TArray<FVector2f>* U1 = nullptr);
	UStaticMesh* BuildFrom(TUniquePtr<FStaticMeshRenderData>&& D, UMaterialInterface* Mat);
	void RoomPerson(int32 Ix);
	void RoomDress();	// the shirts on the hangers
	void RoomStep();	// the next few pieces of a room that is being built
	void RoomSpotsMake();
	void RoomFetchNext();
	void RoomRead(const FString& N);	// one file of /Game/VF, in the background
	void RoomTick();
	void RoomPreload();	// the room's materials and meshes, fetched while the match runs
	void RoomTidy();	// loose boots that stand in somebody's foot move aside
	void RoomShow(bool bOn);
	void RoomClear();
	UStaticMeshComponent* RoomMesh(UStaticMesh* M, UMaterialInterface* Mat, const FTransform& X, bool bCast);
	UMaterialInstanceDynamic* RoomMat(const TCHAR* Name, const FLinearColor& C, uint32 Map = 0);
	static bool RoomId(uint32 Id) { return Id >= 1000000; }
	static FVector RoomAt() { return FVector(0, 0, -20000); } // far below the pitch: neither sees the other's lights
	bool bRoomIn = false, bRoom = false, bRoomClock = false;
	int32 RoomWait = -1; // pictures still to draw before the game is told that the room stands
	double RoomOffset = 0;
	TSharedPtr<FJsonObject> RoomInfo;
	TArray<TSharedPtr<FJsonObject>> RoomWho;
	TMap<uint32, FVFRoomGeo> RoomGeos;
	TMap<uint32, FVFRoomMat> RoomMats;
	TArray<FVFRoomMesh> RoomMeshes;
	TMap<uint32, TArray<FColor>> RoomShirts;
	TArray<FVFRoomFrame> RoomFrames;
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> RoomParts;
	UPROPERTY() TArray<TObjectPtr<UObject>> RoomKeep;
	TArray<FVector> RoomBags, RoomSpots;
	TArray<TFunction<void()>> RoomQueue;	// what is left to build
	TFuture<void> RoomShapes;	// the shapes of the room, worked out beside the match
	int32 RoomShapesAt = 0;		// the first step that needs them
	double RoomT0 = 0;			// when the first word of the room came
	int32 RoomAtStep = 0, RoomFramesUsed = 0, RoomNew = 0, RoomShadeAt = 0;
	double RoomLongest = 0, RoomFetchT = 0;
	FLinearColor RoomClub = FLinearColor::White;
	TSet<uint32> RoomTaken;
	TArray<uint32> RoomOrder;
	TArray<FString> RoomFetch;	// files still to be read for the room
	UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> RoomShade;
	int32 RoomSeen = 0; // pictures shown with the people in their places
	UPROPERTY() TArray<TObjectPtr<USceneComponent>> Rested;	// what the room hid of the match
	UPROPERTY() TMap<uint32, FVFChar> RoomChars;
	// the detailed stand, VFStand.cpp
	static bool StandOld(const TArray<FVector3f>& P);
	UStaticMeshComponent* StandMesh(UStaticMesh* M, UMaterialInterface* Mat, bool bCast);
	UMaterialInstanceDynamic* StandMat(const TCHAR* Name);
	bool StandBuild();
	UStaticMesh* BallMesh(float R);
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> StandParts;
	/** The stand with the match camera in it: the game may hide its own one in high cameras, then these go too. */
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> NearParts;
	TArray<FVFFan> Fans;
	TArray<FVFBench> Benches;
	TArray<FTransform> Flags;
	TSet<uint32> OldGeos;		// meshes that are nothing but the old stands
	TArray<uint32> OldObjs;		// and what shows them, with the old crowd
	uint32 NearObj = 0;
	FLinearColor BandColor = FLinearColor(0.6f, 0.01f, 0.015f);
	FTransform Board = FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector); // the scoreboard's frame; no size: there is none
	float SlideBy = 1;	// test only: how much of the boards' own movement the smoothing is told
	int32 NewStand = 3; // test only: 1 the detailed stands, 2 the new grass, 4 leaves their people out, 8 their seats
	TMap<uint32, TArray<FVector3f>> Corners;	// of the small meshes: the net is built again from them
	TMap<uint32, float> Scrolls; // materials whose picture wanders, in widths of the board per second
	float RoomsY = 9;
	void CheckHeads();
	float HeadEvery = 0, HeadT = 0;
	int32 HeadSeen = 0, HeadBad = 0, HeadRuns = 0;
	template <class T> T* Add(USceneComponent* Parent = nullptr);

	TSharedPtr<FVFLink> Link;
	TArray<FVFFrame> Frames;
	double Offset = 0, Lag = 30, StatT = 0;
	double Alone = 0;
	void Under();
	/** Frames since the pitch came back from the dressing room, -1 when its sky light is at full strength again. */
	int32 SkyWake = -1;
	float SkyFull = 1;
	uint64 PageWnd = 0;
	bool bClock = false, bNight = false, bLive = false, bShown = false, bOverlay = false, bReady = false;
	/** 3 best, 2 high, 1 medium, 0 light. */
	int32 Quality = 3;
	float Mood[6] = {-1, -1, -1, -1, -1, -1}; // what the crowd's materials were last told
	int32 MoodN = 0;
	float Tune[4] = {1.5f, 0.9f, 1.15f, 1.35f}; // night floods, night sky, night grass, day sky
	int32 StatN = 0;
	/** Which characters use the new bodies: 0 none, 1 players, 2 referees too. */
	int32 NewWho = 3;
	float Gain = 1;
	FIntPoint GrassAt[3] = {FIntPoint(MAX_int32, 0), FIntPoint(MAX_int32, 0), FIntPoint(MAX_int32, 0)};
	bool bRain = false;
	int32 Blades = -1; // whether the pitch was told that real blades stand on it

	UPROPERTY() TObjectPtr<UCameraComponent> Camera;
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<USkyLightComponent> Sky;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Air;
	UPROPERTY() TObjectPtr<UVolumetricCloudComponent> Clouds;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<UPostProcessComponent> Post;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Dome;
	UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Floods;
	UPROPERTY() TMap<uint32, TObjectPtr<UStaticMesh>> Geos;
	UPROPERTY() TMap<uint32, TObjectPtr<UTexture2D>> Texs;
	UPROPERTY() TMap<uint32, TObjectPtr<UMaterialInstanceDynamic>> Mats;
	UPROPERTY() TMap<uint32, TObjectPtr<UStaticMeshComponent>> Objs;
	UPROPERTY() TMap<uint32, FVFChar> Chars;
	UPROPERTY() TObjectPtr<UStaticMesh> Quad;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Turf;
	/** Rain near, rain far, splashes. */
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Drops;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Shared;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> CrowdMats;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Nets[2];
	/** Materials that wait for a texture that has not arrived yet, or that is replaced later. */
	TMultiMap<uint32, uint32> TexUsers;
	/** Meshes hidden together in the high cameras: the main stand. */
	TMap<uint32, FString> Kinds;
	/** Names and numbers cut from the shirt pictures. */
	TMap<uint32, TArray<FColor>> Marks;
	TMap<uint32, uint32> ClothMap;
};

template <class T> T* AVFDirector::Add(USceneComponent* Parent)
{
	T* C = NewObject<T>(this);
	C->SetupAttachment(Parent ? Parent : RootComponent.Get());
	return C;
}
