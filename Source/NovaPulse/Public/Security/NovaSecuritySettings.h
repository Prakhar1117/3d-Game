// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "NovaSecuritySettings.generated.h"

/**
 * Security policy read from Config/DefaultGame.ini [/Script/NovaPulse.NovaSecuritySettings].
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "NovaPulse Security"))
class NOVAPULSE_API UNovaSecuritySettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UPROPERTY(Config, EditAnywhere, Category = "Pak Integrity")
	bool bEnforceSignedPaksInShipping = true;

	UPROPERTY(Config, EditAnywhere, Category = "Pak Integrity")
	bool bEnforceManifestHashCheck = true;

	UPROPERTY(Config, EditAnywhere, Category = "Modding")
	bool bAllowUserModsInShipping = false;

	UPROPERTY(Config, EditAnywhere, Category = "Modding", meta = (ClampMin = "1", ClampMax = "2048"))
	int32 MaxModArchiveSizeMB = 256;

	UPROPERTY(Config, EditAnywhere, Category = "Saves", meta = (ClampMin = "64", ClampMax = "8192"))
	int32 MaxAllowedSaveFileSizeKB = 2048;

	UPROPERTY(Config, EditAnywhere, Category = "Saves")
	bool bRequireEncryptedSaveEnvelope = true;
};
