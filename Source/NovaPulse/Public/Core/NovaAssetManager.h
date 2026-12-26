// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/AssetManager.h"
#include "NovaAssetManager.generated.h"

/**
 * Custom AssetManager supporting async primary-asset streaming
 * for multi-city open-world builds (up to 50 GB chunked Windows packages).
 */
UCLASS()
class NOVAPULSE_API UNovaAssetManager : public UAssetManager
{
	GENERATED_BODY()

public:
	static UNovaAssetManager& Get();

	virtual void StartInitialLoading() override;

	static const FPrimaryAssetType CharacterAssetType;
	static const FPrimaryAssetType DistrictAssetType;
	static const FPrimaryAssetType QuestAssetType;
	static const FPrimaryAssetType DialogueAssetType;
	static const FPrimaryAssetType ItemAssetType;

	/** Async load a primary asset and invoke callback on completion. */
	TSharedPtr<FStreamableHandle> RequestAsyncLoadAsset(
		const FPrimaryAssetId& AssetId,
		const TArray<FName>& LoadBundles,
		FStreamableDelegate OnLoaded);
};
