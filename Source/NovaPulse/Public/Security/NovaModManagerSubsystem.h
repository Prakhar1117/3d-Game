// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "NovaModManagerSubsystem.generated.h"

/**
 * Sandboxed data-only modding pipeline:
 * - Disabled by default in Shipping unless explicitly allowlisted
 * - Rejects executable binaries (.dll, .exe, .bat, .ps1, .so)
 * - Rejects path traversal (".."), oversized packs, and invalid SHA-256 hashes
 */
UCLASS()
class NOVAPULSE_API UNovaModManagerSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Mods")
	bool ValidateModDirectory(const FString& ModRelativeDir, FString& OutRejectionReason) const;
};
