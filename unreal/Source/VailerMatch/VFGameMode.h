#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "VFGameMode.generated.h"

/** Empty game mode: there is no pawn and no input here, the game window above us owns both. */
UCLASS()
class AVFGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	AVFGameMode();
	virtual void StartPlay() override;
};
