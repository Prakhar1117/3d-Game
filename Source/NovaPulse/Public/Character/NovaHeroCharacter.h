// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Character/NovaCharacterBase.h"
#include "InputActionValue.h"
#include "NovaHeroCharacter.generated.h"

class USpringArmComponent;
class UCameraComponent;
class UInputMappingContext;
class UInputAction;
class UNovaCombatComponent;
class UNovaCharacterDataAsset;
class ANovaHoverBikePawn;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnSquadCharacterSwitched, int32, NewSlotIndex, UNovaCharacterDataAsset*, CharacterData);

/**
 * Playable Esper hero supporting Ananta-style seamless 3C traversal,
 * squad character switching (1/2/3 preserving momentum), and transformable hover-bike mounting.
 */
UCLASS()
class NOVAPULSE_API ANovaHeroCharacter : public ANovaCharacterBase
{
	GENERATED_BODY()

public:
	ANovaHeroCharacter(const FObjectInitializer& ObjectInitializer);

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Squad")
	bool SwitchToSquadSlot(int32 SlotIndex);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Vehicle")
	void ToggleHoverBike();

	void ClearActiveHoverBike() { ActiveHoverBike = nullptr; }

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|World")
	void CycleTimeOfDay();

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Squad")
	int32 GetActiveSquadSlot() const { return ActiveSquadSlot; }

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Combat")
	UNovaCombatComponent* GetCombatComponent() const { return CombatComponent; }

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Squad")
	FOnSquadCharacterSwitched OnSquadCharacterSwitched;

protected:
	void Input_Move(const FInputActionValue& Value);
	void Input_Look(const FInputActionValue& Value);
	void Input_JumpStart();
	void Input_GrappleStart();
	void Input_GrappleEnd();
	void Input_AirDash();
	void Input_MeleeAttack();
	void Input_Telekinesis();
	void Input_EsperBurst();
	void Input_SwitchSlot1();
	void Input_SwitchSlot2();
	void Input_SwitchSlot3();

	void ProcessDirectControls(APlayerController* PC, float DeltaSeconds);
	void DrawGameplayFeedback(float DeltaSeconds);
	void InitAbilityActorInfo();
	bool FindBestGrappleAnchor(FVector& OutAnchorLocation) const;
	void ApplySquadAccentToProxies(const FLinearColor& AccentColor);

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "NovaPulse|Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "NovaPulse|Camera")
	TObjectPtr<UCameraComponent> FollowCamera;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "NovaPulse|Combat")
	TObjectPtr<UNovaCombatComponent> CombatComponent;

	// Enhanced Input assets (optional override when bUseBuiltInControls is false)
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	bool bUseBuiltInControls = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Input", meta = (ClampMin = "0.1", ClampMax = "10.0"))
	float MouseSensitivity = 1.6f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> JumpAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> GrappleAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> DashAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> AttackAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> TelekinesisAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> BurstAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> VehicleToggleAction;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> SwitchSlot1Action;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> SwitchSlot2Action;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Input")
	TObjectPtr<UInputAction> SwitchSlot3Action;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Squad")
	TArray<TObjectPtr<UNovaCharacterDataAsset>> SquadRoster;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Camera")
	float BaseFOV = 78.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "NovaPulse|Camera")
	float MaxSpeedFOV = 100.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Movement")
	float WalkSpeed = 680.0f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadWrite, Category = "NovaPulse|Movement")
	float SprintSpeed = 1220.0f;

private:
	int32 ActiveSquadSlot = 0;
	FVector CachedBestAnchor = FVector::ZeroVector;
	bool bHasLockedAnchor = false;
	float ActionFeedbackTimer = 0.0f;
	float ActionFeedbackRadius = 0.0f;
	FColor ActionFeedbackColor = FColor::Cyan;

	UPROPERTY()
	TObjectPtr<ANovaHoverBikePawn> ActiveHoverBike;
};
