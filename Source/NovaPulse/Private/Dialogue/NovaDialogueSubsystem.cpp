// Copyright Nova Pulse Project. All Rights Reserved.

#include "Dialogue/NovaDialogueSubsystem.h"

bool UNovaDialogueSubsystem::StartDialogue(UNovaDialogueDataAsset* DialogueAsset)
{
	if (!DialogueAsset || DialogueAsset->Nodes.Num() == 0)
	{
		return false;
	}

	ActiveDialogue = DialogueAsset;
	CurrentNodeId = DialogueAsset->EntryNodeId;
	const FNovaDialogueNode* Node = FindNode(CurrentNodeId);
	if (!Node)
	{
		Node = &DialogueAsset->Nodes[0];
		CurrentNodeId = Node->NodeId;
	}

	OnDialogueNodeChanged.Broadcast(*Node);
	return true;
}

bool UNovaDialogueSubsystem::SelectChoice(int32 ChoiceIndex)
{
	const FNovaDialogueNode* Node = FindNode(CurrentNodeId);
	if (!Node || !Node->Choices.IsValidIndex(ChoiceIndex))
	{
		EndDialogue();
		return false;
	}

	const FName NextId = Node->Choices[ChoiceIndex].NextNodeId;
	if (NextId.IsNone())
	{
		EndDialogue();
		return true;
	}

	CurrentNodeId = NextId;
	if (const FNovaDialogueNode* NextNode = FindNode(CurrentNodeId))
	{
		OnDialogueNodeChanged.Broadcast(*NextNode);
		return true;
	}

	EndDialogue();
	return false;
}

void UNovaDialogueSubsystem::EndDialogue()
{
	ActiveDialogue = nullptr;
	CurrentNodeId = NAME_None;
	OnDialogueEnded.Broadcast();
}

const FNovaDialogueNode* UNovaDialogueSubsystem::FindNode(FName NodeId) const
{
	if (!ActiveDialogue)
	{
		return nullptr;
	}
	return ActiveDialogue->Nodes.FindByPredicate([NodeId](const FNovaDialogueNode& N)
	{
		return N.NodeId == NodeId;
	});
}
