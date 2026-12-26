// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaInstancedDetailCluster.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Math/RandomStream.h"

ANovaInstancedDetailCluster::ANovaInstancedDetailCluster()
{
	PrimaryActorTick.bCanEverTick = false;

	HISM = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("HISM"));
	RootComponent = HISM;

	// Zero physics / nav overhead so 100k-1M micro-details run smoothly on 16 GB RAM
	HISM->SetMobility(EComponentMobility::Static);
	HISM->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	HISM->SetGenerateOverlapEvents(false);
	HISM->SetCanEverAffectNavigation(false);
	HISM->CastShadow = false;
	HISM->bAffectDistanceFieldLighting = false;
	HISM->bReceivesDecals = false;
}

void ANovaInstancedDetailCluster::ConfigureCluster(
	UStaticMesh* Mesh,
	UMaterialInterface* Material,
	int32 StartCullDistance,
	int32 EndCullDistance,
	bool bEnableShadows)
{
	if (!HISM)
	{
		return;
	}

	if (Mesh)
	{
		HISM->SetStaticMesh(Mesh);
	}
	if (Material)
	{
		HISM->SetMaterial(0, Material);
	}
	HISM->SetCullDistances(StartCullDistance, EndCullDistance);
	HISM->SetCastShadow(bEnableShadows);
}

void ANovaInstancedDetailCluster::AddInstanceBatch(const TArray<FTransform>& Transforms)
{
	if (!HISM || Transforms.Num() == 0)
	{
		return;
	}

	// Single bulk insert + tree rebuild avoids O(N^2) editor stalls on large batches
	HISM->AddInstances(Transforms, /*bShouldReturnIndices*/ false, /*bWorldSpace*/ true);
}

void ANovaInstancedDetailCluster::PopulateBoxScatter(
	int32 Count,
	FVector BoxMin,
	FVector BoxMax,
	FVector MinScale,
	FVector MaxScale,
	bool bRandomYaw,
	bool bRandomTilt,
	int32 Seed)
{
	if (!HISM || Count <= 0)
	{
		return;
	}

	// Safety cap so accidental typos cannot exhaust a 16 GB PC
	const int32 ClampedCount = FMath::Clamp(Count, 0, 1000000);
	FRandomStream Stream(Seed);

	TArray<FTransform> Batch;
	Batch.Reserve(ClampedCount);

	for (int32 i = 0; i < ClampedCount; ++i)
	{
		const FVector Loc(
			Stream.FRandRange(BoxMin.X, BoxMax.X),
			Stream.FRandRange(BoxMin.Y, BoxMax.Y),
			Stream.FRandRange(BoxMin.Z, BoxMax.Z));

		const FRotator Rot(
			bRandomTilt ? Stream.FRandRange(-14.0f, 14.0f) : 0.0f,
			bRandomYaw ? Stream.FRandRange(0.0f, 360.0f) : 0.0f,
			bRandomTilt ? Stream.FRandRange(-14.0f, 14.0f) : 0.0f);

		const FVector Scale(
			Stream.FRandRange(MinScale.X, MaxScale.X),
			Stream.FRandRange(MinScale.Y, MaxScale.Y),
			Stream.FRandRange(MinScale.Z, MaxScale.Z));

		Batch.Emplace(Rot, Loc, Scale);
	}

	HISM->AddInstances(Batch, /*bShouldReturnIndices*/ false, /*bWorldSpace*/ true);
}

void ANovaInstancedDetailCluster::ClearAllInstances()
{
	if (HISM)
	{
		HISM->ClearInstances();
	}
}

int32 ANovaInstancedDetailCluster::GetInstanceCount() const
{
	return HISM ? HISM->GetInstanceCount() : 0;
}
