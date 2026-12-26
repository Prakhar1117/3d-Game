// Copyright Nova Pulse Project. All Rights Reserved.

#include "Character/NovaHoverBikePawn.h"
#include "Character/NovaHeroCharacter.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"

ANovaHoverBikePawn::ANovaHoverBikePawn()
{
	PrimaryActorTick.bCanEverTick = true;

	CollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("CollisionBox"));
	CollisionBox->SetBoxExtent(FVector(120.0f, 45.0f, 48.0f));
	CollisionBox->SetCollisionProfileName(TEXT("Pawn"));
	RootComponent = CollisionBox;

	BikeMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BikeMesh"));
	BikeMesh->SetupAttachment(RootComponent);

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 520.0f;
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
}

void ANovaHoverBikePawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Simple hover spring trace keeping the bike gliding cleanly above roads & plazas
	if (UWorld* World = GetWorld())
	{
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(NovaHoverTrace), false, this);
		const FVector Start = GetActorLocation() + FVector(0.0f, 0.0f, 40.0f);
		const FVector End = Start - FVector(0.0f, 0.0f, HoverTargetHeight + 180.0f);

		if (World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
		{
			const float DesiredZ = Hit.ImpactPoint.Z + HoverTargetHeight;
			FVector Loc = GetActorLocation();
			Loc.Z = FMath::FInterpTo(Loc.Z, DesiredZ, DeltaSeconds, 9.0f);
			SetActorLocation(Loc);
		}
	}

	const FVector DesiredMove = ConsumeMovementInputVector() * MaxCruiseSpeed;
	CurrentVelocity = FMath::VInterpTo(CurrentVelocity, DesiredMove, DeltaSeconds, 4.5f);
	if (!CurrentVelocity.IsNearlyZero())
	{
		AddActorWorldOffset(CurrentVelocity * DeltaSeconds, true);
		const FRotator TargetYaw = CurrentVelocity.Rotation();
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.0f, TargetYaw.Yaw, 0.0f), DeltaSeconds, 8.0f));
	}
}

void ANovaHoverBikePawn::MountRider(ANovaHeroCharacter* Rider, APlayerController* PC)
{
	if (!Rider || !PC)
	{
		return;
	}
	Rider->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	Rider->SetActorEnableCollision(false);
	PC->Possess(this);
}

void ANovaHoverBikePawn::DismountRider(ANovaHeroCharacter* Rider)
{
	if (!Rider)
	{
		return;
	}
	APlayerController* PC = Cast<APlayerController>(GetController());
	Rider->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	Rider->SetActorLocation(GetActorLocation() + GetActorRightVector() * 110.0f + FVector(0.0f, 0.0f, 50.0f));
	Rider->SetActorEnableCollision(true);
	if (PC)
	{
		PC->Possess(Rider);
	}
	Destroy();
}
