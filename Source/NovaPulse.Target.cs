// Copyright Nova Pulse Project. All Rights Reserved.

using UnrealBuildTool;
using System.Collections.Generic;

public class NovaPulseTarget : TargetRules
{
	public NovaPulseTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("NovaPulse");

		// UE 5.9 Shipping builds disable console, exec functions, logging, and checks
		// by default without modifying the Shared build environment on Launcher engines.
		if (Configuration == UnrealTargetConfiguration.Shipping)
		{
			bUseUnityBuild = true;
			bUseAdaptiveUnityBuild = true;
		}
	}
}
