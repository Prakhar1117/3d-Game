// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "GameplayTagContainer.h"
#include "NovaWorldStreamingSubsystem.generated.h"

class UNovaDistrictDataAsset;

UENUM(BlueprintType)
enum class ENovaTimeOfDay : uint8
{
	CoastalDay  UMETA(DisplayName = "Coastal Day"),
	GoldenHour  UMETA(DisplayName = "Golden Hour"),
	NeonNight   UMETA(DisplayName = "Neon Night")
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnDistrictChanged, FGameplayTag, NewDistrictTag);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnTimeOfDayChanged, ENovaTimeOfDay, NewPreset);

/**
 * Coordinates World Partition district activation, memory-pressure unloading
 * (tuned for 16 GB RAM PCs), and anime sky/lighting Time-of-Day transitions.
 */
UCLASS()
class NOVAPULSE_API UNovaWorldStreamingSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|World")
	void RegisterDistrict(UNovaDistrictDataAsset* DistrictData);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|World")
	bool ActivateDistrict(FGameplayTag DistrictTag);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|World")
	void SetTimeOfDayPreset(ENovaTimeOfDay Preset);

	UFUNCTION(BlueprintPure, Category = "NovaPulse|World")
	FGameplayTag GetActiveDistrictTag() const { return ActiveDistrictTag; }

	UFUNCTION(BlueprintPure, Category = "NovaPulse|World")
	ENovaTimeOfDay GetCurrentTimeOfDay() const { return CurrentTimeOfDay; }

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|World")
	FOnDistrictChanged OnDistrictChanged;

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|World")
	FOnTimeOfDayChanged OnTimeOfDayChanged;

private:
	UPROPERTY()
	TMap<FGameplayTag, TObjectPtr<UNovaDistrictDataAsset>> RegisteredDistricts;

	FGameplayTag ActiveDistrictTag;
	ENovaTimeOfDay CurrentTimeOfDay = ENovaTimeOfDay::CoastalDay;
};
