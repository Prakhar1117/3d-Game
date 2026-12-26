// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "NovaDistrictDataAsset.generated.h"

class UDataLayerAsset;
class USoundBase;

/**
 * Defines a streamable urban district / city region inside World Partition.
 * Maps cleanly to IoStore ChunkIds so multi-city expansions stay within 50 GB.
 */
UCLASS(BlueprintType)
class NOVAPULSE_API UNovaDistrictDataAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	virtual FPrimaryAssetId GetPrimaryAssetId() const override
	{
		return FPrimaryAssetId(TEXT("District"), GetFName());
	}

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FGameplayTag DistrictTag;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Identity")
	FText DisplayName;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Streaming")
	int32 PakChunkId = 2;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Streaming", meta = (ClampMin = "64", ClampMax = "4096"))
	int32 MemoryBudgetMB = 900;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Streaming")
	TArray<TSoftObjectPtr<UDataLayerAsset>> DataLayers;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Audio")
	TSoftObjectPtr<USoundBase> AmbientTrack;
};
