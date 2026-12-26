// Copyright Nova Pulse Project. All Rights Reserved.

#include "AbilitySystem/NovaAttributeSet.h"
#include "GameplayEffectExtension.h"
#include "Core/NovaGameplayTags.h"

UNovaAttributeSet::UNovaAttributeSet()
{
	InitHealth(1000.0f);
	InitMaxHealth(1000.0f);
	InitEnergy(100.0f);
	InitMaxEnergy(100.0f);
	InitBurstCharge(0.0f);
	InitMaxBurstCharge(100.0f);
	InitAttackPower(120.0f);
	InitDefense(40.0f);
	InitMoveSpeed(680.0f);
	InitIncomingDamage(0.0f);
}

void UNovaAttributeSet::PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue)
{
	Super::PreAttributeChange(Attribute, NewValue);

	if (Attribute == GetHealthAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.0f, GetMaxHealth());
	}
	else if (Attribute == GetEnergyAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.0f, GetMaxEnergy());
	}
	else if (Attribute == GetBurstChargeAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.0f, GetMaxBurstCharge());
	}
	else if (Attribute == GetMoveSpeedAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 200.0f, 2200.0f);
	}
}

void UNovaAttributeSet::PostGameplayEffectExecute(const FGameplayEffectModCallbackData& Data)
{
	Super::PostGameplayEffectExecute(Data);

	if (Data.EvaluatedData.Attribute == GetIncomingDamageAttribute())
	{
		const float RawDamage = FMath::Max(0.0f, GetIncomingDamage());
		SetIncomingDamage(0.0f);

		if (RawDamage > 0.0f)
		{
			// Check invulnerability dodge window
			if (Data.Target.HasMatchingGameplayTag(FNovaGameplayTags::Get().State_Combat_Invulnerable))
			{
				return;
			}

			const float Mitigation = 100.0f / (100.0f + FMath::Max(0.0f, GetDefense()));
			const float FinalDamage = FMath::Max(1.0f, RawDamage * Mitigation);
			SetHealth(FMath::Clamp(GetHealth() - FinalDamage, 0.0f, GetMaxHealth()));
		}
	}
	else if (Data.EvaluatedData.Attribute == GetHealthAttribute())
	{
		SetHealth(FMath::Clamp(GetHealth(), 0.0f, GetMaxHealth()));
	}
	else if (Data.EvaluatedData.Attribute == GetEnergyAttribute())
	{
		SetEnergy(FMath::Clamp(GetEnergy(), 0.0f, GetMaxEnergy()));
	}
	else if (Data.EvaluatedData.Attribute == GetBurstChargeAttribute())
	{
		SetBurstCharge(FMath::Clamp(GetBurstCharge(), 0.0f, GetMaxBurstCharge()));
	}
}
