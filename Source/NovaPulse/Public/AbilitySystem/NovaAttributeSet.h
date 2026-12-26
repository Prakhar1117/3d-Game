// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "NovaAttributeSet.generated.h"

#define ATTRIBUTE_ACCESSORS(ClassName, PropertyName) \
	GAMEPLAYATTRIBUTE_PROPERTY_GETTER(ClassName, PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_GETTER(PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_SETTER(PropertyName) \
	GAMEPLAYATTRIBUTE_VALUE_INITTER(PropertyName)

/**
 * Core RPG & Combat attribute set shared across the active Esper squad.
 */
UCLASS()
class NOVAPULSE_API UNovaAttributeSet : public UAttributeSet
{
	GENERATED_BODY()

public:
	UNovaAttributeSet();

	virtual void PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue) override;
	virtual void PostGameplayEffectExecute(const FGameplayEffectModCallbackData& Data) override;

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Vital")
	FGameplayAttributeData Health;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, Health)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Vital")
	FGameplayAttributeData MaxHealth;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, MaxHealth)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Esper")
	FGameplayAttributeData Energy;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, Energy)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Esper")
	FGameplayAttributeData MaxEnergy;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, MaxEnergy)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Esper")
	FGameplayAttributeData BurstCharge;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, BurstCharge)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Esper")
	FGameplayAttributeData MaxBurstCharge;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, MaxBurstCharge)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Combat")
	FGameplayAttributeData AttackPower;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, AttackPower)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Combat")
	FGameplayAttributeData Defense;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, Defense)

	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Movement")
	FGameplayAttributeData MoveSpeed;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, MoveSpeed)

	/** Meta-attribute processed inside PostGameplayEffectExecute; never persisted. */
	UPROPERTY(BlueprintReadOnly, Category = "Attributes|Meta")
	FGameplayAttributeData IncomingDamage;
	ATTRIBUTE_ACCESSORS(UNovaAttributeSet, IncomingDamage)
};
