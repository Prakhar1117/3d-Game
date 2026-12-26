// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "NovaInventorySubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnInventoryChanged, FName, ItemId, int32, NewQuantity);

/**
 * Bounds-checked inventory & equipped loadout subsystem.
 * Uses strict caps so corrupted/tampered saves cannot cause integer overflow or dupes.
 */
UCLASS()
class NOVAPULSE_API UNovaInventorySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 MaxItemStackHardCap = 9999;
	static constexpr int32 MaxDistinctItemsHardCap = 2048;

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Inventory")
	bool AddItem(FName ItemId, int32 Quantity);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Inventory")
	bool RemoveItem(FName ItemId, int32 Quantity);

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Inventory")
	int32 GetItemCount(FName ItemId) const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Inventory")
	const TMap<FName, int32>& GetAllItems() const { return ItemCounts; }

	void RestoreItemsValidated(const TMap<FName, int32>& SavedItems);

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Inventory")
	FOnInventoryChanged OnInventoryChanged;

private:
	UPROPERTY()
	TMap<FName, int32> ItemCounts;
};
