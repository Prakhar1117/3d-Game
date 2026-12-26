// Copyright Nova Pulse Project. All Rights Reserved.

#include "Movement/NovaMovementComponent.h"
#include "GameFramework/Character.h"
#include "CollisionQueryParams.h"

UNovaMovementComponent::UNovaMovementComponent()
{
	MaxWalkSpeed = 680.0f;
	JumpZVelocity = 620.0f;
	AirControl = 0.72f;
	GravityScale = 1.65f;
	BrakingDecelerationWalking = 2400.0f;
	GroundFriction = 7.0f;
}

bool UNovaMovementComponent::IsGrappleSwinging() const
{
	return MovementMode == MOVE_Custom && CustomMovementMode == CMOVE_GrappleSwing;
}

bool UNovaMovementComponent::IsWallRunning() const
{
	return MovementMode == MOVE_Custom && CustomMovementMode == CMOVE_WallRun;
}

bool UNovaMovementComponent::TryStartGrappleSwing(const FVector& AnchorWorldLocation)
{
	if (!CharacterOwner)
	{
		return false;
	}

	const float Dist = FVector::Dist(CharacterOwner->GetActorLocation(), AnchorWorldLocation);
	if (Dist < 220.0f || Dist > MaxGrappleRange)
	{
		return false;
	}

	GrappleAnchor = AnchorWorldLocation;
	GrappleRopeLength = FMath::Clamp(Dist * 0.92f, 350.0f, MaxGrappleRange);
	SetMovementMode(MOVE_Custom, CMOVE_GrappleSwing);
	return true;
}

void UNovaMovementComponent::StopGrappleSwing(bool bApplyReleaseLaunchBoost)
{
	if (!IsGrappleSwinging())
	{
		return;
	}

	if (bApplyReleaseLaunchBoost)
	{
		FVector LaunchDir = Velocity.GetSafeNormal();
		if (LaunchDir.IsNearlyZero() && CharacterOwner)
		{
			LaunchDir = CharacterOwner->GetActorForwardVector();
		}
		LaunchDir = (LaunchDir + FVector::UpVector * 0.42f).GetSafeNormal();
		Velocity = FMath::Max(Velocity.Size(), SwingReleaseBoostSpeed) * LaunchDir;
	}

	SetMovementMode(MOVE_Falling);
}

bool UNovaMovementComponent::TryStartAirDash(const FVector& WorldDirection)
{
	if (!GetWorld())
	{
		return false;
	}

	const double Now = GetWorld()->GetTimeSeconds();
	if (Now - LastAirDashTime < AirDashCooldown)
	{
		return false;
	}

	LastAirDashTime = Now;
	const FVector Dir = WorldDirection.GetSafeNormal(UE_SMALL_NUMBER, CharacterOwner ? CharacterOwner->GetActorForwardVector() : FVector::ForwardVector);
	Velocity = Dir * AirDashSpeed + FVector::UpVector * 120.0f;
	if (IsFalling())
	{
		SetMovementMode(MOVE_Falling);
	}
	return true;
}

bool UNovaMovementComponent::TryWallJump()
{
	if (!IsWallRunning())
	{
		return false;
	}

	const FVector Forward = CharacterOwner ? CharacterOwner->GetActorForwardVector() : FVector::ForwardVector;
	Velocity = (CurrentWallNormal * WallJumpLateralSpeed) + (Forward * 360.0f) + (FVector::UpVector * WallJumpVerticalSpeed);
	SetMovementMode(MOVE_Falling);
	return true;
}

void UNovaMovementComponent::PhysCustom(float DeltaTime, int32 Iterations)
{
	Super::PhysCustom(DeltaTime, Iterations);

	switch (CustomMovementMode)
	{
	case CMOVE_GrappleSwing:
		PhysGrappleSwing(DeltaTime, Iterations);
		break;
	case CMOVE_WallRun:
		PhysWallRun(DeltaTime, Iterations);
		break;
	case CMOVE_ParkourVault:
		PhysParkourVault(DeltaTime, Iterations);
		break;
	default:
		SetMovementMode(MOVE_Falling);
		break;
	}
}

void UNovaMovementComponent::OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode)
{
	Super::OnMovementModeChanged(PreviousMovementMode, PreviousCustomMode);

	if (MovementMode == MOVE_Falling && PreviousMovementMode == MOVE_Falling)
	{
		FVector WallNormal;
		if (DetectRunnableWall(WallNormal))
		{
			CurrentWallNormal = WallNormal;
			SetMovementMode(MOVE_Custom, CMOVE_WallRun);
		}
	}
}

void UNovaMovementComponent::PhysGrappleSwing(float DeltaTime, int32 Iterations)
{
	if (DeltaTime < MIN_TICK_TIME || !CharacterOwner)
	{
		return;
	}

	const FVector ActorLoc = CharacterOwner->GetActorLocation();
	const FVector ToAnchor = GrappleAnchor - ActorLoc;
	const float Dist = ToAnchor.Size();
	const FVector RopeDir = ToAnchor.GetSafeNormal();

	// Gravity + forward input momentum
	Velocity += FVector(0.0f, 0.0f, GetGravityZ() * 1.15f) * DeltaTime;
	Velocity += Acceleration.GetSafeNormal() * SwingPullAcceleration * 0.45f * DeltaTime;

	// Pendulum tether constraint: strip outward radial velocity beyond rope length
	if (Dist >= GrappleRopeLength)
	{
		const float OutwardSpeed = FVector::DotProduct(Velocity, -RopeDir);
		if (OutwardSpeed > 0.0f)
		{
			Velocity += RopeDir * OutwardSpeed;
		}
		// Slight reel-in for exhilarating anime arc
		Velocity += RopeDir * SwingPullAcceleration * 0.35f * DeltaTime;
	}

	Velocity = Velocity.GetClampedToMaxSize(2600.0f);

	FHitResult Hit(1.0f);
	SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
	if (Hit.IsValidBlockingHit())
	{
		SlideAlongSurface(Velocity * DeltaTime, 1.0f - Hit.Time, Hit.Normal, Hit, true);
		FVector WallNormal;
		if (DetectRunnableWall(WallNormal))
		{
			CurrentWallNormal = WallNormal;
			SetMovementMode(MOVE_Custom, CMOVE_WallRun);
		}
	}
}

void UNovaMovementComponent::PhysWallRun(float DeltaTime, int32 Iterations)
{
	if (DeltaTime < MIN_TICK_TIME || !CharacterOwner)
	{
		return;
	}

	FVector WallNormal;
	if (!DetectRunnableWall(WallNormal))
	{
		SetMovementMode(MOVE_Falling);
		return;
	}

	CurrentWallNormal = WallNormal;
	const FVector Tangent = FVector::CrossProduct(WallNormal, FVector::UpVector).GetSafeNormal();
	const float Side = FVector::DotProduct(Tangent, CharacterOwner->GetActorForwardVector()) >= 0.0f ? 1.0f : -1.0f;
	const FVector RunDir = Tangent * Side;

	const float VerticalVel = FMath::Max(Velocity.Z + GetGravityZ() * WallRunGravityScale * DeltaTime, -140.0f);
	Velocity = RunDir * WallRunSpeed + FVector(0.0f, 0.0f, VerticalVel);

	FHitResult Hit(1.0f);
	SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
	if (Hit.IsValidBlockingHit())
	{
		SetMovementMode(MOVE_Falling);
	}
}

void UNovaMovementComponent::PhysParkourVault(float DeltaTime, int32 Iterations)
{
	// Motion Warping / Anim Montage drives the root displacement during vault;
	// fallback smoothly transitions back to Falling after montage completes.
	if (DeltaTime < MIN_TICK_TIME)
	{
		return;
	}
	SetMovementMode(MOVE_Falling);
}

bool UNovaMovementComponent::DetectRunnableWall(FVector& OutWallNormal) const
{
	if (!CharacterOwner || !GetWorld())
	{
		return false;
	}

	const FVector Start = CharacterOwner->GetActorLocation();
	const FVector Right = CharacterOwner->GetActorRightVector();
	const float TraceDist = 78.0f;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(NovaWallRun), false, CharacterOwner);
	FHitResult Hit;

	if (GetWorld()->LineTraceSingleByChannel(Hit, Start, Start + Right * TraceDist, ECC_Visibility, Params) ||
		GetWorld()->LineTraceSingleByChannel(Hit, Start, Start - Right * TraceDist, ECC_Visibility, Params))
	{
		if (FMath::Abs(Hit.ImpactNormal.Z) < 0.25f)
		{
			OutWallNormal = Hit.ImpactNormal;
			return true;
		}
	}
	return false;
}
