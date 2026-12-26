// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "NovaCombatComponent.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnNovaComboChanged, int32, ComboStep, float, ComboResetRatio);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnNovaBurstTriggered, FName, AbilityName);

/**
 * Handles 3-hit stylish melee combo chaining, telekinetic urban prop impulses,
 * Esper Burst ultimate activation, and hitstop feedback.
 */
UCLASS(ClassGroup = (NovaPulse), meta = (BlueprintSpawnableComponent))
class NOVAPULSE_API UNovaCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UNovaCombatComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Combat")
	void TriggerMeleeCombo();

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Combat")
	void TriggerTelekinesisPulse();

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Combat")
	void TriggerEsperBurst();

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Combat")
	int32 GetComboStep() const { return ComboStep; }

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Combat")
	FOnNovaComboChanged OnComboChanged;

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Combat")
	FOnNovaBurstTriggered OnBurstTriggered;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Combat")
	float MeleeRange = 280.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Combat")
	float TelekinesisRadius = 900.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Combat")
	float TelekinesisImpulse = 1600.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Combat")
	float ComboResetDuration = 1.6f;

private:
	int32 ComboStep = 0;
	float ComboTimer = 0.0f;
};
