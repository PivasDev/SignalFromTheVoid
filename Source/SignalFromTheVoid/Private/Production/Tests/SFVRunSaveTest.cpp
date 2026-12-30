#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"
#include "Misc/Crc.h"
#include "Misc/ScopeExit.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Production/Player/SFVExplorer.h"
#include "Production/Save/SFVRunSave.h"
#include "Production/SFVProductionMode.h"
#include "Tests/AutomationCommon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVRunSaveTest, "SFV.Production.Saves",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVRunSaveTest::RunTest(const FString& Parameters)
{
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* PC = World ? World->GetFirstPlayerController() : nullptr;
    auto* Player = PC ? PC->GetPawn<ASFVExplorer>() : nullptr;
    if (!TestNotNull(TEXT("Production explorer"), Player)) return false;
    auto* Movement = Player->GetCharacterMovement();
    if (!TestTrue(TEXT("Standing on the test floor"), Movement->IsMovingOnGround()
        && !Player->IsCrouched() && !Movement->bWantsToCrouch)) return false;

    auto* Saves = World->GetGameInstance()->GetSubsystem<USFVRunSaves>();
    auto* Story = World->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    const FName Slot(*FGuid::NewGuid().ToString(EGuidFormats::Digits));
    const FString Base = TEXT("SFV_Production_") + Slot.ToString();
    const FString A = Base + TEXT("_A"), B = Base + TEXT("_B");
    const FName Alias(*(TEXT("cH01_") + Slot.ToString()));
    const FString AliasA = TEXT("SFV_Production_") + Alias.ToString() + TEXT("_A");
    const FString ChapterBase = TEXT("SFVCh01_") + Slot.ToString();
    const FString ChapterA = ChapterBase + TEXT("_A"), ChapterB = ChapterBase + TEXT("_B");
    const FName Prior(*FGuid::NewGuid().ToString(EGuidFormats::Digits));
    const FString PriorA = TEXT("SFV_Production_") + Prior.ToString() + TEXT("_A");
    const FString PriorB = TEXT("SFV_Production_") + Prior.ToString() + TEXT("_B");
    for (const FString& File : {A, B, ChapterA, ChapterB, AliasA, PriorA, PriorB})
    {
        if (UGameplayStatics::DoesSaveGameExist(File, 0))
        {
            AddError(TEXT("Refusing to use existing files"));
            return false;
        }
    }

    const auto OriginalLocation = Player->GetActorLocation();
    const auto OriginalRotation = Player->GetActorRotation();
    const auto OriginalView = PC->GetControlRotation();
    const float OriginalStamina = Player->GetStamina();
    const bool bOriginallyExhausted = Player->IsExhausted();
    const auto OriginalFacts = Story->Snapshot();
    const auto OriginalVelocity = Movement->Velocity;
    auto* Prop = World->SpawnActor<AActor>();
    if (!TestNotNull(TEXT("Temporary object"), Prop)) return false;
    ON_SCOPE_EXIT
    {
        Prop->Destroy();
        Movement->bWantsToCrouch = false;
        Player->TeleportTo(OriginalLocation, OriginalRotation);
        Movement->Velocity = OriginalVelocity;
        PC->SetControlRotation(OriginalView);
        Player->RestoreStamina(OriginalStamina, bOriginallyExhausted);
        Story->Restore(OriginalFacts);
        for (const FString& File : {A, B, ChapterA, ChapterB, AliasA, PriorA, PriorB})
            if (UGameplayStatics::DoesSaveGameExist(File, 0))
                TestTrue(TEXT("Remove unique test generation"), UGameplayStatics::DeleteGameInSlot(File, 0));
    };

    TestFalse(TEXT("Reject a path"), Saves->Write(TEXT("../Other")));
    TestFalse(TEXT("Missing slot"), Saves->Read(Slot));
    {
        // A Quick from before a mechanism existed: previous envelope, no record of the new parts.
        auto* Mode = World->GetAuthGameMode<ASFVProductionMode>();
        TArray<uint8> Current;
        if (!TestTrue(TEXT("Current layout"), Mode && Saves->Write(Prior)
            && UGameplayStatics::LoadDataFromSlot(Current, PriorA, 0) && Current.Num() > 16)) return false;
        const auto Pack = [&Current](uint32 Schema, int32 PartCount)
        {
            TArray<uint8> Payload(Current.GetData() + 16, Current.Num() - 16);
            auto* Data = Cast<USFVRunSave>(UGameplayStatics::LoadGameFromMemory(Payload));
            if (PartCount == 2)
            {
                Data->Parts.Remove(TEXT("Lab.Feeder"));
                Data->Parts.Remove(TEXT("Lab.Gate"));
            }
            Payload.Reset();
            UGameplayStatics::SaveGameToMemory(Data, Payload);
            uint32 Header[4];
            FMemory::Memcpy(Header, Current.GetData(), sizeof(Header));
            Header[1] = Schema;
            Header[2] = Payload.Num();
            Header[3] = FCrc::MemCrc32(Payload.GetData(), Payload.Num());
            TArray<uint8> Bytes(reinterpret_cast<const uint8*>(Header), sizeof(Header));
            Bytes.Append(Payload);
            return Bytes;
        };
        const auto Unchanged = [&PriorA](const TArray<uint8>& Expected)
        {
            TArray<uint8> Bytes;
            return UGameplayStatics::LoadDataFromSlot(Bytes, PriorA, 0) && Bytes == Expected;
        };
        const uint32 Schema = Mode->CheckpointSchema();
        const TArray<uint8> Old = Pack(Schema-1, 2);
        if (!TestTrue(TEXT("Previous schema fixture"), UGameplayStatics::SaveDataToSlot(Old, PriorA, 0))) return false;
        TestTrue(TEXT("A mode that does not claim the previous schema protects it"),
            !Saves->Read(Prior) && !Saves->Write(Prior) && Unchanged(Old));
        {
            TGuardValue<uint32> Claim(Mode->PriorSchemas, 1);
            TestTrue(TEXT("Previous Quick loads with the new parts at their defaults"), Saves->Read(Prior));
            TestTrue(TEXT("F5 works after the upgrade and keeps the old file"), Saves->Write(Prior)
                && Unchanged(Old) && UGameplayStatics::DoesSaveGameExist(PriorB, 0));
            TArray<uint8> Written;
            uint32 WrittenSchema = 0;
            if (UGameplayStatics::LoadDataFromSlot(Written, PriorB, 0) && Written.Num() > 16)
                FMemory::Memcpy(&WrittenSchema, Written.GetData() + 4, sizeof(WrittenSchema));
            TestTrue(TEXT("New generation uses the current schema"), WrittenSchema == Schema);
            // Neither a newer build's file nor one older than the claimed range may be touched.
            UGameplayStatics::DeleteGameInSlot(PriorB, 0);
            for (const uint32 Unknown : {Schema+1, Schema-2})
            {
                const TArray<uint8> Foreign = Pack(Unknown, 4);
                TestTrue(FString::Printf(TEXT("Schema %u stays protected"), Unknown),
                    UGameplayStatics::SaveDataToSlot(Foreign, PriorA, 0)
                    && !Saves->Read(Prior) && !Saves->Write(Prior) && Unchanged(Foreign));
            }
        }
        TestTrue(TEXT("Return to the layout before the upgrade"),
            UGameplayStatics::SaveDataToSlot(Current, PriorA, 0) && Saves->Read(Prior));
    }
    auto* Part = NewObject<USFVCheckpointPart>(Prop);
    Part->RegisterComponent();
    TestFalse(TEXT("Empty object ID"), Saves->Write(Slot));
    Part->PersistentId = TEXT("Test.Run.Switch");
    auto* Duplicate = NewObject<USFVCheckpointPart>(Prop);
    Duplicate->PersistentId = Part->PersistentId;
    Duplicate->RegisterComponent();
    TestFalse(TEXT("Duplicate object ID"), Saves->Write(Slot));
    Duplicate->DestroyComponent();
    Movement->bWantsToCrouch = true;
    TestFalse(TEXT("Refuse crouch transition"), Saves->Write(Slot));
    Movement->bWantsToCrouch = false;
    TestFalse(TEXT("Invalid writes left no file"), UGameplayStatics::DoesSaveGameExist(A, 0));

    const FName Key(TEXT("Position"));
    Part->State.Values.Add(Key, 1);
    Player->RestoreStamina(.8f, false);
    const FVector Fallback = OriginalLocation - FVector(130., 0., 0.);
    Player->SetActorLocation(Fallback);
    if (!TestTrue(TEXT("First generation"), Saves->Write(Slot))) return false;
    Player->SetActorLocation(OriginalLocation);
    Part->State.Values.Add(Key, 2);
    Player->RestoreStamina(.1f, true);
    const FRotator SavedView(-15., 30., 0.);
    PC->SetControlRotation(SavedView);
    const FName Evidence(TEXT("Test.Run.Evidence"));
    auto Facts = OriginalFacts;
    Facts.AddUnique(Evidence);
    Story->Restore(Facts);
    if (!TestTrue(TEXT("Second generation"), Saves->Write(Slot))) return false;

    Part->State.Values.Add(Key, 3);
    Player->RestoreStamina(1.f, false);
    Story->Restore(OriginalFacts);
    PC->SetControlRotation(OriginalView);
    Player->SetActorLocation(OriginalLocation + FVector(5., 0., 0.));
    Part->PersistentId = TEXT("Test.Run.Renamed");
    TestFalse(TEXT("Unrecognized ID"), Saves->Read(Slot));
    TestTrue(TEXT("Rejected read left state untouched"), Player->GetStamina() == 1.f
        && Part->State.Values.FindRef(Key) == 3 && !Story->Has(Evidence));
    Part->PersistentId = TEXT("Test.Run.Switch");
    Movement->bWantsToCrouch = true;
    TestFalse(TEXT("Refuse loading while starting a crouch"), Saves->Read(Slot));
    Movement->bWantsToCrouch = false;
    if (!TestTrue(TEXT("Load newest generation"), Saves->Read(Slot))) return false;
    TestTrue(TEXT("Restore position and view"), Player->GetActorLocation().Equals(OriginalLocation, .1)
        && PC->GetControlRotation().Equals(SavedView, .01));
    TestTrue(TEXT("Restore facts, exhaustion and object state"), Story->Has(Evidence)
        && Player->GetStamina() == .1f && Player->IsExhausted() && Part->State.Values.FindRef(Key) == 2);

    TArray<uint8> First;
    if (!TestTrue(TEXT("Read original fallback"), UGameplayStatics::LoadDataFromSlot(First, A, 0))) return false;
    // Arbitrary legacy Lab names including Ch01_* remain readable and cannot alias a chapter file.
    if (!TestTrue(TEXT("Existing Lab payload with chapter-like name"),
        UGameplayStatics::SaveDataToSlot(First, AliasA, 0))) return false;
    TestTrue(TEXT("Legacy Lab slot is readable"), Saves->Read(Alias));
    TestFalse(TEXT("Chapter slot still free"), UGameplayStatics::DoesSaveGameExist(ChapterA, 0));
    {
        auto* Mode = World->GetAuthGameMode<ASFVProductionMode>();
        auto* Run = World->GetGameState<ASFVRunState>();
        if (!TestTrue(TEXT("Lab chapter"), Mode && Run && Mode->ChapterId == TEXT("Lab")
            && Run->ChapterId == TEXT("Lab"))) return false;
        const FName Chapter(TEXT("Ch01"));
        TGuardValue<FName> ModeGuard(Mode->ChapterId, Chapter);
        TGuardValue<FName> StateGuard(Run->ChapterId, Chapter);
        TestTrue(TEXT("Ch01 custom slot has a distinct file"), Saves->Write(Slot)
            && UGameplayStatics::DoesSaveGameExist(ChapterA, 0) && Saves->Read(Slot));
    }
    TArray<uint8> AfterChapter;
    TestTrue(TEXT("Chapter write preserves the Lab payload byte for byte"),
        UGameplayStatics::LoadDataFromSlot(AfterChapter, AliasA, 0) && AfterChapter == First && Saves->Read(Alias));
    Player->SetActorLocation(Fallback);
    auto* Blocker = NewObject<UBoxComponent>(Prop);
    Blocker->InitBoxExtent(FVector(20.));
    Blocker->SetWorldLocation(OriginalLocation);
    Blocker->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Blocker->SetCollisionResponseToAllChannels(ECR_Block);
    Blocker->RegisterComponent();
    TestTrue(TEXT("Obstructed B restores A"), Saves->Read(Slot)
        && Part->State.Values.FindRef(Key) == 1 && Player->GetActorLocation().Equals(Fallback, .1));
    Part->State.Values.Add(Key, 4);
    TestTrue(TEXT("New checkpoint with blocked B"), Saves->Write(Slot));
    TArray<uint8> Preserved;
    TestTrue(TEXT("Only reachable checkpoint protected"), UGameplayStatics::LoadDataFromSlot(Preserved, A, 0)
        && Preserved == First);
    Blocker->DestroyComponent();
    TestTrue(TEXT("Replacement is newer than A"), Saves->Read(Slot) && Part->State.Values.FindRef(Key) == 4);

    TArray<uint8> Second;
    if (!TestTrue(TEXT("Read raw generation B"), UGameplayStatics::LoadDataFromSlot(Second, B, 0)
        && Second.Num() > 16)) return false;
    Second.Last() ^= 1;
    if (!TestTrue(TEXT("Corrupt payload"), UGameplayStatics::SaveDataToSlot(Second, B, 0))) return false;
    TestTrue(TEXT("CRC failure restores A"), Saves->Read(Slot) && Part->State.Values.FindRef(Key) == 1
        && !Story->Has(Evidence) && !Player->IsExhausted() && Player->GetStamina() == .8f);
    TestFalse(TEXT("Preserve damaged data"), Saves->Write(Slot));
    Second.Last() ^= 1;
    Second[4] ^= 0x40; // Unknown schema, valid payload checksum.
    if (!TestTrue(TEXT("Unknown schema fixture"), UGameplayStatics::SaveDataToSlot(Second, B, 0))) return false;
    TestFalse(TEXT("Protect unknown version"), Saves->Write(Slot));
    TArray<uint8> Protected;
    TestTrue(TEXT("Unknown generation unchanged"), UGameplayStatics::LoadDataFromSlot(Protected, B, 0)
        && Protected == Second);
    Second.SetNumZeroed(4 * 1024 * 1024 + 17);
    if (!TestTrue(TEXT("Oversized file fixture"), UGameplayStatics::SaveDataToSlot(Second, B, 0))) return false;
    TestTrue(TEXT("Oversized generation refused"), Saves->Read(Slot) && !Saves->Write(Slot));
    Second.SetNum(3);
    if (!TestTrue(TEXT("Truncated header fixture"), UGameplayStatics::SaveDataToSlot(Second, A, 0))) return false;
    Part->State.Values.Add(Key, 7);
    TestFalse(TEXT("Both generations unreadable"), Saves->Read(Slot));
    TestEqual(TEXT("No changes on failure"), Part->State.Values.FindRef(Key), 7);
    return true;
}

#endif
