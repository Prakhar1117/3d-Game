// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaWorldStreamingSubsystem.h"
#include "World/NovaDistrictDataAsset.h"
#include "WorldPartition/DataLayer/DataLayerManager.h"
#include "NovaPulse.h"

void UNovaWorldStreamingSubsystem::RegisterDistrict(UNovaDistrictDataAsset* DistrictData)
{
	if (!DistrictData || !DistrictData->DistrictTag.IsValid())
	{
		return;
	}
	RegisteredDistricts.Add(DistrictData->DistrictTag, DistrictData);
}

bool UNovaWorldStreamingSubsystem::ActivateDistrict(FGameplayTag DistrictTag)
{
	if (!DistrictTag.IsValid())
	{
		return false;
	}

	ActiveDistrictTag = DistrictTag;

	if (UWorld* World = GetWorld())
	{
		if (UDataLayerManager* DLM = UDataLayerManager::GetDataLayerManager(World))
		{
			// Unload non-active district data layers to keep 16 GB RAM usage bounded
			for (const auto& Pair : RegisteredDistricts)
			{
				const EDataLayerRuntimeState TargetState = (Pair.Key == DistrictTag)
					? EDataLayerRuntimeState::Activated
					: EDataLayerRuntimeState::Unloaded;

				if (const UNovaDistrictDataAsset* Data = Pair.Value)
				{
					for (const TSoftObjectPtr<UDataLayerAsset>& LayerRef : Data->DataLayers)
					{
						if (UDataLayerAsset* Layer = LayerRef.LoadSynchronous())
						{
							DLM->SetDataLayerRuntimeState(Layer, TargetState);
						}
					}
				}
			}
		}
	}

	OnDistrictChanged.Broadcast(DistrictTag);
	UE_LOG(LogNovaStreaming, Log, TEXT("Activated district: %s"), *DistrictTag.ToString());
	return true;
}

void UNovaWorldStreamingSubsystem::SetTimeOfDayPreset(ENovaTimeOfDay Preset)
{
	CurrentTimeOfDay = Preset;
	OnTimeOfDayChanged.Broadcast(Preset);
}
