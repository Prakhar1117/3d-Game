// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaTrafficCar.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"

ANovaTrafficCar::ANovaTrafficCar()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

	BodyMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("BodyMesh"));
	BodyMesh->SetupAttachment(Root);
	BodyMesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));

	CabinMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("CabinMesh"));
	CabinMesh->SetupAttachment(Root);
	CabinMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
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
}
