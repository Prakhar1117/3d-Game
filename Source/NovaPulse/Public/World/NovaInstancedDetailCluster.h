// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NovaInstancedDetailCluster.generated.h"

class UHierarchicalInstancedStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;

/**
 * GPU-culled Hierarchical Instanced Static Mesh (HISM) container.
 * Renders tens of thousands to 1,000,000+ tiny micro-details (fallen leaves,
 * grass tufts, sidewalk gravel, litter, roof gravel, balusters, skyline lights)
 * inside a single Actor with minimal RAM and draw calls on 16 GB PCs.
 */
UCLASS()
class NOVAPULSE_API ANovaInstancedDetailCluster : public AActor
{
	GENERATED_BODY()

public:
	ANovaInstancedDetailCluster();

	/** Configures mesh, material, cull distance, and shadow casting. */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Instancing")
	void ConfigureCluster(
		UStaticMesh* Mesh,
		UMaterialInterface* Material,
		int32 StartCullDistance = 6000,
		int32 EndCullDistance = 22000,
		bool bEnableShadows = false);

	/** Adds a batch of world-space transforms in one call (fast HISM tree build). */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Instancing")
	void AddInstanceBatch(const TArray<FTransform>& Transforms);

	/**
	 * Generates Count instances natively in C++ inside a world-space box (milliseconds even for 100k+).
	 * Much faster and lower-memory than building Transform arrays in Python.
	 */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Instancing")
	void PopulateBoxScatter(
		int32 Count,
		FVector BoxMin,
		FVector BoxMax,
		FVector MinScale,
		FVector MaxScale,
		bool bRandomYaw,
		bool bRandomTilt,
		int32 Seed);

	/** Removes all instances currently stored in this cluster. */
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Instancing")
	void ClearAllInstances();

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Instancing")
	int32 GetInstanceCount() const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Instancing")
	UHierarchicalInstancedStaticMeshComponent* GetHISM() const { return HISM; }

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> HISM;
};
