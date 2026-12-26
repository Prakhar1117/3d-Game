// Copyright Nova Pulse Project. All Rights Reserved.

#include "Character/NovaHeroCharacter.h"
#include "Character/NovaCharacterDataAsset.h"
#include "Character/NovaHoverBikePawn.h"
#include "Movement/NovaMovementComponent.h"
#include "AbilitySystem/NovaCombatComponent.h"
#include "Core/NovaPlayerState.h"
#include "Core/NovaGameplayTags.h"
#include "World/NovaGrappleAnchor.h"
#include "World/NovaWorldStreamingSubsystem.h"
#include "Camera/CameraComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "AbilitySystemComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "InputCoreTypes.h"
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
		MoveComp->RotationRate = FRotator(0.0f, 720.0f, 0.0f);
		MoveComp->MaxWalkSpeed = WalkSpeed;
	}

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 460.0f;
	CameraBoom->SocketOffset = FVector(0.0f, 52.0f, 78.0f);
	CameraBoom->bUsePawnControlRotation = true;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 14.0f;
	CameraBoom->bDoCollisionTest = true;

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
		// Immediately lock mouse for smooth GTA-style camera look on Play
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);

		if (!bUseBuiltInControls)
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
	}

	if (SquadRoster.Num() > 0)
	{
		SwitchToSquadSlot(0);
	}
}

void ANovaHeroCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	APlayerController* PC = Cast<APlayerController>(GetController());
	if (bUseBuiltInControls && PC && PC->IsLocalController())
	{
		ProcessDirectControls(PC, DeltaSeconds);
	}

	// Speed-reactive anime FOV boost during sprinting / swinging / dashing
	if (FollowCamera)
	{
		const float SpeedRatio = FMath::Clamp(GetVelocity().Size() / 1900.0f, 0.0f, 1.0f);
		const float TargetFOV = FMath::Lerp(BaseFOV, MaxSpeedFOV, SpeedRatio);
		FollowCamera->SetFieldOfView(FMath::FInterpTo(FollowCamera->FieldOfView, TargetFOV, DeltaSeconds, 6.0f));
	}

	if (PC && PC->IsLocalController())
	{
		bHasLockedAnchor = FindBestGrappleAnchor(CachedBestAnchor);
		DrawGameplayFeedback(DeltaSeconds);
	}
}

void ANovaHeroCharacter::ProcessDirectControls(APlayerController* PC, float DeltaSeconds)
{
	// 1. Mouse look (natural non-inverted: moving mouse UP tilts pitch UP)
	float MouseX = 0.0f;
	float MouseY = 0.0f;
	PC->GetInputMouseDelta(MouseX, MouseY);
	if (FMath::Abs(MouseX) > KINDA_SMALL_NUMBER || FMath::Abs(MouseY) > KINDA_SMALL_NUMBER)
	{
		FRotator ControlRot = PC->GetControlRotation();
		ControlRot.Yaw = FRotator::NormalizeAxis(ControlRot.Yaw + MouseX * MouseSensitivity);
		ControlRot.Pitch = FMath::Clamp(FRotator::NormalizeAxis(ControlRot.Pitch + MouseY * MouseSensitivity), -72.0f, 68.0f);
		ControlRot.Roll = 0.0f;
		PC->SetControlRotation(ControlRot);
	}

	// 2. Camera-relative WASD + Arrow keys movement
	const float ForwardInput =
		((PC->IsInputKeyDown(EKeys::W) || PC->IsInputKeyDown(EKeys::Up)) ? 1.0f : 0.0f) -
		((PC->IsInputKeyDown(EKeys::S) || PC->IsInputKeyDown(EKeys::Down)) ? 1.0f : 0.0f);
	const float RightInput =
		((PC->IsInputKeyDown(EKeys::D) || PC->IsInputKeyDown(EKeys::Right)) ? 1.0f : 0.0f) -
		((PC->IsInputKeyDown(EKeys::A) || PC->IsInputKeyDown(EKeys::Left)) ? 1.0f : 0.0f);

	const FRotator YawRot(0.0f, PC->GetControlRotation().Yaw, 0.0f);
	const FVector Forward = FRotationMatrix(YawRot).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(YawRot).GetUnitAxis(EAxis::Y);
	const FVector MoveDir = (Forward * ForwardInput + Right * RightInput).GetSafeNormal();

	if (UCharacterMovementComponent* MoveComp = GetCharacterMovement())
	{
		const bool bSprinting = PC->IsInputKeyDown(EKeys::LeftShift);
		MoveComp->MaxWalkSpeed = bSprinting ? SprintSpeed : WalkSpeed;
	}

	if (!MoveDir.IsNearlyZero())
	{
		AddMovementInput(MoveDir, 1.0f);
	}

	// 3. Discrete action triggers
	if (PC->WasInputKeyJustPressed(EKeys::SpaceBar))
	{
		Input_JumpStart();
	}
	else if (PC->WasInputKeyJustReleased(EKeys::SpaceBar))
	{
		StopJumping();
	}

	if (PC->WasInputKeyJustPressed(EKeys::E))
	{
		Input_GrappleStart();
	}
	else if (PC->WasInputKeyJustReleased(EKeys::E))
	{
		Input_GrappleEnd();
	}

	if (PC->WasInputKeyJustPressed(EKeys::LeftShift) && GetCharacterMovement() && GetCharacterMovement()->IsFalling())
	{
		Input_AirDash();
	}

	if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))
	{
		Input_MeleeAttack();
	}
	if (PC->WasInputKeyJustPressed(EKeys::Q))
	{
		Input_Telekinesis();
	}
	if (PC->WasInputKeyJustPressed(EKeys::R))
	{
		Input_EsperBurst();
	}
	if (PC->WasInputKeyJustPressed(EKeys::V))
	{
		ToggleHoverBike();
	}
	if (PC->WasInputKeyJustPressed(EKeys::F))
	{
		CycleTimeOfDay();
	}
	if (PC->WasInputKeyJustPressed(EKeys::One))
	{
		SwitchToSquadSlot(0);
	}
	else if (PC->WasInputKeyJustPressed(EKeys::Two))
	{
		SwitchToSquadSlot(1);
	}
	else if (PC->WasInputKeyJustPressed(EKeys::Three))
	{
		SwitchToSquadSlot(2);
	}
}

void ANovaHeroCharacter::DrawGameplayFeedback(float DeltaSeconds)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	// Glowing tether beam while swinging
	if (const UNovaMovementComponent* MoveComp = GetNovaMovementComponent())
	{
		if (MoveComp->IsGrappleSwinging())
		{
			DrawDebugLine(World, GetActorLocation() + FVector(0.0f, 0.0f, 55.0f), MoveComp->GetGrappleAnchorLocation(),
				FColor(20, 220, 255), false, -1.0f, 0, 5.0f);
			DrawDebugSphere(World, MoveComp->GetGrappleAnchorLocation(), 48.0f, 12, FColor(20, 220, 255), false, -1.0f, 0, 3.0f);
		}
		else if (bHasLockedAnchor)
		{
			DrawDebugBox(World, CachedBestAnchor, FVector(52.0f), FQuat(FRotator(45.0f, 45.0f, 0.0f)),
				FColor(20, 220, 255), false, -1.0f, 0, 4.0f);
		}
	}

	// Expanding shockwave / melee arc feedback
	if (ActionFeedbackTimer > 0.0f)
	{
		ActionFeedbackTimer = FMath::Max(0.0f, ActionFeedbackTimer - DeltaSeconds);
		DrawDebugSphere(World, GetActorLocation() + GetActorForwardVector() * 140.0f,
			ActionFeedbackRadius, 16, ActionFeedbackColor, false, -1.0f, 0, 3.5f);
	}

	// Clean fixed-slot HUD line (never spams the screen)
	if (GEngine)
	{
		const FString AgentName = ActiveCharacterData ? ActiveCharacterData->DisplayName.ToString().ToUpper() : TEXT("KAI");
		const float SpeedKmh = GetVelocity().Size() * 0.036f;
		FString TodLabel = TEXT("COASTAL DAY");
		if (const UNovaWorldStreamingSubsystem* Streaming = World->GetSubsystem<UNovaWorldStreamingSubsystem>())
		{
			switch (Streaming->GetCurrentTimeOfDay())
			{
			case ENovaTimeOfDay::CoastalDay: TodLabel = TEXT("COASTAL DAY"); break;
			case ENovaTimeOfDay::GoldenHour: TodLabel = TEXT("GOLDEN HOUR"); break;
			case ENovaTimeOfDay::NeonNight:  TodLabel = TEXT("NEON NIGHT"); break;
			}
		}

		const FString StatusLine = FString::Printf(
			TEXT("NOVA PULSE  |  AGENT: %s  |  SPEED: %.0f km/h  |  %s  |  GRAPPLE: %s"),
			*AgentName, SpeedKmh, *TodLabel, bHasLockedAnchor ? TEXT("LOCKED [E]") : TEXT("AIM AT TOWER"));
		GEngine->AddOnScreenDebugMessage(101, 0.1f, FColor(240, 248, 255), StatusLine);
		GEngine->AddOnScreenDebugMessage(102, 0.1f, FColor(110, 225, 255),
			TEXT("[WASD] Move  [Mouse] Look  [Shift] Sprint/Dash  [Space] Jump  [Hold E] Swing  [LMB] Attack  [Q] Telekinesis  [V] Bike  [1/2/3] Squad  [F] Time"));
	}
}

void ANovaHeroCharacter::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	InitAbilityActorInfo();

	if (APlayerController* PC = Cast<APlayerController>(NewController))
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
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

	if (bUseBuiltInControls)
	{
		return;
	}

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

void ANovaHeroCharacter::ApplySquadAccentToProxies(const FLinearColor& AccentColor)
{
	TArray<UStaticMeshComponent*> StaticMeshes;
	GetComponents<UStaticMeshComponent>(StaticMeshes);
	for (UStaticMeshComponent* SMC : StaticMeshes)
	{
		if (SMC && SMC->GetName().Contains(TEXT("ProxyVisor")))
		{
			if (UMaterialInstanceDynamic* MID = SMC->CreateAndSetMaterialInstanceDynamic(0))
			{
				MID->SetVectorParameterValue(TEXT("Color"), AccentColor);
			}
		}
	}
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
	ApplySquadAccentToProxies(Data->AccentColor);
	SetToonFlashIntensity(0.85f);
	OnSquadCharacterSwitched.Broadcast(SlotIndex, Data);

	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(103, 1.5f, Data->AccentColor.ToFColor(true),
			FString::Printf(TEXT("SWITCHED TO %s (%s)"), *Data->DisplayName.ToString().ToUpper(), *Data->RoleTitle.ToString()));
	}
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
	ActiveHoverBike = World->SpawnActor<ANovaHoverBikePawn>(BikeClass, GetActorLocation() + FVector(0.0f, 0.0f, 40.0f), GetActorRotation(), Params);
	if (ActiveHoverBike)
	{
		ActiveHoverBike->MountRider(this, PC);
	}
}

void ANovaHeroCharacter::CycleTimeOfDay()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}
	if (UNovaWorldStreamingSubsystem* Streaming = World->GetSubsystem<UNovaWorldStreamingSubsystem>())
	{
		const ENovaTimeOfDay Current = Streaming->GetCurrentTimeOfDay();
		const ENovaTimeOfDay Next = (Current == ENovaTimeOfDay::CoastalDay)
			? ENovaTimeOfDay::GoldenHour
			: (Current == ENovaTimeOfDay::GoldenHour ? ENovaTimeOfDay::NeonNight : ENovaTimeOfDay::CoastalDay);
		Streaming->SetTimeOfDayPreset(Next);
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
		ActionFeedbackTimer = 0.2f;
		ActionFeedbackRadius = 90.0f;
		ActionFeedbackColor = FColor(40, 220, 255);
	}
}

void ANovaHeroCharacter::Input_MeleeAttack()
{
	if (CombatComponent)
	{
		CombatComponent->TriggerMeleeCombo();
		ActionFeedbackTimer = 0.16f;
		ActionFeedbackRadius = 120.0f + CombatComponent->GetComboStep() * 25.0f;
		ActionFeedbackColor = FColor(255, 190, 60);
	}
}

void ANovaHeroCharacter::Input_Telekinesis()
{
	if (CombatComponent)
	{
		CombatComponent->TriggerTelekinesisPulse();
		ActionFeedbackTimer = 0.35f;
		ActionFeedbackRadius = 380.0f;
		ActionFeedbackColor = FColor(255, 90, 110);
	}
}

void ANovaHeroCharacter::Input_EsperBurst()
{
	if (CombatComponent)
	{
		CombatComponent->TriggerEsperBurst();
		ActionFeedbackTimer = 0.45f;
		ActionFeedbackRadius = 520.0f;
		ActionFeedbackColor = FColor(255, 220, 40);
	}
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
		if (Align < 0.15f)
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
