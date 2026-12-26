// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "NovaSecuritySubsystem.generated.h"

/**
 * Runs startup integrity checks (debugger notice, manifest SHA-256 verification,
 * shipping console/mod policy enforcement) and provides safe string sanitization.
 */
UCLASS()
class NOVAPULSE_API UNovaSecuritySubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Security")
	bool RunStartupIntegrityChecks();

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Security")
	bool VerifyContentManifestSHA256(const FString& ManifestRelativePath);

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Security")
	FString SanitizePlayerInput(const FString& RawText, int32 MaxLength = 32) const;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Security")
	bool IsEnvironmentTrusted() const { return bIntegrityOk; }

private:
	bool CheckShippingPolicy() const;
	bool CheckDebuggerAttached() const;

	bool bIntegrityOk = false;
};
