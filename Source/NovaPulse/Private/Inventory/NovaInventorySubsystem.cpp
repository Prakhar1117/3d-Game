// Copyright Nova Pulse Project. All Rights Reserved.

#include "Inventory/NovaInventorySubsystem.h"

bool UNovaInventorySubsystem::AddItem(FName ItemId, int32 Quantity)
{
	if (ItemId.IsNone() || Quantity <= 0)
	{
		return false;
	}
	if (!ItemCounts.Contains(ItemId) && ItemCounts.Num() >= MaxDistinctItemsHardCap)
	{
		return false;
	}

	int32& Count = ItemCounts.FindOrAdd(ItemId);
	const int64 Sum = static_cast<int64>(Count) + static_cast<int64>(Quantity);
	Count = static_cast<int32>(FMath::Clamp<int64>(Sum, 0, MaxItemStackHardCap));
	OnInventoryChanged.Broadcast(ItemId, Count);
	return true;
}

bool UNovaInventorySubsystem::RemoveItem(FName ItemId, int32 Quantity)
{
	if (ItemId.IsNone() || Quantity <= 0)
	{
		return false;
	}

	int32* CountPtr = ItemCounts.Find(ItemId);
	if (!CountPtr || *CountPtr < Quantity)
	{
		return false;
	}

	*CountPtr -= Quantity;
	const int32 Remaining = *CountPtr;
	if (Remaining <= 0)
	{
		ItemCounts.Remove(ItemId);
	}
	OnInventoryChanged.Broadcast(ItemId, FMath::Max(0, Remaining));
	return true;
}

int32 UNovaInventorySubsystem::GetItemCount(FName ItemId) const
{
	const int32* Found = ItemCounts.Find(ItemId);
	return Found ? *Found : 0;
}

void UNovaInventorySubsystem::RestoreItemsValidated(const TMap<FName, int32>& SavedItems)
{
	ItemCounts.Empty();
	int32 Added = 0;
	for (const auto& Pair : SavedItems)
	{
		if (Added >= MaxDistinctItemsHardCap)
		{
			break;
		}
		if (!Pair.Key.IsNone() && Pair.Value > 0)
		{
			ItemCounts.Add(Pair.Key, FMath::Clamp(Pair.Value, 1, MaxItemStackHardCap));
			++Added;
		}
	}
}
