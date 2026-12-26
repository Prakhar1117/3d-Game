// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NovaDestructibleProp.generated.h"

class UStaticMeshComponent;
class UNiagaraSystem;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnUrbanPropBroken, ANovaDestructibleProp*, Prop);

/**
 * Interactive urban street prop (vending machine, cone, crate, signal drone)
 * that reacts to melee strikes and telekinesis impulses like Ananta's interactive city.
 */
UCLASS()
class NOVAPULSE_API ANovaDestructibleProp : public AActor
{
	GENERATED_BODY()

public:
	ANovaDestructibleProp();

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|World")
	void ApplyUrbanImpact(const FVector& Impulse, float Damage);

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|World")
	FOnUrbanPropBroken OnPropBroken;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|World")
	float Health = 50.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "NovaPulse|World")
	int32 EnergyDropAmount = 12;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|VFX")
	TSoftObjectPtr<UNiagaraSystem> ShatterVFX;

protected:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Components")
	TObjectPtr<UStaticMeshComponent> PropMesh;

private:
	bool bIsBroken = false;
};
