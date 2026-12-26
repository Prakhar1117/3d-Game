// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "NovaHoverBikePawn.generated.h"

class UBoxComponent;
class UStaticMeshComponent;
class USpringArmComponent;
class UCameraComponent;
class ANovaHeroCharacter;

/**
 * Transformable hover-bike vehicle inspired by Ananta's urban traversal.
 * Includes full WASD driving, mouse orbit camera, Shift turbo boost, and V dismount.
 */
UCLASS()
class NOVAPULSE_API ANovaHoverBikePawn : public APawn
{
	GENERATED_BODY()

public:
	ANovaHoverBikePawn();

	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Vehicle")
	void MountRider(ANovaHeroCharacter* Rider, APlayerController* PC);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Vehicle")
	void DismountRider(ANovaHeroCharacter* Rider);

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Vehicle")
	float HoverTargetHeight = 105.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Vehicle")
	float MaxCruiseSpeed = 2800.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Vehicle")
	float BoostMultiplier = 1.6f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Input")
	float MouseSensitivity = 1.6f;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UBoxComponent> CollisionBox;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BikeMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UCameraComponent> FollowCamera;

private:
	FVector CurrentVelocity = FVector::ZeroVector;
	TWeakObjectPtr<ANovaHeroCharacter> CurrentRider;
};
