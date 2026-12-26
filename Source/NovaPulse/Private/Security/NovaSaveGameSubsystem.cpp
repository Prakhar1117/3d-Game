// Copyright Nova Pulse Project. All Rights Reserved.

#include "Security/NovaSaveGameSubsystem.h"
#include "Security/NovaCryptoCore.h"
#include "Security/NovaSecuritySettings.h"
#include "Inventory/NovaInventorySubsystem.h"
#include "Serialization/JsonSerializer.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/PlatformFileManager.h"
#include "NovaPulse.h"
#include <array>
#include <random>

#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#include <windows.h>
#include <wincrypt.h>
#include <bcrypt.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif

void UNovaSaveGameSubsystem::InitializeSecureSavePipeline()
{
	LoadOrCreateMasterKey();
}

bool UNovaSaveGameSubsystem::LoadOrCreateMasterKey()
{
	CachedMasterKey.SetNumZeroed(32);
	const FString KeyPath = FPaths::ProjectSavedDir() / TEXT("SaveGames/local_key.bin");

#if PLATFORM_WINDOWS
	TArray<uint8> ProtectedBytes;
	if (FFileHelper::LoadFileToArray(ProtectedBytes, *KeyPath) && ProtectedBytes.Num() > 0)
	{
		DATA_BLOB InBlob{ static_cast<DWORD>(ProtectedBytes.Num()), ProtectedBytes.GetData() };
		DATA_BLOB OutBlob{ 0, nullptr };
		if (CryptUnprotectData(&InBlob, nullptr, nullptr, nullptr, nullptr, CRYPTPROTECT_UI_FORBIDDEN, &OutBlob))
		{
			if (OutBlob.cbData == 32)
			{
				FMemory::Memcpy(CachedMasterKey.GetData(), OutBlob.pbData, 32);
				LocalFree(OutBlob.pbData);
				return true;
			}
			LocalFree(OutBlob.pbData);
		}
	}

	// Generate fresh CSPRNG 256-bit key via Windows BCryptGenRandom
	if (BCryptGenRandom(nullptr, CachedMasterKey.GetData(), 32, BCRYPT_USE_SYSTEM_PREFERRED_RNG) != 0)
	{
		return false;
	}

	DATA_BLOB PlainBlob{ 32, CachedMasterKey.GetData() };
	DATA_BLOB EncryptedBlob{ 0, nullptr };
	if (CryptProtectData(&PlainBlob, L"NovaPulseSaveKey", nullptr, nullptr, nullptr, CRYPTPROTECT_UI_FORBIDDEN, &EncryptedBlob))
	{
		TArray<uint8> ToDisk;
		ToDisk.Append(EncryptedBlob.pbData, EncryptedBlob.cbData);
		LocalFree(EncryptedBlob.pbData);
		FFileHelper::SaveArrayToFile(ToDisk, *KeyPath);
	}
	return true;
#else
	std::random_device Rd;
	for (int32 i = 0; i < 32; ++i)
	{
		CachedMasterKey[i] = static_cast<uint8>(Rd() & 0xFF);
	}
	return true;
#endif
}

FString UNovaSaveGameSubsystem::BuildSafeSlotPath(const FString& SlotName, const FString& Extension) const
{
	const std::string Clean = NovaSecurity::SanitizeDisplayText(TCHAR_TO_UTF8(*SlotName), 24);
	FString SafeName(UTF8_TO_TCHAR(Clean.c_str()));
	SafeName.ReplaceInline(TEXT("."), TEXT(""));
	SafeName.ReplaceInline(TEXT("/"), TEXT(""));
	SafeName.ReplaceInline(TEXT("\\"), TEXT(""));
	if (SafeName.IsEmpty())
	{
		SafeName = TEXT("slot0");
	}
	return FPaths::ProjectSavedDir() / TEXT("SaveGames") / (SafeName + Extension);
}

bool UNovaSaveGameSubsystem::SaveSnapshotToSlot(const FString& SlotName, const FNovaSaveSnapshot& Snapshot)
{
	if (CachedMasterKey.Num() != 32)
	{
		return false;
	}

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	const std::string CleanName = NovaSecurity::SanitizeDisplayText(TCHAR_TO_UTF8(*Snapshot.PlayerName), 24);
	Root->SetStringField(TEXT("playerName"), UTF8_TO_TCHAR(CleanName.c_str()));
	Root->SetNumberField(TEXT("credits"), FMath::Clamp(Snapshot.Credits, 0, 999999999));
	Root->SetNumberField(TEXT("squadSlot"), FMath::Clamp(Snapshot.ActiveSquadSlot, 0, 2));

	TArray<TSharedPtr<FJsonValue>> LocArr;
	LocArr.Add(MakeShared<FJsonValueNumber>(Snapshot.PlayerLocation.X));
	LocArr.Add(MakeShared<FJsonValueNumber>(Snapshot.PlayerLocation.Y));
	LocArr.Add(MakeShared<FJsonValueNumber>(Snapshot.PlayerLocation.Z));
	Root->SetArrayField(TEXT("location"), LocArr);

	TArray<TSharedPtr<FJsonValue>> QuestArr;
	for (const FName& Q : Snapshot.CompletedQuests)
	{
		QuestArr.Add(MakeShared<FJsonValueString>(Q.ToString()));
	}
	Root->SetArrayField(TEXT("completedQuests"), QuestArr);

	TSharedRef<FJsonObject> InvObj = MakeShared<FJsonObject>();
	for (const auto& Pair : Snapshot.Inventory)
	{
		InvObj->SetNumberField(Pair.Key.ToString(), FMath::Clamp(Pair.Value, 0, UNovaInventorySubsystem::MaxItemStackHardCap));
	}
	Root->SetObjectField(TEXT("inventory"), InvObj);

	FString JsonStr;
	TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&JsonStr);
	if (!FJsonSerializer::Serialize(Root, Writer))
	{
		return false;
	}

	FTCHARToUTF8 Utf8(*JsonStr);
	std::vector<uint8_t> Plain(reinterpret_cast<const uint8_t*>(Utf8.Get()),
	                           reinterpret_cast<const uint8_t*>(Utf8.Get()) + Utf8.Length());

	std::array<uint8_t, 32> Key{};
	FMemory::Memcpy(Key.data(), CachedMasterKey.GetData(), 32);

	std::array<uint8_t, 16> Nonce{};
#if PLATFORM_WINDOWS
	BCryptGenRandom(nullptr, Nonce.data(), static_cast<ULONG>(Nonce.size()), BCRYPT_USE_SYSTEM_PREFERRED_RNG);
#else
	std::random_device Rd;
	for (uint8_t& B : Nonce) B = static_cast<uint8_t>(Rd() & 0xFF);
#endif

	const auto Sealed = NovaSecurity::SealSaveEnvelope(Plain, Key, Nonce);
	if (!Sealed.has_value())
	{
		return false;
	}

	const FString TmpPath = BuildSafeSlotPath(SlotName, TEXT(".nvps.tmp"));
	const FString FinalPath = BuildSafeSlotPath(SlotName, TEXT(".nvps"));
	const FString BackupPath = BuildSafeSlotPath(SlotName, TEXT(".nvps.bak"));

	TArray<uint8> OutBytes(Sealed->data(), static_cast<int32>(Sealed->size()));
	if (!FFileHelper::SaveArrayToFile(OutBytes, *TmpPath))
	{
		return false;
	}

	IPlatformFile& PF = FPlatformFileManager::Get().GetPlatformFile();
	if (PF.FileExists(*FinalPath))
	{
		PF.CopyFile(*BackupPath, *FinalPath);
	}
	return PF.MoveFile(*FinalPath, *TmpPath);
}

bool UNovaSaveGameSubsystem::LoadSnapshotFromSlot(const FString& SlotName, FNovaSaveSnapshot& OutSnapshot)
{
	if (CachedMasterKey.Num() != 32)
	{
		return false;
	}

	const UNovaSecuritySettings* Settings = GetDefault<UNovaSecuritySettings>();
	const int64 MaxBytes = static_cast<int64>(Settings ? Settings->MaxAllowedSaveFileSizeKB : 2048) * 1024;

	auto TryLoad = [&](const FString& Path) -> bool
	{
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *Path) || Bytes.Num() == 0 || Bytes.Num() > MaxBytes)
		{
			return false;
		}

		std::array<uint8_t, 32> Key{};
		FMemory::Memcpy(Key.data(), CachedMasterKey.GetData(), 32);

		std::vector<uint8_t> Envelope(Bytes.GetData(), Bytes.GetData() + Bytes.Num());
		const auto PlainOpt = NovaSecurity::OpenSaveEnvelope(Envelope, Key);
		if (!PlainOpt.has_value())
		{
			UE_LOG(LogNovaSecurity, Warning, TEXT("Save envelope integrity check failed for %s"), *Path);
			return false;
		}

		const FString JsonStr(UTF8_TO_TCHAR(std::string(PlainOpt->begin(), PlainOpt->end()).c_str()));
		TSharedPtr<FJsonObject> Root;
		TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonStr);
		if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
		{
			return false;
		}

		OutSnapshot.PlayerName = Root->GetStringField(TEXT("playerName"));
		OutSnapshot.Credits = FMath::Clamp(static_cast<int32>(Root->GetNumberField(TEXT("credits"))), 0, 999999999);
		OutSnapshot.ActiveSquadSlot = FMath::Clamp(static_cast<int32>(Root->GetNumberField(TEXT("squadSlot"))), 0, 2);
		OutSnapshot.CompletedQuests.Empty();
		for (const auto& Val : Root->GetArrayField(TEXT("completedQuests")))
		{
			OutSnapshot.CompletedQuests.Add(FName(*Val->AsString()));
		}
		OutSnapshot.Inventory.Empty();
		const TSharedPtr<FJsonObject>* InvObjPtr = nullptr;
		if (Root->TryGetObjectField(TEXT("inventory"), InvObjPtr) && InvObjPtr && InvObjPtr->IsValid())
		{
			for (const auto& Pair : (*InvObjPtr)->Values)
			{
				const int32 Qty = FMath::Clamp(static_cast<int32>(Pair.Value->AsNumber()), 0, UNovaInventorySubsystem::MaxItemStackHardCap);
				if (Qty > 0)
				{
					OutSnapshot.Inventory.Add(FName(*Pair.Key), Qty);
				}
			}
		}
		return true;
	};

	if (TryLoad(BuildSafeSlotPath(SlotName, TEXT(".nvps"))))
	{
		return true;
	}
	return TryLoad(BuildSafeSlotPath(SlotName, TEXT(".nvps.bak")));
}
