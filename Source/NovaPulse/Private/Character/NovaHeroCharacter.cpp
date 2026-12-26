// Copyright Nova Pulse Project. All Rights Reserved.

#include "Character/NovaHeroCharacter.h"
#include "Character/NovaCharacterDataAsset.h"
#include "Character/NovaHoverBikePawn.h"
#include "Movement/NovaMovementComponent.h"
#include "AbilitySystem/NovaCombatComponent.h"
#include "Core/NovaPlayerState.h"
#include "Core/NovaGameplayTags.h"
#include "World/NovaGrappleAnchor.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "AbilitySystemComponent.h"
#include "EngineUtils.h"
#include "NovaPulse.h"

ANovaHeroCharacter::ANovaHeroCharacter(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		MoveComp->bOrientRotationToMovement = true;
		MoveComp->RotationRate = FRotator(0.0f, 640.0f, 0.0f);
	}

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 420.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 45.0f, 65.0f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 12.0f;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;
	FollowCamera->FieldOfView = BaseFOV;

	CombatComponent = CreateDefaultSubobject<UNovaCombatComponent>(TEXT("CombatComponent"));
}

void ANovaHeroCharacter::BeginPlay()
{
	Super::BeginPlay();

	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			if (DefaultMappingContext)
			{
				Subsystem->AddMappingContext(DefaultMappingContext, 0);
			}
		}
	}

	if (SquadRoster.Num() > 0)
	{
		SwitchToSquadSlot(0);
	}
}

void ANovaHeroCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Speed-reactive anime FOV boost during swinging / sprinting / dashing
	if (FollowCamera)
	{
		const float SpeedRatio = FMath::Clamp(GetVelocity().Size() / 1800.0f, 0.0f, 1.0f);
		const float TargetFOV = FMath::Lerp(BaseFOV, MaxSpeedFOV, SpeedRatio);
		FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView, TargetFOV, DeltaSeconds, 6.0f));
	}
}

void ANovaHeroCharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	InitAbilityActorInfo();
}

void ANovaHeroCharacter::InitAbilityActorInfo()
{
	if (ANovaPlayerState* PS = GetPlayerState<ANovaPlayerState>())
	{
		if (UAbilitySystemComponent* ASC = PS->GetAbilitySystemComponent())
		{
			ASC->InitAbilityActorInfo(PS, this);
		}
	}
}

UAbilitySystemComponent* ANovaHeroCharacter::GetAbilitySystemComponent() const
{
	if (const ANovaPlayerState* PS = GetPlayerState<ANovaPlayerState>())
	{
		return PS->GetAbilitySystemComponent();
	}
	return nullptr;
}

void ANovaHeroCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!EIC)
	{
		return;
	}

	if (MoveAction) EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ANovaHeroCharacter::Input_Move);
	if (LookAction) EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &ANovaHeroCharacter::Input_Look);
	if (JumpAction)
	{
		EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_JumpStart);
		EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &ACharacter::StopJumping);
	}
	if (GrappleAction)
	{
		EIC->BindAction(GrappleAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_GrappleStart);
		EIC->BindAction(GrappleAction, ETriggerEvent::Completed, this, &ANovaHeroCharacter::Input_GrappleEnd);
	}
	if (DashAction) EIC->BindAction(DashAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_AirDash);
	if (AttackAction) EIC->BindAction(AttackAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_MeleeAttack);
	if (TelekinesisAction) EIC->BindAction(TelekinesisAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_Telekinesis);
	if (BurstAction) EIC->BindAction(BurstAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_EsperBurst);
	if (VehicleToggleAction) EIC->BindAction(VehicleToggleAction, ETriggerEvent::Started, this, &ANovaHeroCharacter::ToggleHoverBike);
	if (SwitchSlot1Action) EIC->BindAction(SwitchSlot1Action, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_SwitchSlot1);
	if (SwitchSlot2Action) EIC->BindAction(SwitchSlot2Action, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_SwitchSlot2);
	if (SwitchSlot3Action) EIC->BindAction(SwitchSlot3Action, ETriggerEvent::Started, this, &ANovaHeroCharacter::Input_SwitchSlot3);
}

bool ANovaHeroCharacter::SwitchToSquadSlot(int32 SlotIndex)
{
	if (!SquadRoster.IsValidIndex(SlotIndex) || !SquadRoster[SlotIndex])
	{
		return false;
	}

	ActiveSquadSlot = SlotIndex;
	UNovaCharacterDataAsset* Data = SquadRoster[SlotIndex];
	ApplyCharacterData(Data);
	SetToonFlashIntensity(0.85f);
	OnSquadCharacterSwitched.Broadcast(SlotIndex, Data);

	UE_LOG(LogNovaPulse, Log, TEXT("Switched Esper squad slot to [%d] %s"), SlotIndex, *Data->DisplayName.ToString());
	return true;
}

void ANovaHeroCharacter::ToggleHoverBike()
{
	UWorld* World = GetWorld();
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!World || !PC)
	{
		return;
	}

	if (ActiveHoverBike)
	{
		ActiveHoverBike->DismountRider(this);
		ActiveHoverBike = nullptr;
		return;
	}

	TSubclassOf<ANovaHoverBikePawn> BikeClass = ANovaHoverBikePawn::StaticClass();
	if (ActiveCharacterData && !ActiveCharacterData->UniqueVehicleClass.IsNull())
	{
		if (UClass* LoadedClass = ActiveCharacterData->UniqueVehicleClass.LoadSynchronous())
		{
			BikeClass = LoadedClass;
		}
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	ActiveHoverBike = World->SpawnActor<ANovaHoverBikePawn>(BikeClass, GetActorLocation(), GetActorRotation(), Params);
	if (ActiveHoverBike)
	{
		ActiveHoverBike->MountRider(this, PC);
	}
}

void ANovaHeroCharacter::Input_Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (!Controller)
	{
		return;
	}

	const FRotator YawRot(0.0f, Controller->GetControlRotation().Yaw, 0.0f);
	const FVector Forward = FRotationMatrix(YawRot).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y);

	AddMovementInput(Forward, Axis.Y);
	AddMovementInput(Right, Axis.X);
}

void ANovaHeroCharacter::Input_Look(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void ANovaHeroCharacter::Input_JumpStart()
{
	if (UNovaMovementComponent* MoveComp = GetNovaMovementComponent())
	{
		if (MoveComp->IsWallRunning())
		{
			MoveComp->TryWallJump();
			return;
		}
		if (MoveComp->IsGrappleSwinging())
		{
			MoveComp->StopGrappleSwing(true);
			return;
		}
	}
	Jump();
}

void ANovaHeroCharacter::Input_GrappleStart()
{
	FVector Anchor;
	if (FindBestGrappleAnchor(Anchor))
	{
		if (UNovaMovementComponent* MoveComp = GetNovaMovementComponent())
		{
			MoveComp->TryStartGrappleSwing(Anchor);
		}
	}
}

void ANovaHeroCharacter::Input_GrappleEnd()
{
	if (UNovaMovementComponent* MoveComp = GetNovaMovementComponent())
	{
		MoveComp->StopGrappleSwing(true);
	}
}

void ANovaHeroCharacter::Input_AirDash()
{
	if (UNovaMovementComponent* MoveComp = GetNovaMovementComponent())
	{
		const FVector InputDir = GetLastMovementInputVector().IsNearlyZero() ? GetActorForwardVector() : GetLastMovementInputVector();
		MoveComp->TryStartAirDash(InputDir);
	}
}

void ANovaHeroCharacter::Input_MeleeAttack()
{
	if (CombatComponent) CombatComponent->TriggerMeleeCombo();
}

void ANovaHeroCharacter::Input_Telekinesis()
{
	if (CombatComponent) CombatComponent->TriggerTelekinesisPulse();
}

void ANovaHeroCharacter::Input_EsperBurst()
{
	if (CombatComponent) CombatComponent->TriggerEsperBurst();
}

void ANovaHeroCharacter::Input_SwitchSlot1() { SwitchToSquadSlot(0); }
void ANovaHeroCharacter::Input_SwitchSlot2() { SwitchToSquadSlot(1); }
void ANovaHeroCharacter::Input_SwitchSlot3() { SwitchToSquadSlot(2); }

bool ANovaHeroCharacter::FindBestGrappleAnchor(FVector& OutAnchorLocation) const
{
	UWorld* World = GetWorld();
	if (!World || !FollowCamera)
	{
		return false;
	}

	const FVector Origin = GetActorLocation();
	const FVector CamDir = FollowCamera->GetForwardVector();
	float BestScore = -1.0f;
	bool bFound = false;

	const UNovaMovementComponent* MoveComp = GetNovaMovementComponent();
	const float MaxRange = MoveComp ? MoveComp->MaxGrappleRange : 6500.0f;

	for (TActorIterator<ANovaGrappleAnchor> It(World); It; ++It)
	{
		const FVector AnchorLoc = It->GetActorLocation();
		const FVector Delta = AnchorLoc - Origin;
		const float Dist = Delta.Size();
		if (Dist < 220.0f || Dist > MaxRange || AnchorLoc.Z < Origin.Z - 150.0f)
		{
			continue;
		}
		const float Align = FVector::DotProduct(Delta.GetSafeNormal(), CamDir);
		if (Align < 0.2f)
		{
			continue;
		}
		const float Score = Align * 2.0f - (Dist / MaxRange);
		if (Score > BestScore)
		{
			BestScore = Score;
			OutAnchorLocation = AnchorLoc;
			bFound = true;
		}
	}
	return bFound;
}
