// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "GameplayTagContainer.h"
#include "NovaQuestSubsystem.generated.h"

class UNovaQuestDataAsset;

USTRUCT(BlueprintType)
struct FNovaQuestProgress
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly)
	FName QuestId;

	UPROPERTY(BlueprintReadOnly)
	TMap<FName, int32> ObjectiveCounts;

	UPROPERTY(BlueprintReadOnly)
	bool bCompleted = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnQuestUpdated, FName, QuestId);

/**
 * Tracks active and completed quests with bounded counts and clean save serialization.
 */
UCLASS()
class NOVAPULSE_API UNovaQuestSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Quest")
	bool StartQuest(UNovaQuestDataAsset* QuestAsset);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Quest")
	void ReportObjectiveEvent(FGameplayTag TargetTag, int32 Delta = 1);

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Quest")
	bool IsQuestCompleted(FName QuestId) const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Quest")
	TArray<FName> GetActiveQuestIds() const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Quest")
	TArray<FName> GetCompletedQuestIds() const;

	void RestoreCompletedQuests(const TArray<FName>& QuestIds);

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Quest")
	FOnQuestUpdated OnQuestUpdated;

private:
	UPROPERTY()
	TMap<FName, TObjectPtr<UNovaQuestDataAsset>> RegisteredAssets;

	UPROPERTY()
	TMap<FName, FNovaQuestProgress> ActiveQuests;

	TSet<FName> CompletedQuestIds;
};
