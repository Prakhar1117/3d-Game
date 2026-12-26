// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "NovaSaveGameSubsystem.generated.h"

USTRUCT(BlueprintType)
struct FNovaSaveSnapshot
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite)
	FString PlayerName = TEXT("Captain");

	UPROPERTY(BlueprintReadWrite)
	int32 Credits = 0;

	UPROPERTY(BlueprintReadWrite)
	int32 ActiveSquadSlot = 0;

	UPROPERTY(BlueprintReadWrite)
	FVector PlayerLocation = FVector::ZeroVector;

	UPROPERTY(BlueprintReadWrite)
	TArray<FName> CompletedQuests;

	UPROPERTY(BlueprintReadWrite)
	TMap<FName, int32> Inventory;
};

/**
 * Authenticated, encrypted local save pipeline:
 * - HMAC-SHA256 + keystream envelope (NovaCryptoCore)
 * - Windows DPAPI (CryptProtectData) key wrapping on Win64
 * - Atomic write-then-rename (.tmp -> .sav) + backup fallback
 * - Strict bounds validation on load
 */
UCLASS()
class NOVAPULSE_API UNovaSaveGameSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	void InitializeSecureSavePipeline();

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Save")
	bool SaveSnapshotToSlot(const FString& SlotName, const FNovaSaveSnapshot& Snapshot);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Save")
	bool LoadSnapshotFromSlot(const FString& SlotName, FNovaSaveSnapshot& OutSnapshot);

private:
	bool LoadOrCreateMasterKey();
	FString BuildSafeSlotPath(const FString& SlotName, const FString& Extension) const;

	TArray<uint8> CachedMasterKey;
};
