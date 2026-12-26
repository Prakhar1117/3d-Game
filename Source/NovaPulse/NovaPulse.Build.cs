// Copyright Nova Pulse Project. All Rights Reserved.

using UnrealBuildTool;

public class NovaPulse : ModuleRules
{
	public NovaPulse(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		IWYUSupport = IWYUSupport.Full;

		PublicIncludePaths.AddRange(new string[]
		{
			ModuleDirectory + "/Public"
		});

		PrivateIncludePaths.AddRange(new string[]
		{
			ModuleDirectory + "/Private"
		});

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"EnhancedInput",
			"GameplayAbilities",
			"GameplayTags",
			"GameplayTasks",
			"MotionWarping",
			"ChaosVehicles",
			"PhysicsCore",
			"Niagara",
			"UMG",
			"CommonUI",
			"DeveloperSettings",
			"AIModule",
			"NavigationSystem"
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"Slate",
			"SlateCore",
			"AssetRegistry",
			"PakFile",
			"Json",
			"JsonUtilities",
			"RenderCore",
			"RHI",
			"NetCore"
		});

		if (Target.Platform == UnrealTargetPlatform.Win64)
		{
			// Windows DPAPI (crypt32.lib) for hardware/user-scoped local save key wrapping
			PublicSystemLibraries.Add("crypt32.lib");
			PublicSystemLibraries.Add("bcrypt.lib");
		}
	}
}
