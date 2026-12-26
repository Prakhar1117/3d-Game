// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameplayTagContainer.h"
#include "NovaGameMode.generated.h"

class UNovaCharacterDataAsset;

/**
 * Coordinates squad presets, district streaming entry point,
 * and Time-of-Day atmosphere initialization for Nova City.
 */
UCLASS()
class NOVAPULSE_API ANovaGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ANovaGameMode();

	virtual void BeginPlay() override;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Squad")
	const TArray<TSoftObjectPtr<UNovaCharacterDataAsset>>& GetDefaultSquad() const { return DefaultSquad; }

	UFUNCTION(BlueprintPure, Category = "NovaPulse|World")
	FGameplayTag GetInitialDistrictTag() const { return InitialDistrictTag; }

protected:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Squad")
	TArray<TSoftObjectPtr<UNovaCharacterDataAsset>> DefaultSquad;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|World")
	FGameplayTag InitialDistrictTag;
};
