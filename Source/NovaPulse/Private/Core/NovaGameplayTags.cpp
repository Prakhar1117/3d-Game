// Copyright Nova Pulse Project. All Rights Reserved.

#include "Core/NovaGameplayTags.h"
#include "GameplayTagsManager.h"

FNovaGameplayTags FNovaGameplayTags::GameplayTags;

const FNovaGameplayTags& FNovaGameplayTags::Get()
{
	if (!GameplayTags.bInitialized)
	{
		InitializeNativeTags();
	}
	return GameplayTags;
}

void FNovaGameplayTags::InitializeNativeTags()
{
	if (GameplayTags.bInitialized)
	{
		return;
	}

	UGameplayTagsManager& Manager = UGameplayTagsManager::Get();
	auto Register = [&Manager](const TCHAR* Name, const TCHAR* Comment) -> FGameplayTag
	{
		return Manager.AddNativeGameplayTag(FName(Name), FString(Comment));
	};

	GameplayTags.Character_Esper_Kai = Register(TEXT("Character.Esper.Kai"), TEXT("Vanguard katana striker"));
	GameplayTags.Character_Esper_Sora = Register(TEXT("Character.Esper.Sora"), TEXT("Breaker rocket-hammer / hover-bike"));
	GameplayTags.Character_Esper_Ren = Register(TEXT("Character.Esper.Ren"), TEXT("Volt tactician twin-blades"));

	GameplayTags.Ability_Traversal_GrappleSwing = Register(TEXT("Ability.Traversal.GrappleSwing"), TEXT("Skyline tether grapple & pendulum swing"));
	GameplayTags.Ability_Traversal_WallRun = Register(TEXT("Ability.Traversal.WallRun"), TEXT("Vertical & lateral wall run"));
	GameplayTags.Ability_Traversal_ParkourVault = Register(TEXT("Ability.Traversal.ParkourVault"), TEXT("Ledge & obstacle vault"));
	GameplayTags.Ability_Traversal_AirDash = Register(TEXT("Ability.Traversal.AirDash"), TEXT("Zero-stamina aerial impulse dash"));
	GameplayTags.Ability_Traversal_HoverBike = Register(TEXT("Ability.Traversal.HoverBike"), TEXT("Mount/dismount transformable bike"));

	GameplayTags.Ability_Combat_MeleeCombo = Register(TEXT("Ability.Combat.MeleeCombo"), TEXT("3-hit combo chain"));
	GameplayTags.Ability_Combat_Dodge = Register(TEXT("Ability.Combat.Dodge"), TEXT("Invulnerability dodge with afterimage"));
	GameplayTags.Ability_Esper_Telekinesis = Register(TEXT("Ability.Esper.Telekinesis"), TEXT("Grab/throw props or stun anomalies"));
	GameplayTags.Ability_Esper_Burst = Register(TEXT("Ability.Esper.Burst"), TEXT("Signature character ultimate"));

	GameplayTags.State_Movement_Swinging = Register(TEXT("State.Movement.Swinging"), TEXT("Active grapple tether"));
	GameplayTags.State_Movement_WallRunning = Register(TEXT("State.Movement.WallRunning"), TEXT("Active wall run"));
	GameplayTags.State_Movement_Vaulting = Register(TEXT("State.Movement.Vaulting"), TEXT("Active parkour vault"));
	GameplayTags.State_Movement_Riding = Register(TEXT("State.Movement.Riding"), TEXT("Mounted on hover-bike"));
	GameplayTags.State_Combat_Attacking = Register(TEXT("State.Combat.Attacking"), TEXT("In melee attack window"));
	GameplayTags.State_Combat_Invulnerable = Register(TEXT("State.Combat.Invulnerable"), TEXT("I-frame dodge window"));
	GameplayTags.State_Combat_Staggered = Register(TEXT("State.Combat.Staggered"), TEXT("Hitstun state"));
	GameplayTags.State_Combat_Hitstop = Register(TEXT("State.Combat.Hitstop"), TEXT("Anime impact freeze frame"));
	GameplayTags.State_World_SafeZone = Register(TEXT("State.World.SafeZone"), TEXT("Inside interior/shop hub"));

	GameplayTags.District_NovaCity_Central = Register(TEXT("District.NovaCity.Central"), TEXT("High-rise commercial downtown"));
	GameplayTags.District_NovaCity_Harbor = Register(TEXT("District.NovaCity.Harbor"), TEXT("Sun-soaked coastal boardwalk & bay"));
	GameplayTags.District_NovaCity_OldTown = Register(TEXT("District.NovaCity.OldTown"), TEXT("Tea town & shrine alleyways"));
	GameplayTags.District_Chongxiao_Skyline = Register(TEXT("District.Chongxiao.Skyline"), TEXT("Expansion city slot (Chunk 3)"));

	GameplayTags.Quest_Type_Main = Register(TEXT("Quest.Type.Main"), TEXT("Main ACD investigation story"));
	GameplayTags.Quest_Type_Side = Register(TEXT("Quest.Type.Side"), TEXT("Urban odd-jobs & character stories"));
	GameplayTags.Quest_Type_Anomaly = Register(TEXT("Quest.Type.Anomaly"), TEXT("World chaos boss encounters"));

	GameplayTags.Item_Category_Weapon = Register(TEXT("Item.Category.Weapon"), TEXT("Equippable weapons"));
	GameplayTags.Item_Category_Outfit = Register(TEXT("Item.Category.Outfit"), TEXT("Character cosmetics (non-gacha)"));
	GameplayTags.Item_Category_VehicleSkin = Register(TEXT("Item.Category.VehicleSkin"), TEXT("Hover-bike & car cosmetics"));
	GameplayTags.Item_Category_Gadget = Register(TEXT("Item.Category.Gadget"), TEXT("Utility & telekinesis gadgets"));
	GameplayTags.Item_Category_MemoryShard = Register(TEXT("Item.Category.MemoryShard"), TEXT("Exploration collectibles"));

	GameplayTags.bInitialized = true;
}
