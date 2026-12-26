// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaTrafficCar.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"

namespace
{
	UStaticMeshComponent* MakeNoCollisionPart(AActor* Owner, USceneComponent* Parent, const TCHAR* Name)
	{
		UStaticMeshComponent* Comp = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(Parent);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		return Comp;
	}
}

ANovaTrafficCar::ANovaTrafficCar()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(Root);
	BodyMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

	CabinMesh = MakeNoCollisionPart(this, Root, TEXT("CabinMesh"));
	RoofMesh = MakeNoCollisionPart(this, Root, TEXT("RoofMesh"));
	GrilleMesh = MakeNoCollisionPart(this, Root, TEXT("GrilleMesh"));
	FrontBumperMesh = MakeNoCollisionPart(this, Root, TEXT("FrontBumperMesh"));
	RearBumperMesh = MakeNoCollisionPart(this, Root, TEXT("RearBumperMesh"));
	HeadlightL = MakeNoCollisionPart(this, Root, TEXT("HeadlightL"));
	HeadlightR = MakeNoCollisionPart(this, Root, TEXT("HeadlightR"));
	TaillightL = MakeNoCollisionPart(this, Root, TEXT("TaillightL"));
	TaillightR = MakeNoCollisionPart(this, Root, TEXT("TaillightR"));
	MirrorL = MakeNoCollisionPart(this, Root, TEXT("MirrorL"));
	MirrorR = MakeNoCollisionPart(this, Root, TEXT("MirrorR"));
	PlateRear = MakeNoCollisionPart(this, Root, TEXT("PlateRear"));
	TaxiSign = MakeNoCollisionPart(this, Root, TEXT("TaxiSign"));

	// 4 articulated wheel hubs rotating cleanly around local Y axis (Pitch)
	const FVector WheelOffsets[4] = {
		FVector(142.0f, -94.0f, 36.0f),
		FVector(142.0f,  94.0f, 36.0f),
		FVector(-142.0f, -94.0f, 36.0f),
		FVector(-142.0f,  94.0f, 36.0f),
	};
	const TCHAR* HubNames[4] = { TEXT("WheelHubFL"), TEXT("WheelHubFR"), TEXT("WheelHubRL"), TEXT("WheelHubRR") };
	const TCHAR* TireNames[4] = { TEXT("TireFL"), TEXT("TireFR"), TEXT("TireRL"), TEXT("TireRR") };
	const TCHAR* RimNames[4] = { TEXT("RimFL"), TEXT("RimFR"), TEXT("RimRL"), TEXT("RimRR") };

	WheelHubs.Reserve(4);
	TireMeshes.Reserve(4);
	RimMeshes.Reserve(4);

	for (int32 i = 0; i < 4; ++i)
	{
		USceneComponent* Hub = CreateDefaultSubobject<USceneComponent>(HubNames[i]);
		Hub->SetupAttachment(Root);
		Hub->SetRelativeLocation(WheelOffsets[i]);
		WheelHubs.Add(Hub);

		UStaticMeshComponent* Tire = MakeNoCollisionPart(this, Hub, TireNames[i]);
		Tire->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
		Tire->SetRelativeScale3D(FVector(0.72f, 0.72f, 0.28f));
		TireMeshes.Add(Tire);

		UStaticMeshComponent* Rim = MakeNoCollisionPart(this, Hub, RimNames[i]);
		Rim->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
		const float SideSign = (WheelOffsets[i].Y < 0.0f) ? -1.0f : 1.0f;
		Rim->SetRelativeLocation(FVector(0.0f, SideSign * 2.5f, 0.0f));
		Rim->SetRelativeScale3D(FVector(0.42f, 0.42f, 0.29f));
		RimMeshes.Add(Rim);
	}
}

void ANovaTrafficCar::SetupDetailedVehicle(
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
	bool bUsingCustomBodyMesh)
{
	bIsTaxi = bTaxi;

	if (BodyMesh)
	{
		BodyMesh->SetStaticMesh(BodyMeshAsset ? BodyMeshAsset : CubeAsset);
		if (PaintMat) BodyMesh->SetMaterial(0, PaintMat);
		if (bUsingCustomBodyMesh)
		{
			BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
			BodyMesh->SetRelativeScale3D(FVector(1.0f, 1.0f, 1.0f));
		}
		else
		{
			BodyMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 58.0f));
			BodyMesh->SetRelativeScale3D(FVector(4.55f, 1.92f, 0.72f));
		}
	}

	if (CabinMesh)
	{
		CabinMesh->SetStaticMesh(CabinMeshAsset ? CabinMeshAsset : CubeAsset);
		if (GlassMat) CabinMesh->SetMaterial(0, GlassMat);
		if (bUsingCustomBodyMesh && CabinMeshAsset)
		{
			CabinMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));
			CabinMesh->SetRelativeScale3D(FVector(1.0f, 1.0f, 1.0f));
			if (RoofMesh) RoofMesh->SetVisibility(false);
		}
		else
		{
			CabinMesh->SetRelativeLocation(FVector(-28.0f, 0.0f, 112.0f));
			CabinMesh->SetRelativeScale3D(FVector(2.25f, 1.66f, 0.62f));
			if (RoofMesh)
			{
				RoofMesh->SetVisibility(true);
				RoofMesh->SetStaticMesh(CubeAsset);
				if (PaintMat) RoofMesh->SetMaterial(0, PaintMat);
				RoofMesh->SetRelativeLocation(FVector(-28.0f, 0.0f, 144.0f));
				RoofMesh->SetRelativeScale3D(FVector(2.10f, 1.60f, 0.09f));
			}
		}
	}

	auto ConfigCube = [&](UStaticMeshComponent* Comp, const FVector& Loc, const FVector& Scale, UMaterialInterface* Mat, bool bVisible = true)
	{
		if (!Comp) return;
		Comp->SetVisibility(bVisible);
		if (CubeAsset) Comp->SetStaticMesh(CubeAsset);
		if (Mat) Comp->SetMaterial(0, Mat);
		Comp->SetRelativeLocation(Loc);
		Comp->SetRelativeScale3D(Scale);
	};

	ConfigCube(GrilleMesh, FVector(229.0f, 0.0f, 54.0f), FVector(0.08f, 1.05f, 0.30f), TrimMat);
	ConfigCube(FrontBumperMesh, FVector(234.0f, 0.0f, 34.0f), FVector(0.16f, 1.94f, 0.18f), RimMat);
	ConfigCube(RearBumperMesh, FVector(-234.0f, 0.0f, 36.0f), FVector(0.16f, 1.94f, 0.18f), RimMat);
	ConfigCube(HeadlightL, FVector(228.0f, -66.0f, 66.0f), FVector(0.10f, 0.36f, 0.18f), HeadlightMat);
	ConfigCube(HeadlightR, FVector(228.0f,  66.0f, 66.0f), FVector(0.10f, 0.36f, 0.18f), HeadlightMat);
	ConfigCube(TaillightL, FVector(-228.0f, -66.0f, 68.0f), FVector(0.10f, 0.42f, 0.18f), TaillightMat);
	ConfigCube(TaillightR, FVector(-228.0f,  66.0f, 68.0f), FVector(0.10f, 0.42f, 0.18f), TaillightMat);
	ConfigCube(MirrorL, FVector(72.0f, -104.0f, 98.0f), FVector(0.16f, 0.22f, 0.14f), PaintMat);
	ConfigCube(MirrorR, FVector(72.0f,  104.0f, 98.0f), FVector(0.16f, 0.22f, 0.14f), PaintMat);
	ConfigCube(PlateRear, FVector(-238.0f, 0.0f, 54.0f), FVector(0.05f, 0.46f, 0.18f), PlateMat);
	ConfigCube(TaxiSign, FVector(-15.0f, 0.0f, 160.0f), FVector(0.34f, 0.68f, 0.22f), HeadlightMat, bTaxi);

	for (int32 i = 0; i < 4; ++i)
	{
		if (TireMeshes.IsValidIndex(i) && TireMeshes[i])
		{
			if (CylinderAsset) TireMeshes[i]->SetStaticMesh(CylinderAsset);
			if (TireMat) TireMeshes[i]->SetMaterial(0, TireMat);
		}
		if (RimMeshes.IsValidIndex(i) && RimMeshes[i])
		{
			if (CylinderAsset) RimMeshes[i]->SetStaticMesh(CylinderAsset);
			if (RimMat) RimMeshes[i]->SetMaterial(0, RimMat);
		}
	}
}

void ANovaTrafficCar::BeginPlay()
{
	Super::BeginPlay();

	TotalLength = FMath::Max(100.0f, FVector::Dist(StartLocation, EndLocation));
	Distance = FMath::Clamp(StartProgress, 0.0f, 1.0f) * TotalLength;

	const FVector Dir = (EndLocation - StartLocation).GetSafeNormal();
	if (!Dir.IsNearlyZero())
	{
		SetActorRotation(Dir.Rotation());
	}
	SetActorLocation(FMath::Lerp(StartLocation, EndLocation, Distance / TotalLength));
}

void ANovaTrafficCar::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	Distance += Speed * DeltaSeconds;
	if (Distance >= TotalLength)
	{
		Distance = FMath::Fmod(Distance, TotalLength);
	}
	SetActorLocation(FMath::Lerp(StartLocation, EndLocation, Distance / TotalLength));

	// Spin all 4 wheel hubs proportionally to forward travel speed
	const float AngularDegPerSec = (Speed / FMath::Max(10.0f, WheelRadiusCm)) * (180.0f / PI);
	WheelAngleDeg = FMath::Fmod(WheelAngleDeg - AngularDegPerSec * DeltaSeconds, 360.0f);
	const FRotator SpinRot(WheelAngleDeg, 0.0f, 0.0f);
	for (USceneComponent* Hub : WheelHubs)
	{
		if (Hub)
		{
			Hub->SetRelativeRotation(SpinRot);
		}
	}
}
