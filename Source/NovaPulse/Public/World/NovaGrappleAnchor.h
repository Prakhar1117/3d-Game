// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NovaGrappleAnchor.generated.h"

class USceneComponent;
class UBillboardComponent;

/**
 * Placeable skyline anchor point for rooftops, neon billboards, cranes, and sky-trains.
 */
UCLASS()
class NOVAPULSE_API ANovaGrappleAnchor : public AActor
{
	GENERATED_BODY()

public:
	ANovaGrappleAnchor();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Grapple")
	bool bEnabled = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|Grapple")
	float PriorityBoost = 0.0f;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<USceneComponent> Root;

#if WITH_EDITORONLY_DATA
	UPROPERTY()
	TObjectPtr<UBillboardComponent> EditorMarker;
#endif
};
