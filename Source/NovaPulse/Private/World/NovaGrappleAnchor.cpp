// Copyright Nova Pulse Project. All Rights Reserved.

#include "World/NovaGrappleAnchor.h"
#include "Components/SceneComponent.h"
#if WITH_EDITORONLY_DATA
#include "Components/BillboardComponent.h"
#endif

ANovaGrappleAnchor::ANovaGrappleAnchor()
{
	PrimaryActorTick.bCanEverTick = false;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;

#if WITH_EDITORONLY_DATA
	EditorMarker = CreateDefaultSubobject<UBillboardComponent>(TEXT("EditorMarker"));
	EditorMarker->SetupAttachment(Root);
#endif
}
