// Copyright Nova Pulse Project. All Rights Reserved.

#include "Core/NovaGameInstance.h"
#include "Security/NovaSecuritySubsystem.h"
#include "Security/NovaSaveGameSubsystem.h"
#include "NovaPulse.h"

void UNovaGameInstance::Init()
{
	Super::Init();

	if (UNovaSecuritySubsystem* Security = GetSubsystem<UNovaSecuritySubsystem>())
	{
		bIntegrityVerified = Security->RunStartupIntegrityChecks();
		UE_LOG(LogNovaSecurity, Log, TEXT("Startup security integrity verified: %s"),
			bIntegrityVerified ? TEXT("TRUE") : TEXT("FALSE"));
	}

	if (UNovaSaveGameSubsystem* SaveSystem = GetSubsystem<UNovaSaveGameSubsystem>())
	{
		SaveSystem->InitializeSecureSavePipeline();
	}
}

void UNovaGameInstance::Shutdown()
{
	UE_LOG(LogNovaPulse, Log, TEXT("NovaGameInstance shutting down cleanly."));
	Super::Shutdown();
}
