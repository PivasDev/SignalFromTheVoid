#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "Save/SFVCheckpoint.h"
#include "Kismet/GameplayStatics.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Player/SFVCharacter.h"
#include "Signal/SFVReceiverComponent.h"
#include "InputKeyEventArgs.h"
#include "Player/SFVPlayerController.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVSaveTest, "SFV.Prototype.Save",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVSaveTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* PC = World->GetFirstPlayerController();
    auto* Player = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    auto* Receiver = PC ? PC->FindComponentByClass<USFVReceiverComponent>() : nullptr;
    if (!Player || !Receiver) return false;
    auto* Slots = World->GetGameInstance()->GetSubsystem<USFVCheckpointSubsystem>();
    auto* Story = World->GetGameInstance()->GetSubsystem<USFVNarrativeSubsystem>();
    const FName Slot(*FString::Printf(TEXT("Test_%s"), *FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    const FString A = TEXT("SFV_") + Slot.ToString() + TEXT("_A");
    const FString B = TEXT("SFV_") + Slot.ToString() + TEXT("_B");
    if (UGameplayStatics::DoesSaveGameExist(A, 0) || UGameplayStatics::DoesSaveGameExist(B, 0)) return false;
    TestFalse(TEXT("Reject path as slot"), Slots->WriteCheckpoint(TEXT("../Other"), TEXT("Test")));
    TestFalse(TEXT("Missing slot"), Slots->LoadCheckpoint(Slot));
    const auto Before = Story->Snapshot();
    const auto InitialPosition = Player->GetActorLocation();
    const bool bLight = Player->IsFlashlightOn();
    FSFVStateRecord Initial;
    Receiver->Capture(Initial);
    auto* Prop = World->SpawnActor<AActor>();
    auto* Part = NewObject<USFVCheckpointPart>(Prop);
    Part->PersistentId = TEXT("Tests.Switch");
    Part->State.Values.Add(TEXT("Position"), 2);
    Part->RegisterComponent();
    TestTrue(TEXT("First generation written"), Slots->WriteCheckpoint(Slot, TEXT("Start")));
    auto* First = Slots->ReadLatest(Slot);
    TestTrue(TEXT("Save includes episode and prop"), First && First->Revision == 1
        && First->Parts.Contains(TEXT("Relay.Console")) && First->Parts.Contains(Part->PersistentId));
    Part->PersistentId = TEXT("Relay.Console");
    TestFalse(TEXT("Duplicate keys rejected"), Slots->WriteCheckpoint(Slot, TEXT("Bad")));
    Part->PersistentId = TEXT("Tests.Switch");
    FSFVStateRecord Changed = Initial;
    Changed.Values.Add(TEXT("Phase"), int32(ESFVPhase::Pending));
    TestFalse(TEXT("Unstable checkpoint refused"), Receiver->CanApply(Changed));
    Changed.Values.Add(TEXT("Phase"), int32(ESFVPhase::Compare));
    Changed.Values.Add(TEXT("Dial"), 844);
    Changed.Values.Add(TEXT("Power"), 1);
    Receiver->ApplyRecord(Changed);
    Part->State.Values.Add(TEXT("Position"), 5);
    Player->SetFlashlightOn(!bLight);
    FSFVNarrativeEvent Evidence;
    Evidence.Id = TEXT("Test.SavedFact");
    Story->TryPublish(Evidence);
    TestTrue(TEXT("Second generation written"), Slots->WriteCheckpoint(Slot, TEXT("Compare")));
    auto* Second = Slots->ReadLatest(Slot);
    TestTrue(TEXT("Newer save selected"), Second && Second->Revision == 2 && Second->Checkpoint == TEXT("Compare"));

    Story->Restore(Before);
    Receiver->ApplyRecord(Initial);
    Part->State.Values.Reset();
    Player->SetFlashlightOn(bLight);
    Player->SetActorLocation(InitialPosition + FVector(30, 0, 0));
    if (Second)
    {
        Second->Parts.FindOrAdd(TEXT("Relay.Console")).Values.Add(TEXT("Dial"), 100);
        TestFalse(TEXT("Bad dial rejected"), Slots->ApplyCheckpoint(Second));
        TestTrue(TEXT("No partial application"), Player->IsFlashlightOn() == bLight && !Story->Has(Evidence.Id));
    }
    TestTrue(TEXT("Load from disk"), Slots->LoadCheckpoint(Slot));
    TestTrue(TEXT("Location and light"), Player->GetActorLocation().Equals(InitialPosition, 3.) && Player->IsFlashlightOn() != bLight);
    TestTrue(TEXT("Facts and prop"), Story->Has(Evidence.Id) && Part->State.Values.FindRef(TEXT("Position")) == 5);
    TestTrue(TEXT("Restored relay"), Receiver->GetSession().Lever() == ESFVRhythm::LongShortShort
        && Receiver->GetSession().Recorded() == ESFVRhythm::ShortShortLong && Receiver->GetSession().GetFrequency() == 844);

    auto* Future = NewObject<USFVSaveGame>();
    Future->Schema = USFVSaveGame::CurrentVersion + 1;
    TestTrue(TEXT("Write incompatible fixture"), UGameplayStatics::SaveGameToSlot(Future, B, 0));
    TestFalse(TEXT("Never replace future format"), Slots->WriteCheckpoint(Slot, TEXT("Later")));
    TestTrue(TEXT("Fallback to previous compatible generation"), Slots->LoadCheckpoint(Slot)
        && Part->State.Values.FindRef(TEXT("Position")) == 2 && !Story->Has(Evidence.Id));
    Prop->Destroy();
    Story->Restore(Before);
    Receiver->ApplyRecord(Initial);
    Player->SetFlashlightOn(bLight);
    for (const FString& File : {A, B})
        if (UGameplayStatics::DoesSaveGameExist(File, 0))
            TestTrue(TEXT("Clean unique test slot"), UGameplayStatics::DeleteGameInSlot(File, 0));
    return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVQuickSlotTest, "SFV.Prototype.QuickSlot",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVQuickSlotTest::RunTest(const FString& Parameters)
{
    auto* World = AutomationCommon::GetAnyGameWorld();
    auto* PC = World ? Cast<ASFVPlayerController>(World->GetFirstPlayerController()) : nullptr;
    auto* Character = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    if (!PC || !Character) return false;
    if (!TestNotNull(TEXT("Local player input"), PC->PlayerInput.Get())) return false;
    TestTrue(TEXT("No debug view or screenshot on save/load"),
        PC->PlayerInput->GetBind(EKeys::F5).IsEmpty() && PC->PlayerInput->GetBind(EKeys::F9).IsEmpty());
    const FName Original = PC->QuickSlot;
    const FName Slot(*FString::Printf(TEXT("Keys_%s"), *FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    const FString File = TEXT("SFV_") + Slot.ToString() + TEXT("_A");
    if (UGameplayStatics::DoesSaveGameExist(File, 0)) return false;
    PC->QuickSlot = Slot;
    const bool bInitial = Character->IsFlashlightOn();
    const auto Key = [Owner = MakeWeakObjectPtr(PC)](FKey Button, bool bDown)
    {
        if (Owner.IsValid()) Owner->InputKey(FInputKeyEventArgs::CreateSimulated(Button,
            bDown ? IE_Pressed : IE_Released, bDown ? 1.f : 0.f));
    };
    AddCommand(new FDelayedFunctionLatentCommand([Key]() { Key(EKeys::F5, true); }, .25f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Key, File, Pawn = MakeWeakObjectPtr(Character), bInitial]()
    {
        Key(EKeys::F5, false);
        TestTrue(TEXT("F5 writes disk slot"), UGameplayStatics::DoesSaveGameExist(File, 0));
        if (Pawn.IsValid()) Pawn->SetFlashlightOn(!bInitial);
    }, .2f));
    AddCommand(new FDelayedFunctionLatentCommand([Key]() { Key(EKeys::F9, true); }, .2f));
    AddCommand(new FDelayedFunctionLatentCommand([this, Key, File, Original, Owner = MakeWeakObjectPtr(PC),
        Pawn = MakeWeakObjectPtr(Character), bInitial]()
    {
        Key(EKeys::F9, false);
        TestTrue(TEXT("F9 restores light"), Pawn.IsValid() && Pawn->IsFlashlightOn() == bInitial);
        TestTrue(TEXT("Player sees feedback"), Owner.IsValid() && !Owner->CurrentNotice().IsEmpty());
        if (Owner.IsValid()) Owner->QuickSlot = Original;
        if (Pawn.IsValid()) Pawn->SetFlashlightOn(bInitial);
        if (UGameplayStatics::DoesSaveGameExist(File, 0)) UGameplayStatics::DeleteGameInSlot(File, 0);
    }, .25f));
    return true;
}

#endif
