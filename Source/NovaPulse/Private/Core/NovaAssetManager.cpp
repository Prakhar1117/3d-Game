// Copyright Nova Pulse Project. All Rights Reserved.

#include "Core/NovaAssetManager.h"
#include "Core/NovaGameplayTags.h"
#include "AbilitySystemGlobals.h"
#include "NovaPulse.h"

const FPrimaryAssetType UNovaAssetManager::CharacterAssetType = TEXT("Character");
const FPrimaryAssetType UNovaAssetManager::DistrictAssetType = TEXT("District");
const FPrimaryAssetType UNovaAssetManager::QuestAssetType = TEXT("Quest");
const FPrimaryAssetType UNovaAssetManager::DialogueAssetType = TEXT("Dialogue");
const FPrimaryAssetType UNovaAssetManager::ItemAssetType = TEXT("Item");

UNovaAssetManager& UNovaAssetManager::Get()
{
	check(GEngine);
	UNovaAssetManager* Manager = Cast<UNovaAssetManager>(GEngine->AssetManager);
	checkf(Manager, TEXT("Invalid AssetManagerClassName in DefaultEngine.ini; expected /Script/NovaPulse.NovaAssetManager"));
	return *Manager;
}

void UNovaAssetManager::StartInitialLoading()
{
	Super::StartInitialLoading();

	FNovaGameplayTags::InitializeNativeTags();
	UAbilitySystemGlobals::Get().InitGlobalData();

	UE_LOG(LogNovaPulse, Log, TEXT("NovaAssetManager initialized native tags and GAS global data."));
}

TSharedPtr<FStreamableHandle> UNovaAssetManager::RequestAsyncLoadAsset(
	const FPrimaryAssetId& AssetId,
	const TArray<FName>& LoadBundles,
	FStreamableDelegate OnLoaded)
{
	if (!AssetId.IsValid())
	{
		UE_LOG(LogNovaStreaming, Warning, TEXT("RequestAsyncLoadAsset called with invalid PrimaryAssetId."));
		return nullptr;
	}
	return LoadPrimaryAsset(AssetId, LoadBundles, OnLoaded);
}
