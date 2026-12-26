// Copyright Nova Pulse Project. All Rights Reserved.

using UnrealBuildTool;
using System.Collections.Generic;

public class NovaPulseEditorTarget : TargetRules
{
	public NovaPulseEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("NovaPulse");

		// Keep compile memory bounded on 16 GB RAM workstations
		bUseUnityBuild = true;
		bUseAdaptiveUnityBuild = true;
		bUsePCHFiles = true;

		GlobalDefinitions.Add("NOVA_SHIPPING_HARDENED=0");
		GlobalDefinitions.Add("NOVA_ALLOW_DEV_MODS=1");
	}
}
