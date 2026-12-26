// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerState.h"
#include "AbilitySystemInterface.h"
#include "NovaPlayerState.generated.h"

class UAbilitySystemComponent;
class UNovaAttributeSet;

/**
 * PlayerState owns the GAS AbilitySystemComponent and AttributeSet so
 * stats, cooldowns, Energy, and Burst charge persist seamlessly across
 * Ananta-style squad character switching (Kai <-> Sora <-> Ren).
 */
UCLASS()
class NOVAPULSE_API ANovaPlayerState : public APlayerState, public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	ANovaPlayerState();

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|GAS")
	UNovaAttributeSet* GetAttributeSet() const { return AttributeSet; }

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "NovaPulse|GAS")
	TObjectPtr<UAbilitySystemComponent> AbilitySystemComponent;

	UPROPERTY()
	TObjectPtr<UNovaAttributeSet> AttributeSet;
};
