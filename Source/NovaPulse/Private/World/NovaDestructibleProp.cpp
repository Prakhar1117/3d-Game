// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaDestructibleProp.h"
#include "Components/StaticMeshComponent.h"

ANovaDestructibleProp::ANovaDestructibleProp()
{
	PrimaryActorTick.bCanEverTick = false;

	PropMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PropMesh"));
	PropMesh->SetSimulatePhysics(true);
	PropMesh->SetCollisionProfileName(TEXT("PhysicsActor"));
	RootComponent = PropMesh;
}

void ANovaDestructibleProp::ApplyUrbanImpact(const FVector& Impulse, float Damage)
{
	if (bIsBroken)
	{
		return;
	}

	if (PropMesh && PropMesh->IsSimulatingPhysics())
	{
		PropMesh->AddImpulse(Impulse, NAME_None, true);
	}

	Health -= FMath::Max(0.0f, Damage);
	if (Health <= 0.0f)
	{
		bIsBroken = true;
		OnPropBroken.Broadcast(this);
		SetLifeSpan(3.0f);
	}
}
