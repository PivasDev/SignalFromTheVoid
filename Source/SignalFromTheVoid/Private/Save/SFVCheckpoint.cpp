#include "SFVCheckpoint.h"

#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Player/SFVCharacter.h"

namespace SFVCheckpoint
{
    bool IsValidSlot(FName Slot)
    {
        const FString Name = Slot.ToString();
        if (Slot.IsNone() || Name.Len() > 48) return false;
        for (const TCHAR C : Name)
            if (!FChar::IsAlnum(C) && C != '_' && C != '-') return false;
        return true;
    }

    struct FPair
    {
        USFVSaveGame* Latest = nullptr;
        FString Next;
        bool bCanWrite = true;
    };

    FPair Inspect(FName Slot)
    {
        FPair Pair;
        const FString Base = TEXT("SFV_") + Slot.ToString();
        Pair.Next = Base + TEXT("_A");
        for (const bool bA : {true, false})
        {
            const FString Path = Base + (bA ? TEXT("_A") : TEXT("_B"));
            if (!UGameplayStatics::DoesSaveGameExist(Path, 0)) continue;
            auto* Save = Cast<USFVSaveGame>(UGameplayStatics::LoadGameFromSlot(Path, 0));
            if (!Save || !Save->IsCompatible())
            {
                // Refuse to overwrite unknown data, even if the other generation can be loaded.
                Pair.bCanWrite = false;
                continue;
            }
            if (!Pair.Latest || Pair.Latest->Revision < Save->Revision)
            {
                Pair.Latest = Save;
                Pair.Next = Base + (bA ? TEXT("_B") : TEXT("_A"));
            }
        }
        return Pair;
    }

    using FParts = TMap<FName, USFVCheckpointPart*>;
    bool Gather(UWorld* World, FParts& Out)
    {
        // This is a rare, explicit operation. No world scan occurs during normal play.
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            TInlineComponentArray<USFVCheckpointPart*> Components(*It);
            for (auto* Part : Components)
            {
                if (!IsValid(Part) || Part->PersistentId.IsNone()) continue;
                if (Out.Contains(Part->PersistentId)) return false;
                Out.Add(Part->PersistentId, Part);
            }
        }
        return true;
    }
}

bool USFVSaveGame::IsCompatible() const
{
    return Schema == CurrentVersion && Revision > 0 && Revision < MAX_int64
        && !Checkpoint.IsNone() && FPackageName::IsValidLongPackageName(Map)
        && !Location.ContainsNaN() && !View.ContainsNaN();
}

FString USFVCheckpointSubsystem::ChapterPath(const UWorld* World)
{
    return UWorld::StripPIEPrefixFromPackageName(World->GetOutermost()->GetName(), World->StreamingLevelsPrefix);
}

bool USFVCheckpointSubsystem::WriteCheckpoint(FName Slot, FName Checkpoint)
{
    if (bBusy || Checkpoint.IsNone() || !SFVCheckpoint::IsValidSlot(Slot)) return false;
    TGuardValue<bool> Guard(bBusy, true);
    auto* PC = GetGameInstance()->GetFirstLocalPlayerController();
    auto* Character = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    if (!Character || !Character->GetCharacterMovement()->IsMovingOnGround()) return false;
    const auto Pair = SFVCheckpoint::Inspect(Slot);
    if (!Pair.bCanWrite) return false;

    auto* Data = NewObject<USFVSaveGame>();
    Data->Schema = USFVSaveGame::CurrentVersion;
    Data->Revision = Pair.Latest ? Pair.Latest->Revision + 1 : 1;
    Data->Map = ChapterPath(PC->GetWorld());
    Data->Checkpoint = Checkpoint;
    Data->Location = Character->GetActorLocation();
    Data->View = PC->GetControlRotation();
    Data->bLight = Character->IsFlashlightOn();
    Data->Facts = GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->Snapshot();
    SFVCheckpoint::FParts Parts;
    if (!Data->IsCompatible() || !SFVCheckpoint::Gather(PC->GetWorld(), Parts)) return false;
    for (const auto& Entry : Parts)
    {
        auto& Record = Data->Parts.Add(Entry.Key);
        if (!Entry.Value->Capture(Record) || !Entry.Value->CanApply(Record)) return false;
    }
    if (!UGameplayStatics::SaveGameToSlot(Data, Pair.Next, 0)) return false;
    const auto* Readback = Cast<USFVSaveGame>(UGameplayStatics::LoadGameFromSlot(Pair.Next, 0));
    return Readback && Readback->IsCompatible() && Readback->Revision == Data->Revision
        && Readback->Map == Data->Map && Readback->Parts.Num() == Data->Parts.Num();
}

USFVSaveGame* USFVCheckpointSubsystem::ReadLatest(FName Slot) const
{
    return SFVCheckpoint::IsValidSlot(Slot) ? SFVCheckpoint::Inspect(Slot).Latest : nullptr;
}

bool USFVCheckpointSubsystem::LoadCheckpoint(FName Slot)
{
    return !bBusy && ApplyCheckpoint(ReadLatest(Slot));
}

bool USFVCheckpointSubsystem::ApplyCheckpoint(const USFVSaveGame* Data)
{
    if (bBusy || !IsValid(Data) || !Data->IsCompatible()) return false;
    TGuardValue<bool> Guard(bBusy, true);
    auto* PC = GetGameInstance()->GetFirstLocalPlayerController();
    auto* Character = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    if (!Character || Data->Map != ChapterPath(PC->GetWorld())) return false;
    SFVCheckpoint::FParts Parts;
    if (!SFVCheckpoint::Gather(PC->GetWorld(), Parts) || Data->Parts.Num() != Parts.Num()) return false;
    for (const auto& Entry : Parts)
    {
        const auto* Record = Data->Parts.Find(Entry.Key);
        if (!Record || !Entry.Value->CanApply(*Record)) return false;
    }

    // Reject invalid state before touching the world. Notify only after all parts have been applied.
    if (!Character->TeleportTo(Data->Location, FRotator(0, Data->View.Yaw, 0))) return false;
    Character->GetCharacterMovement()->StopMovementImmediately();
    Character->SetFlashlightOn(Data->bLight);
    PC->SetControlRotation(Data->View);
    GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>()->Restore(Data->Facts);
    for (const auto& Entry : Parts)
        Entry.Value->ApplyRecord(Data->Parts.FindChecked(Entry.Key));
    for (const auto& Entry : Parts)
        if (IsValid(Entry.Value)) Entry.Value->OnRestored.Broadcast();
    return true;
}
