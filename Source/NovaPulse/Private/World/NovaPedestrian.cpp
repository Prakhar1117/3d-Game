// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaPedestrian.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"

namespace
{
	UStaticMeshComponent* MakePedPart(AActor* Owner, USceneComponent* Parent, const TCHAR* Name)
	{
		UStaticMeshComponent* Comp = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Comp->SetupAttachment(Parent);
		Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Comp->SetGenerateOverlapEvents(false);
		return Comp;
	}
}

ANovaPedestrian::ANovaPedestrian()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	BodyPivot = CreateDefaultSubobject<USceneComponent>(TEXT("BodyPivot"));
	BodyPivot->SetupAttachment(Root);
	BodyPivot->SetRelativeLocation(FVector(0.0f, 0.0f, 0.0f));

	TorsoMesh = MakePedPart(this, BodyPivot, TEXT("TorsoMesh"));
	TorsoMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 118.0f));
	TorsoMesh->SetRelativeScale3D(FVector(0.24f, 0.38f, 0.54f));

	CollarMesh = MakePedPart(this, BodyPivot, TEXT("CollarMesh"));
	CollarMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 146.0f));
	CollarMesh->SetRelativeScale3D(FVector(0.20f, 0.24f, 0.08f));

	NeckMesh = MakePedPart(this, BodyPivot, TEXT("NeckMesh"));
	NeckMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 152.0f));
	NeckMesh->SetRelativeScale3D(FVector(0.10f, 0.10f, 0.10f));

	HeadMesh = MakePedPart(this, BodyPivot, TEXT("HeadMesh"));
	HeadMesh->SetRelativeLocation(FVector(0.0f, 0.0f, 166.0f));
	HeadMesh->SetRelativeScale3D(FVector(0.21f, 0.19f, 0.24f));

	HairMesh = MakePedPart(this, BodyPivot, TEXT("HairMesh"));
	HairMesh->SetRelativeLocation(FVector(-1.5f, 0.0f, 173.0f));
	HairMesh->SetRelativeScale3D(FVector(0.24f, 0.22f, 0.18f));

	BackpackMesh = MakePedPart(this, BodyPivot, TEXT("BackpackMesh"));
	BackpackMesh->SetRelativeLocation(FVector(-18.0f, 0.0f, 120.0f));
	BackpackMesh->SetRelativeScale3D(FVector(0.18f, 0.28f, 0.36f));

	// Articulated hip & shoulder pivots for realistic opposite-phase walk cycle
	HipL = CreateDefaultSubobject<USceneComponent>(TEXT("HipL"));
	HipL->SetupAttachment(BodyPivot);
	HipL->SetRelativeLocation(FVector(0.0f, -10.5f, 89.0f));

	HipR = CreateDefaultSubobject<USceneComponent>(TEXT("HipR"));
	HipR->SetupAttachment(BodyPivot);
	HipR->SetRelativeLocation(FVector(0.0f, 10.5f, 89.0f));

	LegL = MakePedPart(this, HipL, TEXT("LegL"));
	LegL->SetRelativeLocation(FVector(0.0f, 0.0f, -40.0f));
	LegL->SetRelativeScale3D(FVector(0.15f, 0.16f, 0.78f));

	LegR = MakePedPart(this, HipR, TEXT("LegR"));
	LegR->SetRelativeLocation(FVector(0.0f, 0.0f, -40.0f));
	LegR->SetRelativeScale3D(FVector(0.15f, 0.16f, 0.78f));

	BootL = MakePedPart(this, HipL, TEXT("BootL"));
	BootL->SetRelativeLocation(FVector(5.0f, 0.0f, -82.0f));
	BootL->SetRelativeScale3D(FVector(0.25f, 0.14f, 0.11f));

	BootR = MakePedPart(this, HipR, TEXT("BootR"));
	BootR->SetRelativeLocation(FVector(5.0f, 0.0f, -82.0f));
	BootR->SetRelativeScale3D(FVector(0.25f, 0.14f, 0.11f));

	ShoulderL = CreateDefaultSubobject<USceneComponent>(TEXT("ShoulderL"));
	ShoulderL->SetupAttachment(BodyPivot);
	ShoulderL->SetRelativeLocation(FVector(0.0f, -24.0f, 139.0f));

	ShoulderR = CreateDefaultSubobject<USceneComponent>(TEXT("ShoulderR"));
	ShoulderR->SetupAttachment(BodyPivot);
	ShoulderR->SetRelativeLocation(FVector(0.0f, 24.0f, 139.0f));

	ArmL = MakePedPart(this, ShoulderL, TEXT("ArmL"));
	ArmL->SetRelativeLocation(FVector(0.0f, 0.0f, -28.0f));
	ArmL->SetRelativeScale3D(FVector(0.11f, 0.11f, 0.56f));

	ArmR = MakePedPart(this, ShoulderR, TEXT("ArmR"));
	ArmR->SetRelativeLocation(FVector(0.0f, 0.0f, -28.0f));
	ArmR->SetRelativeScale3D(FVector(0.11f, 0.11f, 0.56f));

	HandL = MakePedPart(this, ShoulderL, TEXT("HandL"));
	HandL->SetRelativeLocation(FVector(0.0f, 0.0f, -59.0f));
	HandL->SetRelativeScale3D(FVector(0.09f, 0.09f, 0.11f));

	HandR = MakePedPart(this, ShoulderR, TEXT("HandR"));
	HandR->SetRelativeLocation(FVector(0.0f, 0.0f, -59.0f));
	HandR->SetRelativeScale3D(FVector(0.09f, 0.09f, 0.11f));
}

void ANovaPedestrian::SetupPedestrianAppearance(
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
	bool bHasBackpack)
{
	auto Apply = [](UStaticMeshComponent* Comp, UStaticMesh* Mesh, UMaterialInterface* Mat)
	{
		if (!Comp) return;
		if (Mesh) Comp->SetStaticMesh(Mesh);
		if (Mat) Comp->SetMaterial(0, Mat);
	};

	Apply(TorsoMesh, TorsoMeshAsset ? TorsoMeshAsset : CubeAsset, JacketMat);
	Apply(CollarMesh, CubeAsset, JacketMat);
	Apply(NeckMesh, LimbMeshAsset ? LimbMeshAsset : CubeAsset, SkinMat);
	Apply(HeadMesh, HeadMeshAsset ? HeadMeshAsset : CubeAsset, SkinMat);
	Apply(HairMesh, HairMeshAsset ? HairMeshAsset : CubeAsset, HairMat);
	Apply(LegL, LimbMeshAsset ? LimbMeshAsset : CubeAsset, PantsMat);
	Apply(LegR, LimbMeshAsset ? LimbMeshAsset : CubeAsset, PantsMat);
	Apply(BootL, CubeAsset, ShoeMat);
	Apply(BootR, CubeAsset, ShoeMat);
	Apply(ArmL, LimbMeshAsset ? LimbMeshAsset : CubeAsset, JacketMat);
	Apply(ArmR, LimbMeshAsset ? LimbMeshAsset : CubeAsset, JacketMat);
	Apply(HandL, HeadMeshAsset ? HeadMeshAsset : CubeAsset, SkinMat);
	Apply(HandR, HeadMeshAsset ? HeadMeshAsset : CubeAsset, SkinMat);

	if (BackpackMesh)
	{
		BackpackMesh->SetVisibility(bHasBackpack);
		Apply(BackpackMesh, CubeAsset, BagMat);
	}
}

void ANovaPedestrian::BeginPlay()
{
	Super::BeginPlay();

	PathLength = FMath::Max(100.0f, FVector::Dist(PointA, PointB));
	Progress = FMath::Clamp(StartProgress, 0.0f, 1.0f);
	WalkCycle = PhaseOffset;

	const FVector Dir = (PointB - PointA).GetSafeNormal();
	if (!Dir.IsNearlyZero())
	{
		SetActorRotation(Dir.Rotation());
	}
	SetActorLocation(FMath::Lerp(PointA, PointB, Progress));
}

void ANovaPedestrian::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const float DeltaProg = (WalkSpeed / PathLength) * DeltaSeconds * DirectionSign;
	Progress += DeltaProg;

	if (Progress >= 1.0f)
	{
		Progress = 1.0f;
		DirectionSign = -1.0f;
	}
	else if (Progress <= 0.0f)
	{
		Progress = 0.0f;
		DirectionSign = 1.0f;
	}

	const FVector Dir = ((DirectionSign > 0.0f) ? (PointB - PointA) : (PointA - PointB)).GetSafeNormal();
	if (!Dir.IsNearlyZero())
	{
		SetActorRotation(Dir.Rotation());
	}
	SetActorLocation(FMath::Lerp(PointA, PointB, Progress));

	// Smooth articulated stride swing & subtle torso bob
	WalkCycle += DeltaSeconds * (WalkSpeed * 0.052f);
	const float Swing = FMath::Sin(WalkCycle);
	const float Bob = FMath::Abs(Swing) * 3.6f;

	if (BodyPivot) BodyPivot->SetRelativeLocation(FVector(0.0f, 0.0f, Bob));
	if (HipL) HipL->SetRelativeRotation(FRotator(Swing * 28.0f, 0.0f, 0.0f));
	if (HipR) HipR->SetRelativeRotation(FRotator(-Swing * 28.0f, 0.0f, 0.0f));
	if (ShoulderL) ShoulderL->SetRelativeRotation(FRotator(-Swing * 24.0f, 0.0f, 0.0f));
	if (ShoulderR) ShoulderR->SetRelativeRotation(FRotator(Swing * 24.0f, 0.0f, 0.0f));
}
