// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NovaTrafficCar.generated.h"

class USceneComponent;
class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;

/**
 * Detailed multi-part ambient traffic vehicle cruising between two urban waypoints.
 * Includes sculpted body/cabin hooks, bumpers, grille, plates, mirrors, glowing lights,
 * optional taxi roof sign, and 4 physically spinning wheel hubs with alloy rims.
 */
UCLASS()
class NOVAPULSE_API ANovaTrafficCar : public AActor
{
	GENERATED_BODY()

public:
	ANovaTrafficCar();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/**
	 * Configures meshes and materials for the complete multi-part vehicle from Python or Blueprint.
	 * Pass custom smooth .obj meshes for BodyMeshAsset/CabinMeshAsset when available (fallback to Cube).
	 */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Traffic")
	void SetupDetailedVehicle(
		UStaticMesh* BodyMeshAsset,
		UStaticMesh* CabinMeshAsset,
		UStaticMesh* CubeAsset,
		UStaticMesh* CylinderAsset,
		UMaterialInterface* PaintMat,
		UMaterialInterface* GlassMat,
		UMaterialInterface* TireMat,
		UMaterialInterface* RimMat,
		UMaterialInterface* TrimMat,
		UMaterialInterface* HeadlightMat,
		UMaterialInterface* TaillightMat,
		UMaterialInterface* PlateMat,
		bool bTaxi,
		bool bUsingCustomBodyMesh);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	FVector StartLocation = FVector(-20000.0f, 0.0f, 20.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	FVector EndLocation = FVector(20000.0f, 0.0f, 20.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic", meta = (ClampMin = "100.0"))
	float Speed = 1100.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	float StartProgress = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic")
	bool bIsTaxi = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Traffic", meta = (ClampMin = "10.0"))
	float WheelRadiusCm = 36.0f;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> BodyMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> CabinMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> RoofMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> GrilleMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> FrontBumperMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> RearBumperMesh;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HeadlightL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> HeadlightR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> TaillightL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> TaillightR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> MirrorL;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> MirrorR;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> PlateRear;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> TaxiSign;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TArray<TObjectPtr<USceneComponent>> WheelHubs;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TArray<TObjectPtr<UStaticMeshComponent>> TireMeshes;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TArray<TObjectPtr<UStaticMeshComponent>> RimMeshes;

private:
	float Distance = 0.0f;
	float TotalLength = 1.0f;
	float WheelAngleDeg = 0.0f;
};
