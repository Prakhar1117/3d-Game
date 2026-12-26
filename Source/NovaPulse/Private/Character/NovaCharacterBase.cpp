// Copyright Nova Pulse Project. All Rights Reserved.

#include "Character/NovaCharacterBase.h"
#include "Character/NovaCharacterDataAsset.h"
#include "Movement/NovaMovementComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "TimerManager.h"

ANovaCharacterBase::ANovaCharacterBase(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UNovaMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;
}

UAbilitySystemComponent* ANovaCharacterBase::GetAbilitySystemComponent() const
{
	return nullptr;
}

UNovaMovementComponent* ANovaCharacterBase::GetNovaMovementComponent() const
{
	return Cast<UNovaMovementComponent>(GetCharacterMovement());
}

void ANovaCharacterBase::ApplyHitstop(float DurationSeconds)
{
	const float Clamped = FMath::Clamp(DurationSeconds, 0.01f, 0.25f);
	CustomTimeDilation = 0.06f;

	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().SetTimer(HitstopTimerHandle, this, &ANovaCharacterBase::EndHitstop, Clamped, false);
	}
}

void ANovaCharacterBase::EndHitstop()
{
	CustomTimeDilation = 1.0f;
}

void ANovaCharacterBase::SetToonFlashIntensity(float Intensity)
{
	if (USkeletalMeshComponent* SkelMesh = GetMesh())
	{
		SkelMesh->SetScalarParameterValueOnMaterials(TEXT("HitFlashAmount"), FMath::Clamp(Intensity, 0.0f, 1.0f));
	}
}

void ANovaCharacterBase::ApplyCharacterData(UNovaCharacterDataAsset* CharacterData)
{
	ActiveCharacterData = CharacterData;
	if (!CharacterData)
	{
		return;
	}

	if (USkeletalMeshComponent* SkelMesh = GetMesh())
	{
		if (USkeletalMesh* LoadedMesh = CharacterData->CharacterMesh.LoadSynchronous())
		{
			SkelMesh->SetSkeletalMesh(LoadedMesh);
		}
		if (UClass* AnimClass = CharacterData->AnimBlueprintClass.LoadSynchronous())
		{
			SkelMesh->SetAnimInstanceClass(AnimClass);
		}
		SkelMesh->SetVectorParameterValueOnMaterials(TEXT("AccentColor"),
			FVector(CharacterData->AccentColor.R, CharacterData->AccentColor.G, CharacterData->AccentColor.B));
	}
}
