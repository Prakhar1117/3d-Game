// Copyright Nova Pulse Project. All Rights Reserved.

#include "Character/NovaHoverBikePawn.h"
#include "Character/NovaHeroCharacter.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/Engine.h"
#include "InputCoreTypes.h"

ANovaHoverBikePawn::ANovaHoverBikePawn()
{
	PrimaryActorTick.bCanEverTick = true;

	CollisionBox = CreateDefaultSubobject<UBoxComponent>(TEXT("CollisionBox"));
	CollisionBox->SetBoxExtent(FVector(120.0f, 48.0f, 46.0f));
	CollisionBox->SetCollisionProfileName(TEXT("Pawn"));
	RootComponent = CollisionBox;

	BikeMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BikeMesh"));
	BikeMesh->SetupAttachment(RootComponent);
	BikeMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 560.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 0.0f, 95.0f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 10.0f;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->FieldOfView = 84.0f;
}

void ANovaHoverBikePawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	APlayerController* PC = Cast<APlayerController>(GetController());
	bool bBoosting = false;

	if (PC && PC->IsLocalController())
	{
		// Mouse orbit camera
		float MouseX = 0.0f;
		float MouseY = 0.0f;
		PC->GetInputMouseDelta(MouseX, MouseY);
		if (FMath::Abs(MouseX) > KINDA_SMALL_NUMBER || FMath::Abs(MouseY) > KINDA_SMALL_NUMBER)
		{
			FRotator ControlRot = PC->GetControlRotation();
			ControlRot.Yaw = FRotator::NormalizeAxis(ControlRot.Yaw + MouseX * MouseSensitivity);
			ControlRot.Pitch = FMath::Clamp(FRotator::NormalizeAxis(ControlRot.Pitch + MouseY * MouseSensitivity), -50.0f, 45.0f);
			ControlRot.Roll = 0.0f;
			PC->SetControlRotation(ControlRot);
		}

		// Camera-relative hover-bike driving
		const float FwdIn =
			((PC->IsInputKeyDown(EKeys::W) || PC->IsInputKeyDown(EKeys::Up)) ? 1.0f : 0.0f) -
			((PC->IsInputKeyDown(EKeys::S) || PC->IsInputKeyDown(EKeys::Down)) ? 1.0f : 0.0f);
		const float RightIn =
			((PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right)) ? 1.0f : 0.0f) -
			((PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left)) ? 1.0f : 0.0f);

		const FRotator YawRot(0.0f, PC->GetControlRotation().Yaw, 0.0f);
		const FVector Fwd = FRotationMatrix(YawRot).GetUnitAxis(EAxis::X);
		const FVector Right = FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y);
		const FVector MoveDir = (Fwd * FwdIn + Right * RightIn).GetSafeNormal();
		bBoosting = PC->IsInputKeyDown(EKeys::LeftShift);

		const float TargetSpeed = MaxCruiseSpeed * (bBoosting ? BoostMultiplier : 1.0f);
		const FVector DesiredMove = MoveDir * TargetSpeed;
		CurrentVelocity = FMath::VInterpTo(CurrentVelocity, DesiredMove, DeltaSeconds, MoveDir.IsNearlyZero() ? 2.5f : 5.0f);

		// Dismount with V (bike owns the PlayerController while mounted)
		if (PC->WasInputKeyJustPressed(EKeys::V))
		{
			DismountRider(CurrentRider.Get());
			return;
		}
		if (PC->WasInputKeyJustPressed(EKeys::F))
		{
			if (ANovaHeroCharacter* Rider = CurrentRider.Get())
			{
				Rider->CycleTimeOfDay();
			}
		}
	}

	// Hover spring raycast keeping bike gliding above roads & bridges
	if (UWorld* World = GetWorld())
	{
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(NovaHoverTrace), false, this);
		if (ANovaHeroCharacter* Rider = CurrentRider.Get())
		{
			Params.AddIgnoredActor(Rider);
		}
		const FVector Start = GetActorLocation() + FVector(0.0f, 0.0f, 60.0f);
		const FVector End = Start - FVector(0.0f, 0.0f, HoverTargetHeight + 220.0f);
		if (World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params))
		{
			const float DesiredZ = Hit.ImpactPoint.Z + HoverTargetHeight;
			FVector Loc = GetActorLocation();
			Loc.Z = FMath::FInterpTo(Loc.Z, DesiredZ, DeltaSeconds, 10.0f);
			SetActorLocation(Loc);
		}
	}

	if (!CurrentVelocity.IsNearlyZero())
	{
		FHitResult MoveHit;
		AddActorWorldOffset(CurrentVelocity * DeltaSeconds, true, &MoveHit);
		if (MoveHit.IsValidBlockingHit())
		{
			CurrentVelocity = FVector::VectorPlaneProject(CurrentVelocity, MoveHit.Normal) * 0.7f;
		}
		const FRotator TargetYaw = CurrentVelocity.Rotation();
		SetActorRotation(FMath::RInterpTo(GetActorRotation(), FRotator(0.0f, TargetYaw.Yaw, 0.0f), DeltaSeconds, 9.0f));
	}

	if (FollowCamera)
	{
		const float TargetFOV = bBoosting ? 104.0f : 86.0f;
		FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView, TargetFOV, DeltaSeconds, 5.0f));
	}

	if (GEngine && PC && PC->IsLocalController())
	{
		GEngine->AddOnScreenDebugMessage(101, 0.1f, FColor(255, 190, 90),
			FString::Printf(TEXT("HOVER-BIKE  |  SPEED: %.0f km/h %s"),
				CurrentVelocity.Size() * 0.036f, bBoosting ? TEXT("[TURBO!]") : TEXT("")));
		GEngine->AddOnScreenDebugMessage(102, 0.1f, FColor(255, 130, 140),
			TEXT("[WASD] Drive  [Mouse] Camera  [Shift] Turbo Boost  [V] Dismount  [F] Time of Day"));
	}
}

void ANovaHoverBikePawn::MountRider(ANovaHeroCharacter* Rider, APlayerController* PC)
{
	if (!Rider || !PC)
	{
		return;
	}
	CurrentRider = Rider;
	Rider->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
	Rider->SetActorRelativeLocation(FVector(-15.0f, 0.0f, 55.0f));
	Rider->SetActorEnableCollision(false);
	PC->Possess(this);
	PC->SetInputMode(FInputModeGameOnly());
	PC->SetShowMouseCursor(false);
}

void ANovaHoverBikePawn::DismountRider(ANovaHeroCharacter* Rider)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	ANovaHeroCharacter* TargetRider = Rider ? Rider : CurrentRider.Get();
	if (TargetRider)
	{
		TargetRider->ClearActiveHoverBike();
		TargetRider->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		TargetRider->SetActorLocation(GetActorLocation() + GetActorRightVector() * 130.0f + FVector(0.0f, 0.0f, 60.0f));
		TargetRider->SetActorEnableCollision(true);
		if (PC)
		{
			PC->Possess(TargetRider);
			PC->SetInputMode(FInputModeGameOnly());
			PC->SetShowMouseCursor(false);
		}
	}
	Destroy();
}
