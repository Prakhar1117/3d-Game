// Copyright Nova Pulse Project. All Rights Reserved.

#include "Quest/NovaQuestSubsystem.h"
#include "Quest/NovaQuestDataAsset.h"
#include "NovaPulse.h"

bool UNovaQuestSubsystem::StartQuest(UNovaQuestDataAsset* QuestAsset)
{
	if (!QuestAsset || QuestAsset->QuestId.IsNone())
	{
		return false;
	}
	if (ActiveQuests.Contains(QuestAsset->QuestId) || CompletedQuestIds.Contains(QuestAsset->QuestId))
	{
		return false;
	}

	RegisteredAssets.Add(QuestAsset->QuestId, QuestAsset);
	FNovaQuestProgress Progress;
	Progress.QuestId = QuestAsset->QuestId;
	for (const FNovaQuestObjective& Obj : QuestAsset->Objectives)
	{
		Progress.ObjectiveCounts.Add(Obj.ObjectiveId, 0);
	}
	ActiveQuests.Add(QuestAsset->QuestId, Progress);
	OnQuestUpdated.Broadcast(QuestAsset->QuestId);
	UE_LOG(LogNovaPulse, Log, TEXT("Started quest: %s"), *QuestAsset->QuestId.ToString());
	return true;
}

void UNovaQuestSubsystem::ReportObjectiveEvent(FGameplayTag TargetTag, int32 Delta)
{
	if (!TargetTag.IsValid() || Delta <= 0)
	{
		return;
	}

	TArray<FName> NewlyCompleted;
	for (auto& Pair : ActiveQuests)
	{
		UNovaQuestDataAsset* Asset = RegisteredAssets.FindRef(Pair.Key);
		if (!Asset)
		{
			continue;
		}

		bool bAllDone = true;
		bool bChanged = false;
		for (const FNovaQuestObjective& Obj : Asset->Objectives)
		{
			int32& Count = Pair.Value.ObjectiveCounts.FindOrAdd(Obj.ObjectiveId);
			if (Obj.TargetTag == TargetTag && Count < Obj.RequiredCount)
			{
				Count = FMath::Min(Obj.RequiredCount, Count + Delta);
				bChanged = true;
			}
			if (Count < Obj.RequiredCount)
			{
				bAllDone = false;
			}
		}

		if (bChanged)
		{
			OnQuestUpdated.Broadcast(Pair.Key);
		}
		if (bAllDone)
		{
			Pair.Value.bCompleted = true;
			NewlyCompleted.Add(Pair.Key);
		}
	}

	for (const FName& Id : NewlyCompleted)
	{
		ActiveQuests.Remove(Id);
		CompletedQuestIds.Add(Id);
		OnQuestUpdated.Broadcast(Id);
		UE_LOG(LogNovaPulse, Log, TEXT("Completed quest: %s"), *Id.ToString());
	}
}

bool UNovaQuestSubsystem::IsQuestCompleted(FName QuestId) const
{
	return CompletedQuestIds.Contains(QuestId);
}

TArray<FName> UNovaQuestSubsystem::GetActiveQuestIds() const
{
	TArray<FName> Keys;
	ActiveQuests.GetKeys(Keys);
	return Keys;
}

TArray<FName> UNovaQuestSubsystem::GetCompletedQuestIds() const
{
	return CompletedQuestIds.Array();
}

void UNovaQuestSubsystem::RestoreCompletedQuests(const TArray<FName>& QuestIds)
{
	CompletedQuestIds.Empty();
	const int32 MaxRestore = FMath::Min(QuestIds.Num(), 2048);
	for (int32 i = 0; i < MaxRestore; ++i)
	{
		if (!QuestIds[i].IsNone())
		{
			CompletedQuestIds.Add(QuestIds[i]);
		}
	}
}
