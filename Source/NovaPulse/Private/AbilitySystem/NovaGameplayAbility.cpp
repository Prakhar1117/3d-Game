// Copyright Nova Pulse Project. All Rights Reserved.

#include "AbilitySystem/NovaGameplayAbility.h"

UNovaGameplayAbility::UNovaGameplayAbility()
{
	InstancingPolicy = EGameplayAbilityInstancingPolicy::InstancedPerActor;
	NetExecutionPolicy = EGameplayAbilityNetExecutionPolicy::LocalPredicted;
}
