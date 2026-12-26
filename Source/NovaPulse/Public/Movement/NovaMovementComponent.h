// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "NovaMovementComponent.generated.h"

/** Custom movement modes for Ananta-style stamina-free 3C urban traversal. */
UENUM(BlueprintType)
enum ENovaCustomMovementMode
{
	CMOVE_None         UMETA(DisplayName = "None"),
	CMOVE_GrappleSwing UMETA(DisplayName = "Grapple Swing"),
	CMOVE_WallRun      UMETA(DisplayName = "Wall Run"),
	CMOVE_ParkourVault UMETA(DisplayName = "Parkour Vault"),
	CMOVE_MAX          UMETA(Hidden)
};

/**
 * High-speed urban traversal movement component:
 * - Pendulum grapple swinging between skyscraper anchors
 * - Left/right vertical & lateral wall-running with wall-jump boost
 * - Stamina-free air dash and parkour ledge vaulting
 */
UCLASS()
class NOVAPULSE_API UNovaMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	UNovaMovementComponent();

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Traversal")
	bool TryStartGrappleSwing(const FVector& AnchorWorldLocation);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Traversal")
	void StopGrappleSwing(bool bApplyReleaseLaunchBoost = true);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Traversal")
	bool TryStartAirDash(const FVector& WorldDirection);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Traversal")
	bool TryWallJump();

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Traversal")
	bool IsGrappleSwinging() const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Traversal")
	bool IsWallRunning() const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Traversal")
	FVector GetGrappleAnchorLocation() const { return GrappleAnchor; }

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Grapple")
	float MaxGrappleRange = 6500.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Grapple")
	float SwingPullAcceleration = 1850.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Grapple")
	float SwingReleaseBoostSpeed = 1350.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|WallRun")
	float WallRunSpeed = 960.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|WallRun")
	float WallRunGravityScale = 0.2f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|WallRun")
	float WallJumpLateralSpeed = 680.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|WallRun")
	float WallJumpVerticalSpeed = 760.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Dash")
	float AirDashSpeed = 1550.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Dash")
	float AirDashCooldown = 0.55f;

protected:
	virtual void PhysCustom(float DeltaTime, int32 Iterations) override;
	virtual void OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode) override;

private:
	void PhysGrappleSwing(float DeltaTime, int32 Iterations);
	void PhysWallRun(float DeltaTime, int32 Iterations);
	void PhysParkourVault(float DeltaTime, int32 Iterations);
	bool DetectRunnableWall(FVector& OutWallNormal) const;

	FVector GrappleAnchor = FVector::ZeroVector;
	float GrappleRopeLength = 1200.0f;
	FVector CurrentWallNormal = FVector::ZeroVector;
	double LastAirDashTime = -10.0;
};
