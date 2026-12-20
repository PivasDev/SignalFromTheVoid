#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Tests/AutomationCommon.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Travel/SFVTravelSubsystem.h"
#include "Save/SFVCheckpoint.h"
#include "Narrative/SFVNarrativeSubsystem.h"
#include "Player/SFVCharacter.h"
#include "Signal/SFVReceiverComponent.h"
#include "Interaction/SFVUsePoint.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSFVWorldTravelTest, "SFV.Prototype.WorldTravel",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FSFVWorldTravelTest::RunTest(const FString& Parameters)
{
    UWorld* World = AutomationCommon::GetAnyGameWorld();
    if (!TestNotNull(TEXT("Running game world"), World)) return false;
    auto* Instance = World->GetGameInstance();
    auto* Travel = Instance->GetSubsystem<USFVTravelSubsystem>();
    auto* Saves = Instance->GetSubsystem<USFVCheckpointSubsystem>();
    auto* Story = Instance->GetSubsystem<USFVNarrativeSubsystem>();
    auto* PC = World->GetFirstPlayerController();
    auto* Character = PC ? PC->GetPawn<ASFVCharacter>() : nullptr;
    auto* Receiver = PC ? PC->FindComponentByClass<USFVReceiverComponent>() : nullptr;
    if (!Character || !Receiver) return false;

    const TSoftObjectPtr<UWorld> Missing(FSoftObjectPath(TEXT("/Game/SFV/Maps/L_Missing.L_Missing")));
    TestFalse(TEXT("Reject unknown map"), Travel->TravelTo(Missing, NAME_None));
    TestFalse(TEXT("No stuck request"), Travel->IsTravelling());

    const FName Slot(*FString::Printf(TEXT("Travel_%s"), *FGuid::NewGuid().ToString(EGuidFormats::Digits)));
    const FString File = TEXT("SFV_") + Slot.ToString() + TEXT("_A");
    if (UGameplayStatics::DoesSaveGameExist(File, 0)) return false;
    const auto OriginalStory = Story->Snapshot();
    FSFVNarrativeEvent Evidence;
    Evidence.Id = TEXT("Test.Travel");
    Story->TryPublish(Evidence);
    const auto ExpectedPhase = Receiver->GetSession().GetPhase();
    const auto ExpectedPosition = Character->GetActorLocation();
    const bool bLight = Character->IsFlashlightOn();
    Character->SetFlashlightOn(false);
    if (!TestTrue(TEXT("Checkpoint for travel"), Saves->WriteCheckpoint(Slot, TEXT("RoundTrip"))))
    {
        Character->SetFlashlightOn(bLight);
        Story->Restore(OriginalStory);
        return false;
    }
    const TSoftObjectPtr<UWorld> Entry(FSoftObjectPath(TEXT("/Engine/Maps/Entry.Entry")));
    const bool bAccepted = Travel->TravelTo(Entry, NAME_None);
    TestTrue(TEXT("Accepted second world"), bAccepted);
    if (bAccepted) TestFalse(TEXT("Reject concurrent request"), Travel->TravelTo(Entry, NAME_None));

    const auto WaitForTravel = [this, Weak = MakeWeakObjectPtr(Travel)]()
    {
        AddCommand(new FFunctionLatentCommand([this, Weak, Start = FPlatformTime::Seconds()]()
        {
            if (!Weak.IsValid() || !Weak->IsTravelling()) return true;
            if (FPlatformTime::Seconds() - Start < 60.) return false;
            AddError(TEXT("Travel timed out"));
            return true;
        }));
    };
    const auto Game = MakeWeakObjectPtr(Instance);
    WaitForTravel();
    AddCommand(new FDelayedFunctionLatentCommand([this, Game, Slot, OriginalStory]()
    {
        if (!Game.IsValid()) { AddError(TEXT("Lost GameInstance")); return; }
        auto* Router = Game->GetSubsystem<USFVTravelSubsystem>();
        auto* Chapter = Game->GetSubsystem<USFVNarrativeSubsystem>();
        TestTrue(TEXT("Entry loaded"), Router->LastTripSucceeded() &&
            USFVCheckpointSubsystem::ChapterPath(Game->GetWorld()) == TEXT("/Engine/Maps/Entry"));
        TestTrue(TEXT("Facts survived travel"), Chapter->Has(TEXT("Test.Travel")));
        auto* OtherWorld = Game->GetWorld();
        auto* OtherPC = Game->GetFirstLocalPlayerController();
        if (TestNotNull(TEXT("New player controller"), OtherPC))
        {
            const auto* Relay = OtherPC->FindComponentByClass<USFVReceiverComponent>();
            TestTrue(TEXT("No episode on the second map"), !Relay || (!Relay->IsReady() && Relay->PersistentId.IsNone()));
            FVector Eye;
            FRotator View;
            OtherPC->GetPlayerViewPoint(Eye, View);
            auto* Field = OtherWorld->GetSubsystem<USFVSignalField>();
            TestTrue(TEXT("Previous emitters released"), Field->Scan(Eye, View.Yaw, 840).SourceId.IsNone());
            auto* Device = OtherWorld->SpawnActor<AActor>();
            auto* Point = NewObject<USFVUsePoint>(Device);
            Point->bTwoSided = true;
            Point->SetWorldLocation(Eye + View.Vector() * 90.);
            Point->RegisterComponent();
            auto* Emitter = NewObject<USFVSignalEmitter>(Device);
            Emitter->SetupAttachment(Point);
            Emitter->SourceId = TEXT("Travel.Test");
            Emitter->Frequency = 921;
            Emitter->RegisterComponent();
            TestTrue(TEXT("Independent interaction in another world"),
                OtherWorld->GetSubsystem<USFVInteractionSubsystem>()->Use(OtherPC));
            TestTrue(TEXT("Independent signal in another world"),
                Field->Scan(Eye, View.Yaw, 921).SourceId == Emitter->SourceId);
            Device->Destroy();
        }
        Chapter->Restore(OriginalStory);
        TestTrue(TEXT("Resume original chapter"), Router->ResumeCheckpoint(Slot));
    }, .2f));
    WaitForTravel();
    AddCommand(new FDelayedFunctionLatentCommand([this, Game, File, OriginalStory, ExpectedPosition, ExpectedPhase, bLight]()
    {
        if (UGameplayStatics::DoesSaveGameExist(File, 0)) UGameplayStatics::DeleteGameInSlot(File, 0);
        if (!Game.IsValid()) { AddError(TEXT("Lost GameInstance on return")); return; }
        auto* Router = Game->GetSubsystem<USFVTravelSubsystem>();
        auto* Chapter = Game->GetSubsystem<USFVNarrativeSubsystem>();
        auto* Owner = Game->GetFirstLocalPlayerController();
        auto* Restored = Owner ? Owner->GetPawn<ASFVCharacter>() : nullptr;
        auto* Console = Owner ? Owner->FindComponentByClass<USFVReceiverComponent>() : nullptr;
        TestTrue(TEXT("Checkpoint world recreated"), Router->LastTripSucceeded() && Console && Console->IsReady());
        TestTrue(TEXT("State in new controller"), Console && Console->GetSession().GetPhase() == ExpectedPhase);
        TestTrue(TEXT("Position and light carried"), Restored && !Restored->IsFlashlightOn() &&
            Restored->GetActorLocation().Equals(ExpectedPosition, 5.));
        TestTrue(TEXT("Restore persistent events"), Chapter->Has(TEXT("Test.Travel")));
        Chapter->Restore(OriginalStory);
        if (Restored) Restored->SetFlashlightOn(bLight);
    }, .2f));
    return true;
}

#endif
