// Copyright Nova Pulse Project. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Dialogue/NovaDialogueDataAsset.h"
#include "NovaDialogueSubsystem.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnDialogueNodeChanged, const FNovaDialogueNode&, Node);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnDialogueEnded);

/**
 * Executes branching NPC conversations safely, sanitizing player name tokens.
 */
UCLASS()
class NOVAPULSE_API UNovaDialogueSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Dialogue")
	bool StartDialogue(UNovaDialogueDataAsset* DialogueAsset);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Dialogue")
	bool SelectChoice(int32 ChoiceIndex);

	UFUNCTION(BlueprintCallable, Category = "NovaPulse|Dialogue")
	void EndDialogue();

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Dialogue")
	FOnDialogueNodeChanged OnDialogueNodeChanged;

	UPROPERTY(BlueprintAssignable, Category = "NovaPulse|Dialogue")
	FOnDialogueEnded OnDialogueEnded;

private:
	const FNovaDialogueNode* FindNode(FName NodeId) const;

	UPROPERTY()
	TObjectPtr<UNovaDialogueDataAsset> ActiveDialogue;

	FName CurrentNodeId;
};
