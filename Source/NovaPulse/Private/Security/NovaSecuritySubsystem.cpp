// Copyright Nova Pulse Project. All Rights Reserved.

#include "Security/NovaSecuritySubsystem.h"
#include "Security/NovaSecuritySettings.h"
#include "Security/NovaCryptoCore.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NovaPulse.h"

#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

bool UNovaSecuritySubsystem::RunStartupIntegrityChecks()
{
	const bool bPolicyOk = CheckShippingPolicy();
	const bool bDebugger = CheckDebuggerAttached();
	const bool bManifestOk = VerifyContentManifestSHA256(TEXT("Data/Manifests/content_manifest.sha256"));

#if UE_BUILD_SHIPPING
	bIntegrityOk = bPolicyOk && !bDebugger && bManifestOk;
#else
	// Allow local debugging inside UE5 Editor / Development builds
	bIntegrityOk = bPolicyOk;
	(void)bDebugger;
	(void)bManifestOk;
#endif

	return bIntegrityOk;
}

bool UNovaSecuritySubsystem::CheckShippingPolicy() const
{
	const UNovaSecuritySettings* Settings = GetDefault<UNovaSecuritySettings>();
	if (!Settings)
	{
		return false;
	}
#if UE_BUILD_SHIPPING
	return Settings->bEnforceSignedPaksInShipping && Settings->bRequireEncryptedSaveEnvelope;
#else
	return true;
#endif
}

bool UNovaSecuritySubsystem::CheckDebuggerAttached() const
{
#if PLATFORM_WINDOWS
	return IsDebuggerPresent() != 0;
#else
	return false;
#endif
}

bool UNovaSecuritySubsystem::VerifyContentManifestSHA256(const FString& ManifestRelativePath)
{
	const std::string RelStd = TCHAR_TO_UTF8(*ManifestRelativePath);
	if (!NovaSecurity::IsSafeRelativeAssetPath(RelStd))
	{
		UE_LOG(LogNovaSecurity, Error, TEXT("Rejected unsafe manifest path: %s"), *ManifestRelativePath);
		return false;
	}

	const FString FullPath = FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / ManifestRelativePath);
	TArray<FString> Lines;
	if (!FFileHelper::LoadFileToStringArray(Lines, *FullPath))
	{
#if UE_BUILD_SHIPPING
		UE_LOG(LogNovaSecurity, Error, TEXT("Missing required content manifest in Shipping build: %s"), *FullPath);
		return false;
#else
		return true;
#endif
	}

	const FString BaseDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir());
	for (const FString& Line : Lines)
	{
		FString Trimmed = Line.TrimStartAndEnd();
		if (Trimmed.IsEmpty() || Trimmed.StartsWith(TEXT("#")))
		{
			continue;
		}

		FString ExpectedHex;
		FString RelFile;
		if (!Trimmed.Split(TEXT("  "), &ExpectedHex, &RelFile))
		{
			UE_LOG(LogNovaSecurity, Error, TEXT("Malformed manifest entry."));
			return false;
		}

		const std::string RelFileStd = TCHAR_TO_UTF8(*RelFile);
		if (!NovaSecurity::IsSafeRelativeAssetPath(RelFileStd))
		{
			UE_LOG(LogNovaSecurity, Error, TEXT("Manifest path traversal blocked: %s"), *RelFile);
			return false;
		}

		const FString TargetPath = FPaths::ConvertRelativePathToFull(BaseDir / RelFile);
		if (!TargetPath.StartsWith(BaseDir))
		{
			return false;
		}

		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *TargetPath))
		{
			return false;
		}

		const NovaSecurity::Digest32 Digest = NovaSecurity::Sha256::Hash(Bytes.GetData(), static_cast<size_t>(Bytes.Num()));
		const std::string ActualHex = NovaSecurity::Sha256::ToHex(Digest);
		const std::string ExpectedStd = TCHAR_TO_UTF8(*ExpectedHex.ToLower());

		if (ActualHex.size() != ExpectedStd.size() ||
			!NovaSecurity::ConstantTimeEqual(
				reinterpret_cast<const uint8_t*>(ActualHex.data()),
				reinterpret_cast<const uint8_t*>(ExpectedStd.data()),
				ActualHex.size()))
		{
			UE_LOG(LogNovaSecurity, Error, TEXT("SHA-256 mismatch detected for %s"), *RelFile);
			return false;
		}
	}

	return true;
}

FString UNovaSecuritySubsystem::SanitizePlayerInput(const FString& RawText, int32 MaxLength) const
{
	const size_t ClampedMax = static_cast<size_t>(FMath::Clamp(MaxLength, 1, 128));
	const std::string Cleaned = NovaSecurity::SanitizeDisplayText(TCHAR_TO_UTF8(*RawText), ClampedMax);
	return FString(UTF8_TO_TCHAR(Cleaned.c_str()));
}
