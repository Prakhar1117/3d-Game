// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "NovaQuestDataAsset.generated.h"

UENUM(BlueprintType)
enum class ENovaObjectiveType : uint8
{
	ReachLocation UMETA(DisplayName = "Reach Location"),
	DefeatTarget  UMETA(DisplayName = "Defeat Target"),
	CollectItem   UMETA(DisplayName = "Collect Item"),
	InteractNPC   UMETA(DisplayName = "Interact NPC"),
	UseAbility    UMETA(DisplayName = "Use Ability")
};

USTRUCT(BlueprintType)
struct FNovaQuestObjective
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FName ObjectiveId;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	ENovaObjectiveType Type = ENovaObjectiveType::ReachLocation;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FText Description;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, meta = (ClampMin = "1"))
	int32 RequiredCount = 1;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FGameplayTag TargetTag;
};

/**
 * Data-driven Quest definition (Main Story, Odd-Jobs, Supernatural Anomalies).
 */
UCLASS(BlueprintType)
class NOVAPULSE_API UNovaQuestDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	virtual FPrimaryAssetId GetPrimaryAssetId() const override
	{
		return FPrimaryAssetId(TEXT("Quest"), GetFName());
	}

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FName QuestId;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FGameplayTag QuestTypeTag;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FGameplayTag DistrictTag;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FText Title;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FText Summary;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Objectives")
	TArray<FNovaQuestObjective> Objectives;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Rewards", meta = (ClampMin = "0"))
	int32 RewardCredits = 500;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Rewards")
	TArray<FPrimaryAssetId> RewardItems;
};
