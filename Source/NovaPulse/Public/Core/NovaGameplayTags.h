// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"

/**
 * Centralized native gameplay tags for Nova Pulse.
 * Mirrors Config/DefaultGameplayTags.ini for zero-typo C++ lookup.
 */
struct NOVAPULSE_API FNovaGameplayTags
{
	static const FNovaGameplayTags& Get();
	static void InitializeNativeTags();

	// Characters
	FGameplayTag Character_Esper_Kai;
	FGameplayTag Character_Esper_Sora;
	FGameplayTag Character_Esper_Ren;

	// Traversal abilities
	FGameplayTag Ability_Traversal_GrappleSwing;
	FGameplayTag Ability_Traversal_WallRun;
	FGameplayTag Ability_Traversal_ParkourVault;
	FGameplayTag Ability_Traversal_AirDash;
	FGameplayTag Ability_Traversal_HoverBike;

	// Combat & Esper abilities
	FGameplayTag Ability_Combat_MeleeCombo;
	FGameplayTag Ability_Combat_Dodge;
	FGameplayTag Ability_Esper_Telekinesis;
	FGameplayTag Ability_Esper_Burst;

	// States
	FGameplayTag State_Movement_Swinging;
	FGameplayTag State_Movement_WallRunning;
	FGameplayTag State_Movement_Vaulting;
	FGameplayTag State_Movement_Riding;
	FGameplayTag State_Combat_Attacking;
	FGameplayTag State_Combat_Invulnerable;
	FGameplayTag State_Combat_Staggered;
	FGameplayTag State_Combat_Hitstop;
	FGameplayTag State_World_SafeZone;

	// Districts
	FGameplayTag District_NovaCity_Central;
	FGameplayTag District_NovaCity_Harbor;
	FGameplayTag District_NovaCity_OldTown;
	FGameplayTag District_Chongxiao_Skyline;

	// Quests & Items
	FGameplayTag Quest_Type_Main;
	FGameplayTag Quest_Type_Side;
	FGameplayTag Quest_Type_Anomaly;
	FGameplayTag Item_Category_Weapon;
	FGameplayTag Item_Category_Outfit;
	FGameplayTag Item_Category_VehicleSkin;
	FGameplayTag Item_Category_Gadget;
	FGameplayTag Item_Category_MemoryShard;

private:
	static FNovaGameplayTags GameplayTags;
	bool bInitialized = false;
};
