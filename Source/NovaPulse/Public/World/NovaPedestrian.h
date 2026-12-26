// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NovaPedestrian.generated.h"

class USceneComponent;
class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;

/**
 * Lightweight articulated sidewalk pedestrian cruising smoothly between two points.
 * Features hip/shoulder pivot animation (opposite-phase leg & arm swing + walk bob)
 * with near-zero CPU/RAM overhead so 16-30+ citizens run smoothly on 16 GB PCs.
 */
UCLASS()
class NOVAPULSE_API ANovaPedestrian : public AActor
{
	GENERATED_BODY()

public:
	ANovaPedestrian();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Crowd")
	void SetupPedestrianAppearance(
		UStaticMesh* TorsoMeshAsset,
		UStaticMesh* HeadMeshAsset,
		UStaticMesh* HairMeshAsset,
		UStaticMesh* LimbMeshAsset,
		UStaticMesh* CubeAsset,
		UMaterialInterface* JacketMat,
		UMaterialInterface* PantsMat,
		UMaterialInterface* SkinMat,
		UMaterialInterface* HairMat,
		UMaterialInterface* ShoeMat,
		UMaterialInterface* BagMat,
		bool bHasBackpack);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Crowd")
	FVector PointA = FVector(-2000.0f, 1750.0f, 11.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Crowd")
	FVector PointB = FVector(6000.0f, 1750.0f, 11.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Crowd", meta = (ClampMin = "40.0"))
	float WalkSpeed = 145.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Crowd")
	float StartProgress = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Crowd")
	float PhaseOffset = 0.0f;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> BodyPivot;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> TorsoMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> CollarMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> NeckMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HeadMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HairMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BackpackMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> HipL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> HipR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> ShoulderL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> ShoulderR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> LegL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> LegR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BootL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BootR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ArmL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> ArmR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HandL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HandR;

private:
	float WalkCycle = 0.0f;
	float Progress = 0.0f;
	float DirectionSign = 1.0f;
	float PathLength = 100.0f;
};
