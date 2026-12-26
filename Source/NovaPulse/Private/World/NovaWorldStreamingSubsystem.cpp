// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaWorldStreamingSubsystem.h"
#include "World/NovaDistrictDataAsset.h"
#include "WorldPartition/DataLayer/DataLayerManager.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkyLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "EngineUtils.h"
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

	if (UWorld* World = GetWorld())
	{
		FRotator SunRot(-38.0f, -35.0f, 0.0f);
		float SunIntensity = 8.5f;
		FColor SunColor(255, 246, 232, 255);
		float SkyIntensity = 1.15f;
		FLinearColor FogColor(0.55f, 0.78f, 0.98f, 1.0f);
		float FogDensity = 0.0055f;

		switch (Preset)
		{
		case ENovaTimeOfDay::CoastalDay:
			SunRot = FRotator(-38.0f, -35.0f, 0.0f);
			SunIntensity = 8.5f;
			SunColor = FColor(255, 246, 232, 255);
			SkyIntensity = 1.15f;
			FogColor = FLinearColor(0.55f, 0.78f, 0.98f, 1.0f);
			FogDensity = 0.0055f;
			break;
		case ENovaTimeOfDay::GoldenHour:
			SunRot = FRotator(-11.0f, -68.0f, 0.0f);
			SunIntensity = 6.2f;
			SunColor = FColor(255, 168, 92, 255);
			SkyIntensity = 0.75f;
			FogColor = FLinearColor(0.95f, 0.56f, 0.34f, 1.0f);
			FogDensity = 0.0085f;
			break;
		case ENovaTimeOfDay::NeonNight:
			SunRot = FRotator(-24.0f, 130.0f, 0.0f);
			SunIntensity = 0.65f;
			SunColor = FColor(125, 160, 255, 255);
			SkyIntensity = 0.28f;
			FogColor = FLinearColor(0.06f, 0.10f, 0.22f, 1.0f);
			FogDensity = 0.011f;
			break;
		}

		for (TActorIterator<ADirectionalLight> It(World); It; ++It)
		{
			It->SetActorRotation(SunRot);
			if (UDirectionalLightComponent* DLC = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
			{
				DLC->SetIntensity(SunIntensity);
				DLC->SetLightColor(SunColor.ReinterpretAsLinear());
			}
		}
		for (TActorIterator<ASkyLight> It(World); It; ++It)
		{
			if (USkyLightComponent* SLC = It->GetLightComponent())
			{
				SLC->SetIntensity(SkyIntensity);
				SLC->RecaptureSky();
			}
		}
		for (TActorIterator<AExponentialHeightFog> It(World); It; ++It)
		{
			if (UExponentialHeightFogComponent* FC = It->GetComponent())
			{
				FC->SetFogInscatteringColor(FogColor);
				FC->SetFogDensity(FogDensity);
			}
		}
	}

	OnTimeOfDayChanged.Broadcast(Preset);
}
