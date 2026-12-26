// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NovaTrafficCar.generated.h"

class USceneComponent;
class UStaticMeshComponent;

/**
 * Lightweight ambient traffic vehicle cruising between two urban waypoints.
 * Brings GTA-style street life with minimal CPU/RAM overhead on 16 GB PCs.
 */
UCLASS()
class NOVAPULSE_API ANovaTrafficCar : public AActor
{
	GENERATED_BODY()

public:
	ANovaTrafficCar();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	FVector StartLocation = FVector(-20000.0f, 0.0f, 20.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	FVector EndLocation = FVector(20000.0f, 0.0f, 20.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic", meta = (ClampMin = "100.0"))
	float Speed = 1100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	float StartProgress = 0.0f;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> CabinMesh;

private:
	float Distance = 0.0f;
	float TotalLength = 1.0f;
};
