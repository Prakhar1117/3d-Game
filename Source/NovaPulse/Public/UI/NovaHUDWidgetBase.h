// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "CommonActivatableWidget.h"
#include "NovaHUDWidgetBase.generated.h"

/**
 * Base CommonUI HUD widget wired to squad portraits, vitals,
 * Burst charge, combo counter, active quest objective, and dialogue box.
 */
UCLASS(Abstract, Blueprintable)
class NOVAPULSE_API UNovaHUDWidgetBase : public UCommonActivatableWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintImplementableEvent, Category = "NovaPulse|HUD")
	void OnVitalsUpdated(float HealthPct, float EnergyPct, float BurstPct);

	UFUNCTION(BlueprintImplementableEvent, Category = "NovaPulse|HUD")
	void OnComboUpdated(int32 ComboStep, float ResetRatio);

	UFUNCTION(BlueprintImplementableEvent, Category = "NovaPulse|HUD")
	void OnSquadSlotChanged(int32 SlotIndex, const FText& AgentName, FLinearColor AccentColor);

	UFUNCTION(BlueprintImplementableEvent, Category = "NovaPulse|HUD")
	void OnSecurityStatusUpdated(bool bIntegrityVerified);
};
