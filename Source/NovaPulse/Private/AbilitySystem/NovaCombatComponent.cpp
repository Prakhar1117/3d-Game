// Copyright Nova Pulse Project. All Rights Reserved.

#include "AbilitySystem/NovaCombatComponent.h"
#include "Character/NovaCharacterBase.h"
#include "World/NovaDestructibleProp.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystem/NovaAttributeSet.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"

UNovaCombatComponent::UNovaCombatComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UNovaCombatComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (ComboStep > 0)
	{
		ComboTimer -= DeltaTime;
		if (ComboTimer <= 0.0f)
		{
			ComboStep = 0;
			ComboTimer = 0.0f;
			OnComboChanged.Broadcast(0, 0.0f);
		}
		else
		{
			OnComboChanged.Broadcast(ComboStep, ComboTimer / FMath::Max(0.01f, ComboResetDuration));
		}
	}
}

void UNovaCombatComponent::TriggerMeleeCombo()
{
	AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	if (!Owner || !World)
	{
		return;
	}

	ComboStep = (ComboStep % 3) + 1;
	ComboTimer = ComboResetDuration;
	OnComboChanged.Broadcast(ComboStep, 1.0f);

	const FVector StrikeOrigin = Owner->GetActorLocation() + Owner->GetActorForwardVector() * (MeleeRange * 0.5f);
	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(NovaMelee), false, Owner);

	if (World->OverlapMultiByChannel(Overlaps, StrikeOrigin, FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeSphere(MeleeRange * 0.65f), Params))
	{
		bool bHitSomething = false;
		for (const FOverlapResult& Res : Overlaps)
		{
			if (ANovaDestructibleProp* Prop = Cast<ANovaDestructibleProp>(Res.GetActor()))
			{
				Prop->ApplyUrbanImpact(Owner->GetActorForwardVector() * 900.0f + FVector::UpVector * 280.0f, 35.0f * ComboStep);
				bHitSomething = true;
			}
		}
		if (bHitSomething)
		{
			if (ANovaCharacterBase* Char = Cast<ANovaCharacterBase>(Owner))
			{
				Char->ApplyHitstop(ComboStep == 3 ? 0.075f : 0.04f);
			}
		}
	}
}

void UNovaCombatComponent::TriggerTelekinesisPulse()
{
	AActor* Owner = GetOwner();
	UWorld* World = GetWorld();
	if (!Owner || !World)
	{
		return;
	}

	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(NovaTelekinesis), false, Owner);

	if (World->OverlapMultiByChannel(Overlaps, Owner->GetActorLocation(), FQuat::Identity, ECC_WorldDynamic, FCollisionShape::MakeSphere(TelekinesisRadius), Params))
	{
		for (const FOverlapResult& Res : Overlaps)
		{
			if (ANovaDestructibleProp* Prop = Cast<ANovaDestructibleProp>(Res.GetActor()))
			{
				const FVector Dir = (Prop->GetActorLocation() - Owner->GetActorLocation()).GetSafeNormal();
				Prop->ApplyUrbanImpact(Dir * TelekinesisImpulse + FVector::UpVector * 450.0f, 50.0f);
			}
		}
	}
}

void UNovaCombatComponent::TriggerEsperBurst()
{
	ANovaCharacterBase* Owner = Cast<ANovaCharacterBase>(GetOwner());
	if (!Owner)
	{
		return;
	}

	if (UAbilitySystemComponent* ASC = Owner->GetAbilitySystemComponent())
	{
		const float Charge = ASC->GetNumericAttribute(UNovaAttributeSet::GetBurstChargeAttribute());
		if (Charge < 100.0f)
		{
			return;
		}
		ASC->SetNumericAttributeBase(UNovaAttributeSet::GetBurstChargeAttribute(), 0.0f);
	}

	Owner->SetToonFlashIntensity(1.0f);
	Owner->ApplyHitstop(0.08f);
	TriggerTelekinesisPulse();
	OnBurstTriggered.Broadcast(TEXT("EsperBurst"));
}
