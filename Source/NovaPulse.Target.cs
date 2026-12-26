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

		// Windows Shipping hardening
		if (Configuration == UnrealTargetConfiguration.Shipping)
		{
			bUseLoggingInShipping = false;
			bUseChecksInShipping = false;
			bUseExecFunctionsInShipping = false;
			bAllowConsoleInShipping = false;
			bUseUnityBuild = true;
			bUseAdaptiveUnityBuild = true;

			// Enable MSVC Control Flow Guard / Spectre-safe mitigation where supported
			if (Target.Platform == UnrealTargetPlatform.Win64)
			{
				GlobalDefinitions.Add("NOVA_SHIPPING_HARDENED=1");
				GlobalDefinitions.Add("NOVA_ALLOW_DEV_MODS=0");
			}
		}
		else
		{
			GlobalDefinitions.Add("NOVA_SHIPPING_HARDENED=0");
			GlobalDefinitions.Add("NOVA_ALLOW_DEV_MODS=1");
		}
	}
}
