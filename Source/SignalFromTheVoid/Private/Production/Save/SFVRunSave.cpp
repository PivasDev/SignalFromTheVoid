#include "SFVRunSave.h"

#include "Components/CapsuleComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Crc.h"
#include "Misc/Paths.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Player/SFVOperator.h"
#include "Production/SFVProductionMode.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace SFVRun
{
    constexpr uint32 Magic = 0x52564653; // SFVR
    constexpr int32 MaxPayload = 4 * 1024 * 1024;
    constexpr int32 HeaderSize = 4 * sizeof(uint32);

    bool ResolveSlot(FName Slot, FName ChapterId, FString& OutBase)
    {
        const FString Name = Slot.ToString();
        if (Slot.IsNone() || Name.Len() > 48) return false;
        for (const TCHAR C : Name)
            if (!FChar::IsAlnum(C) && C != '_' && C != '-') return false;

        // A distinct root cannot be constructed from any legacy SFV_ or SFV_Production_ slot.
        // Existing Lab names (including custom Ch01_* names) keep their original paths.
        OutBase = ChapterId == TEXT("Ch01") ? TEXT("SFVCh01_") : TEXT("SFV_Production_");
        OutBase += Slot == TEXT("Quick") ? TEXT("Quick") : Name;
        return true;
    }

    // Validate the envelope before UE attempts to construct or deserialize a save object.
    USFVRunSave* Decode(TArray<uint8>& Bytes, uint32 Version, uint32 PriorSchemas)
    {
        if (Bytes.Num() <= HeaderSize || Bytes.Num() > HeaderSize + MaxPayload) return nullptr;
        uint32 Tag, Schema, Checksum;
        int32 Size;
        FMemoryReader Reader(Bytes, true);
        Reader << Tag << Schema << Size << Checksum;
        // A newer schema wraps around and is refused together with those older than the claimed range.
        if (Reader.IsError() || Tag != Magic || Version - Schema > PriorSchemas || Size != Bytes.Num() - HeaderSize
            || Checksum != FCrc::MemCrc32(Bytes.GetData() + HeaderSize, Size)) return nullptr;
        Bytes.RemoveAt(0, HeaderSize, EAllowShrinking::No);
        auto* Data = Cast<USFVRunSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
        if (Data) Data->Schema = Schema;
        return Data;
    }

    bool ReadBytes(const FString& Slot, TArray<uint8>& Bytes)
    {
#if PLATFORM_WINDOWS
        // UE's generic Windows save backend reads the entire file upfront.
        // Inspect its actual open handle before allocating a buffer.
        const FString Path = FPaths::ProjectSavedDir() / TEXT("SaveGames") / (Slot + TEXT(".sav"));
        TUniquePtr<FArchive> Reader(IFileManager::Get().CreateFileReader(*Path));
        if (!Reader) return false;
        const int64 Size = Reader->TotalSize();
        if (Size <= HeaderSize || Size > HeaderSize + MaxPayload) return false;
        Bytes.SetNumUninitialized(int32(Size));
        Reader->Serialize(Bytes.GetData(), Size);
        return !Reader->IsError() && Reader->Close();
#else
        return UGameplayStatics::LoadDataFromSlot(Bytes, Slot, 0);
#endif
    }

    bool Store(USFVRunSave* Data, const FString& File, uint32 Version)
    {
        TArray<uint8> Payload;
        if (!UGameplayStatics::SaveGameToMemory(Data, Payload) || Payload.IsEmpty() || Payload.Num() > MaxPayload)
            return false;
        TArray<uint8> Bytes;
        FMemoryWriter Writer(Bytes, true);
        uint32 Tag = Magic, Schema = Version, Checksum = FCrc::MemCrc32(Payload.GetData(), Payload.Num());
        int32 Size = Payload.Num();
        Writer << Tag << Schema << Size << Checksum;
        Bytes.Append(Payload);
        if (Writer.IsError() || !UGameplayStatics::SaveDataToSlot(Bytes, File, 0)) return false;
        TArray<uint8> Readback;
        return ReadBytes(File, Readback) && Readback == Bytes;
    }

    struct FContext
    {
        const ASFVProductionMode* Mode = nullptr;
        APlayerController* Controller = nullptr;
        ASFVExplorer* Player = nullptr;
        USFVNarrativeSubsystem* Story = nullptr;
        FName ChapterId;
        FString SlotBase;
        FString Map;
        TMap<FName, USFVCheckpointPart*> Parts;

        bool Gather(UGameInstance* Instance, FName Slot)
        {
            UWorld* World = Instance->GetWorld();
            Mode = World ? World->GetAuthGameMode<ASFVProductionMode>() : nullptr;
            if (!Mode || Mode->ChapterId.IsNone() || !ResolveSlot(Slot, Mode->ChapterId, SlotBase)) return false;
            Controller = Instance->GetFirstLocalPlayerController();
            Player = Controller ? Controller->GetPawn<ASFVExplorer>() : nullptr;
            Story = Instance->GetSubsystem<USFVNarrativeSubsystem>();
            if (!Player || !Story || Player->IsCrouched() || Player->GetCharacterMovement()->bWantsToCrouch
                || !Player->GetCharacterMovement()->IsMovingOnGround()) return false;
            ChapterId = Mode->ChapterId;
            Map = UWorld::StripPIEPrefixFromPackageName(World->GetOutermost()->GetName(), World->StreamingLevelsPrefix);
            for (TActorIterator<AActor> It(World); It; ++It)
            {
                TInlineComponentArray<USFVCheckpointPart*> Components(*It);
                for (auto* Part : Components)
                {
                    if (!IsValid(Part) || Part->PersistentId.IsNone() || Parts.Contains(Part->PersistentId))
                        return false;
                    Parts.Add(Part->PersistentId, Part);
                }
            }
            return true;
        }

        bool Matches(const USFVRunSave* Data) const
        {
            if (!Data || Data->Revision <= 0 || Data->ChapterId != ChapterId || Data->Map != Map
                || Data->Location.ContainsNaN() || Data->View.ContainsNaN()
                || !FMath::IsWithinInclusive(Data->Stamina, 0.f, 1.f) || Data->Parts.Num() != Parts.Num())
                return false;
            TSet<FName> Seen;
            for (const FName Fact : Data->Facts)
            {
                if (Fact.IsNone() || Seen.Contains(Fact)) return false;
                Seen.Add(Fact);
            }
            for (const auto& Entry : Parts)
            {
                const auto* Record = Data->Parts.Find(Entry.Key);
                if (!Record || !Entry.Value->CanApply(*Record)) return false;
            }
            return Mode->ValidateCheckpoint(*Data);
        }

        bool CanRestore(const USFVRunSave& Data) const
        {
            for (const auto& Entry : Parts)
                if (!Entry.Value->CanRestoreAt(Data.Parts.FindChecked(Entry.Key), Data.Location, Player)) return false;
            return CanStandAt(Data.Location, true);
        }

        bool CanStandAt(const FVector& Location, bool bRestoring = false) const
        {
            const auto* Capsule = Player->GetCapsuleComponent();
            FCollisionQueryParams Query(SCENE_QUERY_STAT(SFVRunSave), false, Player);
            if (bRestoring)
            {
                for (const auto& Entry : Parts)
                    if (const auto* Collider = Entry.Value->RestoredCollider()) Query.AddIgnoredComponent(Collider);
            }
            const FCollisionResponseParams Response(Capsule->GetCollisionResponseToChannels());
            if (Player->GetWorld()->OverlapBlockingTestByChannel(Location, FQuat::Identity,
                Capsule->GetCollisionObjectType(), Capsule->GetCollisionShape(), Query, Response)) return false;
            const float MaxDistance = UCharacterMovementComponent::MAX_FLOOR_DIST + .5f;
            const auto* Movement = Player->GetCharacterMovement();
            if (bRestoring && Query.GetIgnoredComponents().Num() > 0)
            {
                // FindFloor cannot ignore the current leaf over a saved open threshold.
                FHitResult Floor;
                return Player->GetWorld()->SweepSingleByChannel(Floor, Location, Location - FVector(0,0,MaxDistance),
                    FQuat::Identity, Capsule->GetCollisionObjectType(), Capsule->GetCollisionShape(), Query, Response)
                    && Movement->IsWalkable(Floor);
            }
            FFindFloorResult Ground;
            Movement->FindFloor(Location, Ground, false);
            return Ground.IsWalkableFloor() && Ground.GetDistanceToFloor() <= MaxDistance;
        }
    };

    struct FGenerations
    {
        USFVRunSave* Latest = nullptr;
        FString Next;
        int64 HighestRevision = 0;
        bool bCanWrite = true;

        explicit FGenerations(const FContext& Context)
        {
            const FString& Base = Context.SlotBase;
            Next = Base + TEXT("_A");
            for (const bool bA : {true, false})
            {
                const FString File = Base + (bA ? TEXT("_A") : TEXT("_B"));
                if (!UGameplayStatics::DoesSaveGameExist(File, 0)) continue;
                TArray<uint8> Bytes;
                const uint32 Schema = Context.Mode->CheckpointSchema();
                auto* Data = ReadBytes(File, Bytes) ? Decode(Bytes, Schema, Context.Mode->PriorSchemas) : nullptr;
                if (Data && Data->ChapterId == Context.ChapterId && Data->Map == Context.Map
                    && (Data->Schema != Schema || Data->Parts.Num() < Context.Parts.Num()))
                    Context.Mode->UpgradeCheckpoint(*Data);
                if (!Context.Matches(Data))
                {
                    // The other copy may be readable. Do not overwrite an unknown or damaged generation.
                    bCanWrite = false;
                    continue;
                }
                // Protect the newest reachable spawn. If both are obstructed,
                // retain the newest valid file until the obstruction clears.
                const FString Other = Base + (bA ? TEXT("_B") : TEXT("_A"));
                if (HighestRevision < Data->Revision)
                {
                    HighestRevision = Data->Revision;
                    if (!Latest) Next = Other;
                }
                if ((!Latest || Latest->Revision < Data->Revision) && Context.CanRestore(*Data))
                {
                    Latest = Data;
                    Next = Other;
                }
            }
        }
    };
}

bool USFVRunSaves::Write(FName Slot)
{
    if (bBusy) return false;
    TGuardValue<bool> Guard(bBusy, true);
    SFVRun::FContext Context;
    if (!Context.Gather(GetGameInstance(), Slot)) return false;
    // The first input frame has an active target but zero elapsed hold time.
    if (const auto* Operator = Cast<ASFVOperator>(Context.Controller); Operator && Operator->IsHoldingUse())
        return false;
    if (!Context.CanStandAt(Context.Player->GetActorLocation())) return false;
    const SFVRun::FGenerations Pair(Context);
    if (!Pair.bCanWrite || Pair.HighestRevision == MAX_int64) return false;

    auto* Data = NewObject<USFVRunSave>();
    Data->Revision = Pair.HighestRevision + 1;
    Data->ChapterId = Context.ChapterId;
    Data->Map = Context.Map;
    Data->Location = Context.Player->GetActorLocation();
    Data->View = Context.Controller->GetControlRotation();
    Data->Stamina = Context.Player->GetStamina();
    Data->bExhausted = Context.Player->IsExhausted();
    Data->Facts = Context.Story->Snapshot();
    for (const auto& Entry : Context.Parts)
        if (!Entry.Value->Capture(Data->Parts.Add(Entry.Key))) return false;
    return Context.Matches(Data) && Context.CanRestore(*Data)
        && SFVRun::Store(Data, Pair.Next, Context.Mode->CheckpointSchema());
}

bool USFVRunSaves::Read(FName Slot)
{
    if (bBusy) return false;
    TGuardValue<bool> Guard(bBusy, true);
    SFVRun::FContext Context;
    if (!Context.Gather(GetGameInstance(), Slot)) return false;
    const SFVRun::FGenerations Pair(Context);
    const auto* Data = Pair.Latest;
    // CanRestore has validated the entire future pose. Defer the pawn's floor query until
    // every leaf is in place, otherwise a closed leaf over an open threshold causes Falling.
    if (!Data || !Context.Player->SetActorLocationAndRotation(Data->Location, FRotator(0, Data->View.Yaw, 0),
        false, nullptr, ETeleportType::TeleportPhysics)) return false;

    // A rejected read keeps the current action. Once committed, only a fresh Started event can begin a hold.
    if (auto* Operator = Cast<ASFVOperator>(Context.Controller)) Operator->CancelUse();
    Context.Player->GetCharacterMovement()->StopMovementImmediately();
    Context.Controller->SetControlRotation(Data->View);
    Context.Player->RestoreStamina(Data->Stamina, Data->bExhausted);
    Context.Story->Restore(Data->Facts);
    for (const auto& Entry : Context.Parts)
        Entry.Value->ApplyRecord(Data->Parts.FindChecked(Entry.Key));
    Context.Player->TeleportSucceeded(false);
    for (const auto& Entry : Context.Parts)
        if (IsValid(Entry.Value)) Entry.Value->OnRestored.Broadcast();
    return true;
}
