// Copyright Nova Pulse Project. All Rights Reserved.

#include "Core/NovaPlayerState.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystem/NovaAttributeSet.h"

ANovaPlayerState::ANovaPlayerState()
{
	SetNetUpdateFrequency(60.0f);

	AbilitySystemComponent = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystemComponent"));
	AbilitySystemComponent->SetIsReplicated(true);
	AbilitySystemComponent->SetReplicationMode(EGameplayEffectReplicationMode::Mixed);

	AttributeSet = CreateDefaultSubobject<UNovaAttributeSet>(TEXT("AttributeSet"));
}

UAbilitySystemComponent* ANovaPlayerState::GetAbilitySystemComponent() const
{
	return AbilitySystemComponent;
}
