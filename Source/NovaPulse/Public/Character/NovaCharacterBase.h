// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "AbilitySystemInterface.h"
#include "NovaCharacterBase.generated.h"

class UAbilitySystemComponent;
class UNovaCharacterDataAsset;
class UNovaMovementComponent;

/**
 * Base class for all anime cel-shaded characters (Esper heroes and enemies).
 * Provides hitstop freeze-frame, cel-shader rim/hit-flash hooks, and GAS interface.
 */
UCLASS(Abstract)
class NOVAPULSE_API ANovaCharacterBase : public ACharacter, public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	ANovaCharacterBase(const FObjectInitializer& ObjectInitializer);

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Movement")
	UNovaMovementComponent* GetNovaMovementComponent() const;

	/** Triggers crisp anime impact freeze-frame without stalling global world clock. */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Combat")
	void ApplyHitstop(float DurationSeconds = 0.055f);

	/** Updates dynamic material parameter on cel-shaded mesh for hit flash / accent tint. */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Visuals")
	void SetToonFlashIntensity(float Intensity);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Character")
	virtual void ApplyCharacterData(UNovaCharacterDataAsset* CharacterData);

protected:
	void EndHitstop();

	UPROPERTY(BlueprintReadOnly, Category = "NovaPulse|Character")
	TObjectPtr<UNovaCharacterDataAsset> ActiveCharacterData;

	FTimerHandle HitstopTimerHandle;
};
