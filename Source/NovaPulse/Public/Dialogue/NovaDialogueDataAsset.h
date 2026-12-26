// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "NovaDialogueDataAsset.generated.h"

class UTexture2D;
class USoundBase;

USTRUCT(BlueprintType)
struct FNovaDialogueChoice
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FText ChoiceText;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FName NextNodeId;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FName TriggerQuestId;
};

USTRUCT(BlueprintType)
struct FNovaDialogueNode
{
	GENERATED_BODY()

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FName NodeId;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FText SpeakerName;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	FText LineText;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	TSoftObjectPtr<UTexture2D> Portrait;

	/** Future Japanese/English VO clip streamed via IoStore. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	TSoftObjectPtr<USoundBase> VoiceLine;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly)
	TArray<FNovaDialogueChoice> Choices;
};

/**
 * Branching anime dialogue graph with soft-referenced portraits and VO audio.
 */
UCLASS(BlueprintType)
class NOVAPULSE_API UNovaDialogueDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	virtual FPrimaryAssetId GetPrimaryAssetId() const override
	{
		return FPrimaryAssetId(TEXT("Dialogue"), GetFName());
	}

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Dialogue")
	FName EntryNodeId;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Dialogue")
	TArray<FNovaDialogueNode> Nodes;
};
