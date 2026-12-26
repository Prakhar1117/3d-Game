// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "NovaGameInstance.generated.h"

/**
 * Bootstraps security integrity verification, save system,
 * quest/dialogue subsystems, and hardware scalability profile.
 */
UCLASS()
class NOVAPULSE_API UNovaGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	virtual void Init() override;
	virtual void Shutdown() override;

	UFUNCTION(BlueprintPure, Category = "NovaPulse|Security")
	bool IsIntegrityVerified() const { return bIntegrityVerified; }

private:
	bool bIntegrityVerified = false;
};
