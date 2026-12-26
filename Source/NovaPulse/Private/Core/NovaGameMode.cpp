// Copyright Nova Pulse Project. All Rights Reserved.

#include "Core/NovaGameMode.h"
#include "Core/NovaPlayerState.h"
#include "Core/NovaGameplayTags.h"
#include "Character/NovaHeroCharacter.h"
#include "World/NovaWorldStreamingSubsystem.h"
#include "NovaPulse.h"

ANovaGameMode::ANovaGameMode()
{
	PlayerStateClass = ANovaPlayerState::StaticClass();
	DefaultPawnClass = ANovaHeroCharacter::StaticClass();
}

void ANovaGameMode::BeginPlay()
{
	Super::BeginPlay();

	if (!InitialDistrictTag.IsValid())
	{
		InitialDistrictTag = FNovaGameplayTags::Get().District_NovaCity_Central;
	}

	if (UWorld* World = GetWorld())
	{
		if (UNovaWorldStreamingSubsystem* Streaming = World->GetSubsystem<UNovaWorldStreamingSubsystem>())
		{
			Streaming->ActivateDistrict(InitialDistrictTag);
			Streaming->SetTimeOfDayPreset(ENovaTimeOfDay::CoastalDay);
		}
	}

	UE_LOG(LogNovaPulse, Log, TEXT("NovaGameMode started in district %s."), *InitialDistrictTag.ToString());
}
