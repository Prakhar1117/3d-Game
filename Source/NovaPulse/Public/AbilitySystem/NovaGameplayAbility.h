// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Abilities/GameplayAbility.h"
#include "GameplayTagContainer.h"
#include "NovaGameplayAbility.generated.h"

/**
 * Base GAS ability for all traversal, melee, telekinesis, and Burst skills.
 */
UCLASS(Abstract)
class NOVAPULSE_API UNovaGameplayAbility : public UGameplayAbility
{
	GENERATED_BODY()

public:
	UNovaGameplayAbility();

	/** Enhanced Input tag bound to activate this ability. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	FGameplayTag StartupInputTag;

	/** Energy consumed on commit (0 for stamina-free traversal like Ananta!). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Cost", meta = (ClampMin = "0.0"))
	float EnergyCost = 0.0f;

	/** Soft reference to anime skill VFX system (loaded async to save RAM). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|VFX")
	TSoftObjectPtr<class UNiagaraSystem> ActivationVFX;
};
