#include "VFGameMode.h"
#include "VFDirector.h"
#include "Engine/World.h"

AVFGameMode::AVFGameMode()
{
	DefaultPawnClass = nullptr;
	HUDClass = nullptr;
}

void AVFGameMode::StartPlay()
{
	Super::StartPlay();
	GetWorld()->SpawnActor<AVFDirector>();
}
