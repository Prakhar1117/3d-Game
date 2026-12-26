// Copyright Nova Pulse Project. All Rights Reserved.

#include "Security/NovaModManagerSubsystem.h"
#include "Security/NovaSecuritySettings.h"
#include "Security/NovaCryptoCore.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"

bool UNovaModManagerSubsystem::ValidateModDirectory(const FString& ModRelativeDir, FString& OutRejectionReason) const
{
	const UNovaSecuritySettings* Settings = GetDefault<UNovaSecuritySettings>();
#if UE_BUILD_SHIPPING
	if (!Settings || !Settings->bAllowUserModsInShipping)
	{
		OutRejectionReason = TEXT("User mods are disabled in hardened Shipping builds.");
		return false;
	}
#endif

	const std::string RelStd = TCHAR_TO_UTF8(*ModRelativeDir);
	if (!NovaSecurity::IsSafeRelativeAssetPath(RelStd))
	{
		OutRejectionReason = TEXT("Mod path failed traversal safety check.");
		return false;
	}

	const FString ModsRoot = FPaths::ConvertRelativePathToFull(FPaths::ProjectDir() / TEXT("Mods"));
	const FString ModFullDir = FPaths::ConvertRelativePathToFull(ModsRoot / ModRelativeDir);
	if (!ModFullDir.StartsWith(ModsRoot))
	{
		OutRejectionReason = TEXT("Mod path escaped sandbox root.");
		return false;
	}

	static const TArray<FString> BlockedExtensions = {
		TEXT("dll"), TEXT("exe"), TEXT("bat"), TEXT("cmd"), TEXT("ps1"),
		TEXT("vbs"), TEXT("js"), TEXT("py"), TEXT("sh"), TEXT("msi")
	};

	TArray<FString> Files;
	IFileManager::Get().FindFilesRecursive(Files, *ModFullDir, TEXT("*.*"), true, false);

	int64 TotalBytes = 0;
	const int64 MaxBytes = static_cast<int64>(Settings ? Settings->MaxModArchiveSizeMB : 256) * 1024 * 1024;

	for (const FString& File : Files)
	{
		const FString Ext = FPaths::GetExtension(File).ToLower();
		if (BlockedExtensions.Contains(Ext))
		{
			OutRejectionReason = FString::Printf(TEXT("Blocked executable file type in mod: .%s"), *Ext);
			return false;
		}
		TotalBytes += IFileManager::Get().FileSize(*File);
		if (TotalBytes > MaxBytes)
		{
			OutRejectionReason = TEXT("Mod exceeds configured size limit.");
			return false;
		}
	}

	return true;
}
